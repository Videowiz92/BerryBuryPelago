"""
Estimates how much Money a player can make in one day from the items they have, so prices can be judged in DAYS.

Pure functions of item counts (no world objects), cached. Numbers come from the game's code and playtests
(4 Buddies + Vacuum: 33-46 Blueberries a day; the estimate says 45). More items never lower the estimate.
"""

from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

from .data import BUDDY_TIER_UPGRADES, STAR_WAND_COSTS
from .prop_data import PROPS
from .prop_orbs import PROP_STAR_ORBS

COIN_VALUES = (1, 3, 8, 20, 50, 125, 315, 800, 2_000, 5_000, 12_500, 32_000)  # per berry tier
BERRIES_PER_GROWER = 9        # Blueberries per grower in a 60 s day, with the Vacuum
BERRIES_BY_HAND = 10          # per 60 s day without the Vacuum, however many growers there are
DAY_LENGTHS = (60, 70, 80, 90, 110, 130, 150, 170, 200)
INFINITE_DAY = 600            # seconds of work assumed per "day" when the day never ends
PLANT_GROWERS = (1, 3, 6)     # flower, bush, tree
GOLDEN_CHANCE = (2, 3, 4, 5, 15)
GOLDEN_MULTIPLIER = (5, 8, 11, 14, 17, 22)
# JUICE growth multiplier with 0-4 JUICED Multiplier upgrades: base 2 (PlayerStats.juiced_GrowthMultiplier in the
# scene), each upgrade adds UpgradeTreeManager.JUICED_MultiplierValues = 2, 1, 1, 1 (checked in the game's code).
JUICED = (2, 4, 5, 6, 7)
JUICED_UPTIME = 0.25          # guess: share of the day JUICE is running
# Days of saving the logic may expect for one purchase (about 5 for an early check).
EARLY_PRICE, EARLY_DAYS, LATER_DAYS = 250, 5, 8
BETTER_BERRIES_ABOVE = 1_000  # prices above this need at least one Star Wand upgrade
ORB_DAYS = 15                 # days of Star Orb Generator orbs that may be spent on Buddy upgrades
BERRIES_PER_ORB = 17
# Full prop runs whose orbs may be spent on Buddy upgrades. 1: vanilla run 2 gained about one map's
# orbs per Rewind cycle, and against both vanilla runs 1 lands at 1.0-1.1x real income on days 31-45, 0.75x on days
# 46-63 and 0.3-0.7x later (3 was 3-6x too high from day 21 on). Days 21-30 stay about 2x high (the run's orbs count
# at once; in play they come over 10-15 days).
ORB_RUNS = 1
JUICE_PER_LEVEL = (0, 10, 30, 100, 200, 350, 550, 800, 1_100, 1_600, 2_100, 2_600, 3_100, 3_600, 4_100, 4_600, 5_100,
                   5_600, 6_500, 8_000)  # fed in ONE day to reach level index + 1
# Hole juice (from two vanilla playthroughs): a berry eaten by the hole gives tier + 1 juice
# (TurtleEatAoe), the bar empties every morning, so level L needs JUICE_PER_LEVEL[L-1] in one day. The estimate
# (berries a day x each Buddy's tier + 1) is 2.2-3.4x a real normal day, so it is scaled by JUICE_SHARE.
JUICE_SHARE = 0.25
# Berry Blitz (game: growth = base x JUICE + Blitz bonus, for the Blitz's duration). A test with
# 7 Pumpkin Buddies + Pumpkin tree, growth 1.00x) fed 18 juice/s normally and about 1,800 extra for one 5 s Blitz at
# +20 = the 100 extra "seconds of growth at 1.00x" it adds, all fed. So a Blitz adds bonus x duration seconds of
# growth, counted in full (BLITZ_SHARE). Against the vanilla runs' Blitz days (3.3x a normal day) this matches the old
# x3 rule at the base Blitz; Blitz upgrades now count. Once a day (its cooldown is shorter than a day's work).
BLITZ_SHARE = 1.0
BLITZ_BONUS = (20, 30, 40, 50, 70)        # Berry Blitz Bonus Growth, 0-4 upgrades
BLITZ_DURATION = (5, 6, 7, 8, 9, 12)      # Berry Blitz Duration (s), 0-5 upgrades
# Levels 2 and 3 by growers alone (Buddies + Plant Upgrades with the Vacuum; playtests): the juice
# estimate is unreliable on the first days.
EARLY_LEVEL_GROWERS = ((3, 3), (2, 1))

