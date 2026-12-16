"""
Static game data shared by items.py, locations.py and rules.py.

IDs here become permanent once a version is released: only ever ADD new entries, never renumber.
"""

from __future__ import annotations

from typing import NamedTuple

GAME_NAME = "BerryBuryBerry"


class ShopUpgrade(NamedTuple):
    item_name: str
    """The item received for this upgrade (one copy per purchase)."""
    location_names: tuple[str, ...]
    """One shop location per purchasable tier, in purchase order."""
    prices: tuple[int, ...]
    """Vanilla coin price of each tier (from Caigan's notes). Used by logic only."""


def _tiers(base: str, prices: tuple[int, ...]) -> tuple[str, ...]:
    if len(prices) == 1:
        return (base,)
    return tuple(f"{base} {i}" for i in range(1, len(prices) + 1))


def _shop(item: str, base: str, *prices: int) -> ShopUpgrade:
    return ShopUpgrade(item, _tiers(f"Shop 1 {base}", prices), prices)


# Order matters: it decides location IDs 1..87. Append only.
SHOP_UPGRADES: tuple[ShopUpgrade, ...] = (
    _shop("Progressive Berry Buddy", "Berry Buddy", 1, 15, 100, 1_000, 10_000, 100_000, 1_000_000),
    _shop("Movable Hole", "Movable Hole", 50),
    _shop("Progressive Hole Movement Range", "Hole Movement Range",
          150, 550, 10_000, 40_000, 200_000, 500_000, 1_500_000, 6_000_000),
    _shop("Progressive Hole Movement Speed", "Hole Movement Speed", 10_000, 750_000, 8_000_000),
    _shop("Auto Pickup Coins", "Auto Pickup Coins", 500),
    _shop("Progressive Auto Pickup Range", "Auto Pickup Range", 2_500, 25_000, 100_000, 1_000_000),
    _shop("Vacuum", "Vacuum", 25),
    _shop("Progressive Vacuum Capacity", "Vacuum Capacity",
          1_500, 10_000, 50_000, 100_000, 300_000, 600_000, 1_200_000, 2_400_000, 4_800_000, 10_000_000),
    _shop("Progressive Day Length", "Day Length",
          250, 1_200, 4_000, 16_000, 64_000, 256_000, 1_024_000, 65_000_000),
    _shop("Chainsaw", "Chainsaw", 75_000),
    _shop("Progressive JUICED Multiplier", "JUICED Multiplier", 250_000, 1_250_000, 15_000_000, 75_000_000),
    _shop("Progressive Sledgehammer", "Sledgehammer", 125, 10_000, 150_000, 1_000_000),
    _shop("Progressive Golden Berry Chance", "Golden Berry Chance", 50_000, 500_000, 5_000_000, 150_000_000),
    _shop("Progressive Golden Berry Multiplier", "Golden Berry Multiplier",
          60_000, 180_000, 540_000, 1_650_000, 60_000_000),
    _shop("Berry Fountain", "Berry Fountain", 2_000),
    _shop("Progressive Berry Fountain Cooldown", "Berry Fountain Cooldown",
          25_000, 100_000, 500_000, 2_000_000, 50_000_000),
    _shop("Berry Blitz", "Berry Blitz", 250),
    _shop("Progressive Berry Blitz Duration", "Berry Blitz Duration",
          1_500, 15_000, 250_000, 1_000_000, 48_000_000),
    _shop("Progressive Berry Blitz Bonus Growth", "Berry Blitz Bonus Growth",
          2_500, 100_000, 1_000_000, 50_000_000),
    ShopUpgrade("Progressive Plant Upgrade", ("Shop 1 Flower to Bush", "Shop 1 Bush to Tree"), (50_000, 1_500_000)),
    _shop("Bibble", "Bibble", 20_000),
    _shop("Auto Star Orb Popper", "Auto Star Orb Popper", 90_000),
    _shop("Star Orb Generator", "Star Orb Generator", 10),
    _shop("Trampoline", "Trampoline", 250_000),
    _shop("Berry Chooser", "Berry Chooser", 300_000),
    _shop("PopGun", "PopGun", 8_500),
    _shop("Star Wand", "Star Wand", 30),
    _shop("Star Key", "Star Key", 5_000_000),
)