ITEMS = (
    "Vacuum", "Progressive Berry Buddy", "Progressive Plant Upgrade", "Progressive Day Length",
    "Progressive Berry Growth", "Progressive Golden Berry Chance", "Progressive Golden Berry Multiplier", "Chainsaw",
    "Progressive JUICED Multiplier", "Star Wand", "Progressive Buddy Tier", "Star Orb Generator", "Movable Hole",
    "Progressive Sledgehammer", "Progressive Hole Size", "Progressive Hole Movement Range", "Berry Blitz",
    "Progressive Berry Blitz Bonus Growth", "Progressive Berry Blitz Duration",
)


class Setup(NamedTuple):
    """The options that change the estimate."""
    infinite_day: bool        # from the start
    infinite_fuel: bool       # from the start
    tier_items: bool          # Buddy Tier Sanity
    auto_tiers: bool          # Star Locked shop style: every Buddy is at the tier the Buddy Tier items allow, no orbs
    no_walls: bool
    hole_direct: bool         # feeding is not needed to grow the hole
    hole_vanilla: bool        # no Progressive Hole Size items
    first_eat_no_orbs: bool   # props only give orbs after the first Rewind
    first_rewind: int         # price of the first Rewind (shop pages make it cheaper)
    # With Rewind Growth Bonus on: the prices of the Rewinds that give +25% growth (Rewind 1, 2, ...); empty when off
    # (then Progressive Berry Growth items give the growth).
    rewind_growth: tuple[int, ...] = ()


TANKS = (25, 50, 100, 150, 250, 350, 450, 550, 850)


@lru_cache(maxsize=None)
def _prop_orbs(zone: int, level: int, reach: int) -> int:
    return sum(PROP_STAR_ORBS.get(p.index, 0) for p in PROPS
               if p.zone <= zone and p.hole <= level and p.distance <= reach
               and p.name != "Taxi" and not p.name.startswith("Speech Bubble - "))


def _best_value(buddies: int, max_tier: int, orbs: float) -> tuple[int, int, int]:
    """
    (total coin value of one berry from every Buddy, best tier, total juice of one berry from every Buddy) for the
    best way to spend `orbs`. Money and juice are each taken at their own best Buddy tier mix (a player growing the
    hole can upgrade more Buddies less far), so both only grow with more orbs or Buddies.
    """
    best, best_tier, juice = buddies, 0, buddies
    cost = 0
    for tier in range(1, max_tier + 1):
        cost += STAR_WAND_COSTS[tier]
        upgraded = min(buddies, int(orbs // cost))
        if not upgraded:
            break
        best_tier = tier
        best = max(best, upgraded * COIN_VALUES[tier] + buddies - upgraded)
        juice = max(juice, upgraded * (tier + 1) + buddies - upgraded)
    return best, best_tier, juice


def _fed_level(juice_a_day: float, blitz_juice: float, growers: int) -> int:
    """
    The hole level the player can feed up to (the bar empties each morning, so one day's juice counts): a share of
    the normal day's juice plus a Blitz's extra juice.
    """
    juice = juice_a_day * JUICE_SHARE + blitz_juice * BLITZ_SHARE
    level = 1 + sum(1 for need in JUICE_PER_LEVEL[1:] if need <= juice)
    early = next((lvl for lvl, need in EARLY_LEVEL_GROWERS if growers >= need), 1)
    return max(level, early)


def daily(counts: tuple[int, ...], setup: Setup) -> tuple[float, int]:
    """(Money per day, best Buddy tier) for the item counts in the order of ITEMS."""
    return _estimate(counts, setup)[:2]


def feed_level(counts: tuple[int, ...], setup: Setup) -> int:
    """The hole level the player can feed up to (juice in one day, see JUICE_SHARE), for the item counts."""
    return _estimate(counts, setup)[2]


@lru_cache(maxsize=200_000)
def _estimate(counts: tuple[int, ...], setup: Setup) -> tuple[float, int, int]:
    """(Money per day, best Buddy tier, hole level the player can feed to) for the item counts in the order of ITEMS."""
    c = dict(zip(ITEMS, counts))
    if not setup.rewind_growth:
        return _estimate_with_growth(c, setup, c["Progressive Berry Growth"])
    # Rewind Growth Bonus: count +25% for every Rewind the estimate can pay for (each Rewind is paid in its own run).
    # Start at none and repeat until it settles: more growth means more money, which may pay for the next Rewind.
    growth = 0
    while True:
        result = _estimate_with_growth(c, setup, growth)
        paid = sum(1 for price in setup.rewind_growth if affordable_with(result[:2], price))
        if paid <= growth:
            return result
        growth = paid


def _estimate_with_growth(c: dict[str, int], setup: Setup, growth: int) -> tuple[float, int, int]:
    endless = setup.infinite_day or c["Progressive Day Length"] >= len(DAY_LENGTHS)
    day = INFINITE_DAY if endless else DAY_LENGTHS[c["Progressive Day Length"]]
    growers = c["Progressive Berry Buddy"] + c["Progressive Plant Upgrade"]
    if not c["Vacuum"]:
        by_hand = BERRIES_BY_HAND * day / 60
        # Every grower counts once the day never ends (rules.has_growers), even without the Vacuum.
        return by_hand, 0, _fed_level(by_hand, 0, growers if setup.infinite_day else 0)

    growth_rate = 1 + 0.25 * growth
    per_grower = BERRIES_PER_GROWER * day / 60 * growth_rate
    # One Blitz: bonus x duration extra seconds of growth at 1.00x (it adds to the growth, JUICE doesn't multiply it).
    blitz_per_grower = 0.0
    if c["Berry Blitz"]:
        bonus = BLITZ_BONUS[min(c["Progressive Berry Blitz Bonus Growth"], len(BLITZ_BONUS) - 1)]
        duration = BLITZ_DURATION[min(c["Progressive Berry Blitz Duration"], len(BLITZ_DURATION) - 1)]
        blitz_per_grower = BERRIES_PER_GROWER / 60 * bonus * duration
    if c["Chainsaw"]:
        juiced = JUICED[min(c["Progressive JUICED Multiplier"], len(JUICED) - 1)]
        per_grower *= 1 + JUICED_UPTIME * (juiced - 1)
    buddies = c["Progressive Berry Buddy"]
    plant = PLANT_GROWERS[min(c["Progressive Plant Upgrade"], 2)]
    berries = per_grower * (buddies + plant)

    chance = GOLDEN_CHANCE[min(c["Progressive Golden Berry Chance"], len(GOLDEN_CHANCE) - 1)]
    multiplier = GOLDEN_MULTIPLIER[min(c["Progressive Golden Berry Multiplier"], len(GOLDEN_MULTIPLIER) - 1)]
    golden = 1 + chance / 100 * (multiplier - 1)

    if setup.auto_tiers:
        # Star Locked: Buddy Tier items upgrade every Buddy at once; Star Orbs buy shop slots instead.
        tier = min(c["Progressive Buddy Tier"], BUDDY_TIER_UPGRADES) if buddies else 0
        return (per_grower * (buddies * COIN_VALUES[tier] + plant) * golden, tier,
                _fed_level(per_grower * (buddies * (tier + 1) + plant),
                           blitz_per_grower * (buddies * (tier + 1) + plant), growers))

    max_tier = min(c["Progressive Buddy Tier"], BUDDY_TIER_UPGRADES) if setup.tier_items else BUDDY_TIER_UPGRADES
    if not c["Star Wand"] or not buddies:
        max_tier = 0

    def income(orbs: float) -> tuple[float, int, int]:
        value, tier, juice = _best_value(buddies, max_tier, orbs)
        # The plant counts as Blueberries (safe): coin value 1, juice 1 per berry.
        return (per_grower * (value + plant) * golden, tier,
                _fed_level(per_grower * (juice + plant), blitz_per_grower * (juice + plant), growers))

    orbs = berries * ORB_DAYS / BERRIES_PER_ORB if c["Star Orb Generator"] else 0
    result = income(orbs)
    if max_tier and c["Movable Hole"] and (
            not setup.first_eat_no_orbs or affordable_with(result[:2], setup.first_rewind)):
        zone = 5 if setup.no_walls else 1 + min(c["Progressive Sledgehammer"], 4)
        fed = result[2]
        sized = 1 + min(c["Progressive Hole Size"], 19)
        level = sized if setup.hole_direct else fed if setup.hole_vanilla else min(fed, sized)
        tanks = c["Progressive Hole Movement Range"]
        endless_fuel = setup.infinite_fuel or tanks >= len(TANKS)
        reach = 200 if endless_fuel else int((TANKS[tanks] + min(90, berries)) * 0.08)
        result = income(orbs + ORB_RUNS * _prop_orbs(zone, level, reach))
    return result


def affordable_with(result: tuple[float, int], price: int) -> bool:
    money, tier = result
    if price > BETTER_BERRIES_ABOVE and tier < 1:
        return False
    return money * (EARLY_DAYS if price <= EARLY_PRICE else LATER_DAYS) >= price


def can_earn(counts: tuple[int, ...], setup: Setup, price: int) -> bool:
    return affordable_with(daily(counts, setup), price)