SHOP_PRICE_BY_LOCATION: dict[str, int] = {
    loc: price for up in SHOP_UPGRADES for loc, price in zip(up.location_names, up.prices)
}
SHOP_LOCATION_NAMES: tuple[str, ...] = tuple(loc for up in SHOP_UPGRADES for loc in up.location_names)

# Extra shop pages (AP only): Shop N is a full copy of the shop and opens after the (N-1)-th Rewind. Shop 1 is the
# normal shop. Prices depend on the page (see page_price).
# 36 is the most pages whose priciest slot ($150M) still fits in the game's 32-bit Money; one below that to be safe.
MAX_SHOP_PAGES = 35


def page_price(price: int, page: int, pages: int) -> int:
    """
    A vanilla price on a shop page: x (page / pages) x (1 + pages^2 %), rounded up to whole dollars.
    5 pages: 25%, 50%, 75%, 100%, 125%. With 1 page the prices stay vanilla. The mod does the same sum (ShopPages.cs).
    """
    if pages <= 1:
        return price
    return -(-price * page * (100 + pages * pages) // (100 * pages))


def _raw_page_price(price: int, page: int, pages: int) -> float:
    """page_price before rounding up (a $1 slot on Shop 1 of 5 is $0.25 here)."""
    return price if pages <= 1 else price * page * (100 + pages * pages) / (100 * pages)


SHOP_ORB_MAX = 300


def shop_orb_cost(price: int, page: int, pages: int) -> int:
    """
    Star Orb shop style: the Star Orbs that unlock a slot before it can be bought with Money.
    A log scale from 1 orb (the cheapest slot of all pages) to 300 (the priciest), on the unrounded page prices:
    1 + 299 x (log(price) - log(cheapest)) / (log(priciest) - log(cheapest)), rounded to the nearest orb
    (examples: 1 page, Day Length 6 = 199; 5 pages, Shop 1 Day Length 6 = 183, Shop 4 Berry Buddy 1 = 21).
    The mod gets the finished numbers in slot_data (shop_orb_costs), so it never repeats this sum.
    """
    from math import log10
    prices = SHOP_PRICE_BY_LOCATION.values()
    cheapest = log10(_raw_page_price(min(prices), 1, pages))
    priciest = log10(_raw_page_price(max(prices), pages, pages))
    share = (log10(_raw_page_price(price, page, pages)) - cheapest) / (priciest - cheapest)
    return int(1 + (SHOP_ORB_MAX - 1) * share + 0.5)


def shop_page_location_name(page: int, shop_location: str) -> str:
    """'Shop 1 Berry Buddy 1' on page 2 -> 'Shop 2 Berry Buddy 1'."""
    return shop_location.replace("Shop 1 ", f"Shop {page} ", 1)


def shop_page_location_id(page: int, index: int) -> int:
    """index is the 0-based position in SHOP_LOCATION_NAMES. Pages 2-35 use IDs 5001-8387."""
    return 5000 + (page - 2) * 100 + index + 1


# New Game+ modifiers turned into items (AP only). The vanilla NG+ "Fast Ability Cooldowns" makes the Berry Blitz and
# Berry Fountain cooldowns tick 3x faster (GameManager.HandleBerryBlitz/HandleBigHolePowerUp); the progressive version
# reaches that in steps. The mod applies FAST_COOLDOWN_MULTIPLIERS[received - 1].
FAST_COOLDOWN_MULTIPLIERS = (1.5, 2.0, 2.5, 3.0)
# The NG+ screen never appears in AP. These NG+ modifiers are never available (they skip too much of the game):
# 5x Growth Speed, Auto Star Popper / Auto Coin Pick Up / Abilities / Trampoline / Wand+Hammer+Saw from day 1.

# Filler and traps. Each keeps its item ID (items.py); retired ones keep theirs unused.
FILLER_NAMES = (
    "Coin Bundle",       # 10% of the best day's earnings
    "Star Orb (1)",      # a real Star Orb of that size spawns at the hole
    "Star Orb (5)",
    "Star Orb (25)",
    "Star Orb (100)",
    "Berry Shower",      # the plant (flower/bush/tree) grows 3x faster for 10 s; not the Buddies
    "Golden Touch",      # 30% of the normal berries on the map become golden
    "Fuel Refill",       # +20% of the hole's fuel tank; never in your own shop slots
    "Daylight Bonus",    # +15 s to the current day
)
# Default filler weights (YAML filler_weights). Bigger Star Orbs and Golden Touch are rarer.
FILLER_DEFAULT_WEIGHTS = {
    "Coin Bundle": 30,
    "Star Orb (1)": 12,
    "Star Orb (5)": 8,
    "Star Orb (25)": 4,
    "Star Orb (100)": 1,
    "Berry Shower": 8,
    "Golden Touch": 3,
    "Fuel Refill": 8,
    "Daylight Bonus": 8,
}
assert set(FILLER_DEFAULT_WEIGHTS) == set(FILLER_NAMES)
# Used when the player's weights leave no filler to pick from.
FALLBACK_FILLER = "Coin Bundle"
TRAP_NAMES = (
    "Growth Slowdown Trap",   # berry growth x0.5 until the day ends; 3 a day at most (x0.125), the rest wait
    "Hole Tax Trap",          # the hole takes Money equal to 50% of your best day (at most what you have)
    "Sundown Trap",           # -20 s of daylight
    "Hole Recall Trap",       # the hole snaps back to the centre
    "Fuel Leak Trap",         # -25% of the hole's fuel tank
    "Golden Berry Rot Trap",  # 70% of the golden berries on the map turn into normal berries
    "Heavy Feet Trap",        # slower walking for 30 s
    "Vacuum Jam Trap",        # the vacuum stops working for 30 s
)
# Retired: Ability Recharge, Growth Spurt, Cooldown Trap.

# All shop prices above were checked against the scene's UpgradeTreeButton.basePrice values. Shop slots
# only ever cost Money.

# Vanilla Rewind prices (GameManager.rewind_TierPrices); after the 6th, the price stays at $2M.
_REWIND_PRICES = (10_000, 50_000, 200_000, 500_000, 1_000_000, 2_000_000)
MAX_REWINDS = 25
# The game stores Money as a 32-bit int: nothing can ever cost more than this.
MAX_MONEY = 2_147_483_647


def rewind_price(n: int, pages: int = 1) -> int:
    """Price of the n-th Rewind (1-based): vanilla price at Shop n's percentage; after the last page, its percentage."""
    vanilla = _REWIND_PRICES[min(n, len(_REWIND_PRICES)) - 1]
    return page_price(vanilla, min(n, pages), pages)


# Berry tiers, in Star Wand upgrade order. Index 0 (Blueberry) is a new Buddy's starting tier.
BERRIES = (
    "Blueberry", "Raspberry", "Strawberry", "Kiwi", "Plum", "Apple",
    "Pear", "Peach", "Banana", "Pineapple", "Watermelon", "Pumpkin",
)
BUDDY_TIER_UPGRADES = len(BERRIES) - 1  # 11
# Star Orbs the Star Wand costs to upgrade a Buddy TO each tier (UpgradeTreeManager.cultists_UpgradePrices).
# Index = berry index; index 12 = Pumpkin -> Belladonna.
STAR_WAND_COSTS = (0, 3, 6, 12, 25, 50, 100, 200, 400, 800, 1_600, 3_200, 9_999)
VANILLA_MAX_BUDDIES = 7  # no Buddies past vanilla's 7
# The 12th Progressive Buddy Tier (Star Orb shop style only): one Pumpkin Buddy becomes the Belladonna Buddy.
BELLADONNA_TIER = len(BERRIES)
# Progressive Berry Growth items (+25% berry growth each), when Rewind Growth Bonus is off.
MAX_BERRY_GROWTH = 16

# Internal PuzzleIdentity names in brackets.
BLACK_STARS = (
    "Black Star - Picture Memory Puzzle",  # FlipMatchPuzzle
    "Black Star - Radio Puzzle",           # RadioPuzzle
    "Black Star - Golden Idols",           # GoldenIdols (the 12 golden pedestals)
    "Black Star - Smoothie Puzzle",        # SmoothiePuzzle
    "Black Star - Taxi Puzzle",            # TaxiPuzzle
    "Black Star - Red String Puzzle",      # RedString
    "Black Star - Belladonna Puzzle",      # Belladonna
)

CASSETTE_COUNT = 13

# Where things are (scene positions vs the wall tiers). Zone N = behind Sledgehammer x(N-1).
# Some cassettes and all golden pedestals sit in display rooms next to the start yard.
# Both display rooms are behind first-tier walls, so Zone 2. The golden pedestals are on a higher level that
# needs the Bibble.
DISPLAY_ROOM_ZONE = 2
BLACK_STAR_ZONES = {
    "Black Star - Picture Memory Puzzle": 2,
    "Black Star - Radio Puzzle": 3,         # the radio code is written behind wall set 2
    "Black Star - Golden Idols": DISPLAY_ROOM_ZONE,
    "Black Star - Smoothie Puzzle": 4,      # smoothie stand at (30, -54)
    "Black Star - Taxi Puzzle": 5,          # the taxi drives into the final zone
    "Black Star - Red String Puzzle": 5,    # (-59, -30)
    "Black Star - Belladonna Puzzle": 5,    # purple flower down a hallway behind a hidden outer (tier 3) wall
}
# Cassettes lying in the world from the start: their zone. Cassettes 1, 3, 4, 11, 12.
# Cassette 12 is behind the Star Door (up the stairs, leaning on a pillar): it also needs the Star Key.
CASSETTE_ZONES = {1: 2, 3: 3, 4: 2, 11: 5, 12: 5}
STAR_DOOR_CASSETTE = 12
# The Red String puzzle is under the ground layer: the hole has to travel there to reveal it (x -58.6, z -29.8).
RED_STRING_DISTANCE = 59.4
# Cassettes that appear in the display room once black star(s) are solved (CassettesManager.CheckCassetteRequirements).
CASSETTE_BLACK_STARS = {
    2: ("Black Star - Golden Idols",),
    5: ("Black Star - Smoothie Puzzle", "Black Star - Taxi Puzzle"),
    6: ("Black Star - Taxi Puzzle",),
    7: ("Black Star - Radio Puzzle",),
    8: ("Black Star - Belladonna Puzzle",),
    9: ("Black Star - Golden Idols",),
    10: ("Black Star - Red String Puzzle",),
}
# Cassette 13 appears after opening the PC's Trash, which needs all 7 black stars.
# The Smoothie Puzzle wants this smoothie (berry index -> count): 5 Blueberry, 3 Strawberry, 1 Kiwi, 1 Peach.
# The clue (PC file SmoothieOrder.txt) lists the same recipe: half Blueberry, then 3 / 1 / 1 of the others. A smoothie is
# always 10 berries (PlayerStats.blender_BerryToSmoothieAmt).
SMOOTHIE_SOLUTION = (5, 0, 3, 1, 0, 0, 0, 1, 0, 0, 0, 0)
SMOOTHIE_SIZE = 10
# Randomized recipes only use berries up to Peach, so the puzzle never needs a higher Buddy tier than vanilla.
SMOOTHIE_MAX_TIER = 7


def random_smoothie_recipe(rng) -> tuple[int, ...]:
    """Same shape as the vanilla clue: "half" of one berry (5), then 3 more berries adding up to 5 (3+1+1 or 2+2+1)."""
    tiers = rng.sample(range(SMOOTHIE_MAX_TIER + 1), 4)
    rest = rng.choice([(3, 1, 1), (2, 2, 1)])
    recipe = [0] * len(BERRIES)
    recipe[tiers[0]] = SMOOTHIE_SIZE // 2
    for tier, count in zip(tiers[1:], rest):
        recipe[tier] = count
    return tuple(recipe)

ENDINGS = ("Happiness", "Chainsaw", "Gnome", "Belladonna Buddy")

# Hole levels 1..20. Level 1 is the starting hole; Progressive Hole Size items unlock levels 2..20.
HOLE_LEVELS = 20
# Total berry juice fed into the hole to REACH level L (index L-1), from GameManager.holePrestigeValues_RequiredJuicePerRank.
# A berry gives (berry tier + 1) juice. Rewind resets the hole to level 1.
HOLE_JUICE_TO_REACH = (
    0, 10, 40, 140, 340, 690, 1_240, 2_040, 3_140, 4_740,
    6_840, 9_440, 12_540, 16_140, 20_240, 24_840, 29_940, 35_540, 42_040, 50_040,
)

ZONES = ("Zone 1", "Zone 2", "Zone 3", "Zone 4", "Zone 5")
SHOP_REGION = "Upgrade Screen"

# Milestones: (location name, zone it is placed in). Coin/Star/Wall milestones get extra rules in rules.py.
GNOME_MILESTONES = ((5, 1), (25, 2), (50, 3), (75, 4), (100, 5))
PROP_MILESTONES = ((5, 1), (25, 1), (50, 2), (75, 2), (100, 2), (250, 3), (500, 4), (750, 4), (1_000, 5))
COIN_MILESTONES = (
    10, 25, 100, 250, 500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000, 100_000, 250_000, 500_000,
    1_000_000, 2_000_000, 10_000_000, 25_000_000, 50_000_000,
)
# AP-only Coin milestones, only with the Star Locked shop + Prop Star Orbs = No Check: every shop
# slot needs Star Orbs and props aren't checks, so a new game has almost nothing to check. Money can always be ground
# out. Doubling from $15; none equals a game milestone. The mod checks them like the game's (banked Money).
EXTRA_COIN_MILESTONES = (15, 30, 60, 120, 240, 480, 960, 1_920, 3_840)
STAR_MILESTONES = (10, 25, 50, 100, 250, 500, 1_000, 2_500, 5_000, 9_999)
# (walls broken, Sledgehammer level needed)
WALL_MILESTONES = ((1, 1), (2, 1), (5, 1), (10, 1), (20, 2))


def gnome_milestone_name(n: int) -> str:
    return f"{n:,} Gnomes"


def prop_milestone_name(n: int) -> str:
    return f"{n:,} Props"


def coin_milestone_name(n: int) -> str:
    return f"{n:,} Coins"


def star_milestone_name(n: int) -> str:
    return f"{n:,} Stars"


def wall_milestone_name(n: int) -> str:
    return "Break 1 Wall" if n == 1 else f"Break {n} Walls"


def rewind_location_name(n: int) -> str:
    return f"Rewind {n}"


def buddy_tier_location_name(buddy: int, tier: int) -> str:
    """tier is 1..11 (Raspberry..Pumpkin)."""
    return f"Berry Buddy {buddy} - {BERRIES[tier]}"


def pedestal_location_name(tier: int) -> str:
    """tier is 0..11 (Blueberry..Pumpkin)."""
    return f"Golden Pedestal - {BERRIES[tier]}"


def cassette_location_name(n: int) -> str:
    return f"Cassette {n}"


def ending_location_name(ending: str) -> str:
    return f"{ending} Ending"
