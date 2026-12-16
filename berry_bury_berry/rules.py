"""
Logic: what the player must have received before each location counts as reachable.

Berry Bury Berry is an incremental game, so most logic is "can you earn X coins / Star Orbs yet?". Coin prices use the
daily income estimate in economy.py, and so is feeding the hole (juice a day, with Berry Blitz).
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING

from rule_builder.rules import CanReachLocation, CanReachRegion, Has, HasAll, HasFromList, Rule, True_
from worlds.generic.Rules import add_item_rule

from . import economy
from .data import (
    GAME_NAME,
    BELLADONNA_TIER, BERRIES, BLACK_STARS, BUDDY_TIER_UPGRADES, CASSETTE_BLACK_STARS, CASSETTE_COUNT, RED_STRING_DISTANCE,
    STAR_DOOR_CASSETTE, STAR_WAND_COSTS, COIN_MILESTONES, ENDINGS, GNOME_MILESTONES,
    PROP_MILESTONES, SHOP_LOCATION_NAMES, SHOP_PRICE_BY_LOCATION, VANILLA_MAX_BUDDIES,
    page_price, shop_orb_cost, shop_page_location_name, STAR_MILESTONES, WALL_MILESTONES, ZONES, buddy_tier_location_name,
    cassette_location_name, coin_milestone_name, ending_location_name, gnome_milestone_name, pedestal_location_name,
    prop_milestone_name, rewind_location_name, star_milestone_name, wall_milestone_name,
)
from .prop_data import PROPS, Prop
from .prop_orbs import PROP_STAR_ORBS
from .locations import GOAL_ENDING, PROP_LOCATION_NAMES, coin_milestones, prop_check_names
from .regions import entrance_name

if TYPE_CHECKING:
    from BaseClasses import CollectionState
    from NetUtils import JSONMessagePart
    from .world import BerryBuryBerryWorld

# Berry growers (playtests + game code): a Blueberry takes 8 / 1.25 = 6.4 s, so the flower and each Buddy grow
# 9 in a 60 s day, worth $1 each. Early checks should cost about 5 days of saving. A Plant Upgrade adds 2-3 spots but
# counts as one. WITHOUT the Vacuum a player carries one berry at a time, about 10 a day however many Buddies there are
# (second playtest: 150 in 15 days), so every grower only counts once the Vacuum is found.
GROWER_ITEMS = ("Progressive Berry Buddy", "Progressive Plant Upgrade")
BERRIES_PER_GROWER = 9
FREE_PRICE = 50  # about 5 days with the flower alone
MAX_GROWER_ITEMS = 9  # 7 Buddies + 2 Plant Upgrades: always in the pool

BELLADONNA_STAR_ORBS = 9_999


def has_growers(world: BerryBuryBerryWorld, count: int) -> Rule:
    # With an infinite day from the start, even the flower alone grows as many berries as needed.
    if count <= 0 or world.options.infinite_day_length == world.options.infinite_day_length.option_start_with:
        return True_()
    return Has("Vacuum") & HasFromList(*GROWER_ITEMS, count=count)


def star_locked(world: BerryBuryBerryWorld) -> bool:
    return world.options.shop_style == world.options.shop_style.option_star_locked


def economy_setup(world: BerryBuryBerryWorld) -> economy.Setup:
    o = world.options
    return economy.Setup(
        infinite_day=o.infinite_day_length == o.infinite_day_length.option_start_with,
        infinite_fuel=o.infinite_hole_movement == o.infinite_hole_movement.option_start_with,
        tier_items=bool(o.buddy_tier_sanity),
        auto_tiers=star_locked(world),
        no_walls=bool(o.no_walls),
        hole_direct=o.hole_growth == o.hole_growth.option_progressive_direct,
        hole_vanilla=o.hole_growth == o.hole_growth.option_vanilla,
        first_eat_no_orbs=o.prop_star_orbs == o.prop_star_orbs.option_first_eat_check_only,
        first_rewind=world.rewind_cost(1),
        # Rewind Growth Bonus: as many growing Rewinds as there would be Progressive Berry Growth items without it.
        rewind_growth=tuple(world.rewind_cost(n) for n in range(1, o.rewind_check_count.value + 1))
        if o.rewind_growth_bonus else (),
    )


@dataclasses.dataclass()
class CanEarn(Rule["BerryBuryBerryWorld"], game=GAME_NAME):
    """The estimated daily income (economy.py) pays `price` within a fair number of days."""

    price: int

    def _instantiate(self, world: BerryBuryBerryWorld) -> Rule.Resolved:
        return self.Resolved(self.price, economy_setup(world), player=world.player,
                             caching_enabled=getattr(world, "rule_caching_enabled", False))

    class Resolved(Rule.Resolved):
        price: int
        setup: economy.Setup

        def _evaluate(self, state: CollectionState) -> bool:
            have = state.prog_items[self.player]
            return economy.can_earn(tuple(have[name] for name in economy.ITEMS), self.setup, self.price)

        def item_dependencies(self) -> dict[str, set[int]]:
            return {name: {id(self)} for name in economy.ITEMS}

        def explain_json(self, state: CollectionState | None = None) -> list[JSONMessagePart]:
            return [{"type": "text", "text": str(self)}]

        def __str__(self) -> str:
            return f"Can earn ${self.price:,}"


@dataclasses.dataclass()
class CanFeed(Rule["BerryBuryBerryWorld"], game=GAME_NAME):
    """
    The hole can be fed up to `level` (economy.feed_level): one day's juice (berries x tier + 1, x3 on a Berry Blitz
    day) reaches that level's requirement; levels 2 and 3 also by growers alone.
    """

    level: int

    def _instantiate(self, world: BerryBuryBerryWorld) -> Rule.Resolved:
        return self.Resolved(self.level, economy_setup(world), player=world.player,
                             caching_enabled=getattr(world, "rule_caching_enabled", False))

    class Resolved(Rule.Resolved):
        level: int
        setup: economy.Setup

        def _evaluate(self, state: CollectionState) -> bool:
            have = state.prog_items[self.player]
            return economy.feed_level(tuple(have[name] for name in economy.ITEMS), self.setup) >= self.level

        def item_dependencies(self) -> dict[str, set[int]]:
            return {name: {id(self)} for name in economy.ITEMS}

        def explain_json(self, state: CollectionState | None = None) -> list[JSONMessagePart]:
            return [{"type": "text", "text": str(self)}]

        def __str__(self) -> str:
            return f"Can feed the hole to level {self.level}"


# Price gates (from two vanilla playthroughs): prices above a gate need the item. Income really comes from
# new areas (orbs -> Buddy tiers) and ability days (hole levels), and the gates keep the fill from hiding a Sledgehammer
# or an ability on a slot costing millions. Vanilla: both abilities before Rewind 1 ($10k), Sledgehammer 2 bought
# after things up to ~$10k, 3 after ~$100k, 4 after ~$1M. Sledgehammer 1 is placed in the first days (world.pre_fill).
ABILITY_GATE = 10_000                                          # Berry Blitz and Berry Fountain
SLEDGEHAMMER_GATES = ((2, 15_000), (3, 250_000), (4, 1_500_000))  # (hammers, price)


def price_gates(world: BerryBuryBerryWorld, coins: int) -> Rule:
    rule: Rule = True_()
    if coins > ABILITY_GATE:
        rule = HasAll("Berry Blitz", "Berry Fountain")
    hammers = 0 if world.options.no_walls else max((n for n, gate in SLEDGEHAMMER_GATES if coins > gate), default=0)
    if hammers:
        rule = _and(rule, Has("Progressive Sledgehammer", count=hammers))
    return rule


# Both abilities come with Sledgehammer 2: in six 2-player test seeds the price gate alone left an
# ability on an Area 5 prop or late in the other player's game in half of the games. So Area 3 (behind wall set 2)
# needs them too, also with No Walls.
ABILITIES = ("Berry Blitz", "Berry Fountain")
ABILITY_ZONE = 3


def can_afford(world: BerryBuryBerryWorld, coins: int) -> Rule:
    if coins <= FREE_PRICE:
        return True_()
    return _and(price_gates(world, coins), CanEarn(coins))


# The Star Orb Generator rolls for a 1-orb every time the hole eats a berry (AnomalousMaterial_Manager): the chance
# starts at 1/L and grows by 1/L per miss (guaranteed by the L-th berry); L = 20 + 30 per orb made, max 200, never reset.
# That settles at ~17 berries per orb (~2,600 berries for 150 orbs). The logic lets it cover Star Orb costs up to this
# many on its own. Tune by playtesting.
GENERATOR_STAR_ORBS = 150
# (max orbs, growers needed to eat enough berries in a reasonable time)
GENERATOR_BANDS = ((10, 2), (25, 5), (50, 7), (150, MAX_GROWER_ITEMS))


def can_collect_star_orbs(world: BerryBuryBerryWorld, amount: int) -> Rule:
    """
    `amount` Star Orbs banked. Only props and the Star Orb Generator give orbs; PopGun and Auto
    Star Orb Popper just make collecting easier. Props drop 18,807 orbs in a full clear (Zone 1: 79, 2: 382,
    3: 1,356, 4: 4,437, 5: 12,548; prop_orbs.py), and come back every run.
    Rule: the smallest zone + hole level where ONE run of props is worth `amount`, eating the nearest ones first.
    With Prop Star Orbs = First Eat Check Only, a prop drops nothing the first time, so its orbs need a second run:
    the first Rewind must be affordable.
    """
    if amount <= 0:
        return True_()
    rule = _star_orbs_from_props(world, amount)
    if world.options.prop_star_orbs == world.options.prop_star_orbs.option_first_eat_check_only:
        rule = _and(rule, can_afford(world, world.rewind_cost(1)))
    if amount <= GENERATOR_STAR_ORBS:
        growers = next(n for top, n in GENERATOR_BANDS if amount <= top)
        rule = rule | _and(Has("Star Orb Generator"), has_growers(world, growers))
    return rule


_ORB_PROPS = [p for p in PROPS if PROP_STAR_ORBS.get(p.index) and p.name != "Taxi"
              and not p.name.startswith("Speech Bubble - ")]


def _star_orbs_from_props(world: BerryBuryBerryWorld, amount: int) -> Rule:
    for zone in range(1, len(ZONES) + 1):
        for level in range(1, 21):
            total = 0
            for p in sorted((p for p in _ORB_PROPS if p.zone <= zone and p.hole <= level), key=lambda p: p.distance):
                total += PROP_STAR_ORBS[p.index]
                if total >= amount:
                    return _and(prop_zone_access(world, zone),
                                _and(hole_level(world, level), can_travel(world, p.distance)))
    raise ValueError(f"{amount:,} Star Orbs can't be collected in one run")


def buddy_tier_star_orbs(tier: int) -> int:
    """
    Star Orbs to bring one Buddy from Blueberry to `tier`: every Star Wand upgrade on the way, from
    ONE map run like the economy estimate (ORB_RUNS). Watermelon (3,196) then needs Area 4 and Pumpkin (6,396) Area 5,
    which matches vanilla run 2 (first Watermelon on day 84 with Area 4 open, first Pumpkin on day 99 with Area 5).
    """
    return sum(STAR_WAND_COSTS[1:tier + 1])


def _and(a: Rule, b: Rule) -> Rule:
    if isinstance(a, True_):
        return b
    if isinstance(b, True_):
        return a
    return a & b


def hole_level(world: BerryBuryBerryWorld, level: int) -> Rule:
    """The hole can be grown to `level` (1-20) within a run."""
    if level <= 1:
        return True_()
    mode = world.options.hole_growth
    items: Rule = Has("Progressive Hole Size", count=level - 1)
    if mode == mode.option_progressive_direct:
        return items
    feed: Rule = CanFeed(level)
    if mode == mode.option_vanilla:
        return feed
    return _and(items, feed)


# Speech-bubble props only appear once their upgrade is unlocked (SpeechBubbleConditionChecker). In vanilla, most of
# them vanish (and count as eaten) after the first Rewind, and Sun Beam Timer only shows on day 1: the mod must keep
# them on the map until their check is sent. "Basic Controls" and "Sun Beam Timer" need nothing.
# Unlike other props, speech bubbles CAN be picked up and carried to the hole, so they don't need Movable Hole. They
# still need a big enough hole (level 3, or 1 with the Fountain; the starting hole is too small).
SPEECH_BUBBLE_ITEMS = {
    "Speech Bubble - Star Pipe": "Star Orb Generator",
    "Speech Bubble - Star Wand": "Star Wand",
    "Speech Bubble - Hammer": "Progressive Sledgehammer",
    "Speech Bubble - Broom": "Vacuum",  # the Vacuum unlocks the broom
    "Speech Bubble - Vacuum": "Vacuum",
    "Speech Bubble - Bubble": "Bibble",
    "Speech Bubble - Berry Blitz Ability": "Berry Blitz",
    "Speech Bubble - Big Hole Ability (1)": "Berry Fountain",
    "Speech Bubble - Hole Move Tutorial": "Movable Hole",
    "Speech Bubble - Chainsaw": "Chainsaw",
}


def hole_fits(world: BerryBuryBerryWorld, hole: int, hole_with_fountain: int) -> Rule:
    """The hole is big enough: either on its own, or with the Berry Fountain's +25 size boost."""
    rule = hole_level(world, hole)
    if hole_with_fountain < hole:
        rule = rule | (Has("Berry Fountain") & hole_level(world, hole_with_fountain))
    return rule


# --- Hole movement (GameManager.HandleHoleMoving) ---------------------------------------------------------------------
# The hole starts every morning at the centre of Zone 1 and can only move during the day. Moving burns 10 fuel per
# second (any speed, any hole size); the tank (Hole Movement Range) refills each morning; only berries refuel it on the
# way (berry tier + 1 each; props give ~0). So reaching a prop at distance D with speed v takes D / v seconds and
# 10 * D / v fuel.
HOLE_SPEEDS = (0.8, 1.15, 1.65, 2.3)                                  # by Progressive Hole Movement Speed count
DAY_LENGTHS = (60, 70, 80, 90, 110, 130, 150, 170, 200, float("inf"))  # by Progressive Day Length count (9th = infinite)
FUEL_TANKS = (25, 50, 100, 150, 250, 350, 450, 550, 850, float("inf"))  # by Range count (9th = infinite)
FUEL_PER_SECOND = 10
# The trip may use this share of the day (a guess; the rest is aiming and feeding). Berries fed on the way: 1 fuel per
# Blueberry, BERRIES_PER_GROWER per grower with the Vacuum, next to nothing without it (better berries give more, which the logic ignores to stay safe).
DAY_SHARE_FOR_TRAVEL = 0.75
FEED_NO_VACUUM = 2  # second playtest: Range 1 (tank 50) barely reached a prop 3.6 away
FEED_INFINITE_DAY = 400  # fuel from berries when the day never ends


def round_distance(distance: float) -> float:
    """Round UP, so nearby props share one rule: finer steps near the start, where every bit of fuel counts."""
    if distance <= 5:
        return distance
    step = 1 if distance <= 10 else 5
    return -(-distance // step) * step


def _ng_plus_table(table: tuple[float, ...], mode: int) -> tuple[float, ...]:
    """
    Day lengths / fuel tanks by item count, for an NG+ modifier option (off / item / start_with). The last entry of
    `table` is the infinite one: the 9th item with `item`, from the start with `start_with`, never with `off`.
    """
    if mode == 2:  # start_with
        return (float("inf"),)
    return table if mode == 1 else table[:-1]


def _movement_options(distance: float, day_lengths: tuple[float, ...],
                      fuel_tanks: tuple[float, ...],
                      endless_day: bool) -> list[tuple[int, int, int, int]]:
    """Minimal (speed, day length, range, grower) item counts that let the hole reach `distance` in one day."""
    found: list[tuple[int, int, int, int]] = []
    for s, speed in enumerate(HOLE_SPEEDS):
        seconds = distance / speed
        d = next((i for i, day in enumerate(day_lengths) if day * DAY_SHARE_FOR_TRAVEL >= seconds), None)
        if d is None:
            continue
        for r, tank in enumerate(fuel_tanks):
            for g in range(MAX_GROWER_ITEMS + 1):
                # g = 0: no Vacuum. g > 0: has_growers also asks for the Vacuum.
                feed = (FEED_INFINITE_DAY if endless_day else
                        BERRIES_PER_GROWER * (1 + g) if g else FEED_NO_VACUUM)
                if tank + feed >= seconds * FUEL_PER_SECOND:
                    found.append((s, d, r, g))
                    break
    # Drop options another option beats on every count.
    return [o for o in found if not any(p != o and all(a <= b for a, b in zip(p, o)) for p in found)]


def can_travel(world: BerryBuryBerryWorld, distance: float) -> Rule:
    """Movable Hole + enough Speed / Day Length / Range to reach `distance` (from the hole's start) in one day."""
    distance = round_distance(distance)
    options = _movement_options(distance,
                                _ng_plus_table(DAY_LENGTHS, world.options.infinite_day_length.value),
                                _ng_plus_table(FUEL_TANKS, world.options.infinite_hole_movement.value),
                                world.options.infinite_day_length.value == 2)
    if not options:
        raise ValueError(f"distance {distance} can never be reached")
    rule: Rule | None = None
    for counts in options:
        option: Rule = True_()
        for item, n in zip(("Progressive Hole Movement Speed", "Progressive Day Length",
                            "Progressive Hole Movement Range"), counts):
            if n:
                option = _and(option, Has(item, count=n))
        option = _and(option, has_growers(world, counts[3]))
        if isinstance(option, True_):
            rule = option
            break
        rule = option if rule is None else rule | option
    return _and(Has("Movable Hole"), rule)


def prop_zone_access(world: BerryBuryBerryWorld, zone: int) -> Rule:
    """
    The hole can get to props in `zone`: through broken walls (the region). Sending the hole blindly over an unbroken
    wall is a trick and not in logic.
    """
    if zone == 1 or (world.options.no_walls and zone < ABILITY_ZONE):
        return True_()
    return CanReachRegion(ZONES[zone - 1])


def can_eat(world: BerryBuryBerryWorld, hole: int, hole_with_fountain: int, distance: float) -> Rule:
    """
    The hole can travel to a prop and is big enough for it. Props can't be picked up: the hole has to go to them.
    Zone access is NOT included (see prop_zone_access).
    """
    return _and(can_travel(world, distance), hole_fits(world, hole, hole_with_fountain))


def can_eat_all(world: BerryBuryBerryWorld, props: list[Prop]) -> Rule:
    """Every prop in `props`, including zone access. Safe simplification: the worst prop for every part."""
    return _and(
        prop_zone_access(world, max(p.zone for p in props)),
        can_eat(world, max(p.hole for p in props), max(p.hole_with_fountain for p in props),
                max(p.distance for p in props)),
    )


def milestone_rule(world: BerryBuryBerryWorld, count: int, zone: int, gnomes_only: bool) -> Rule:
    """
    'Eat `count` props (or gnomes)': the smallest hole level at which `count` props exist in the zones up to `zone`
    (or farther), and the hole can travel to the `count`-th nearest of them.
    """
    pool = [p for p in PROPS if (p.gnome or not gnomes_only) and not p.name.startswith("Speech Bubble - ")]
    for z in range(zone, len(ZONES) + 1):
        for level in range(1, 21):
            fits = sorted(p.distance for p in pool if p.zone <= z and p.hole <= level)
            if len(fits) >= count:
                rule = _and(can_travel(world, fits[count - 1]), hole_level(world, level))
                return rule if z == zone else _and(prop_zone_access(world, z), rule)
    raise ValueError(f"milestone {count} can never be reached")


def can_reach_buddy_tier(world: BerryBuryBerryWorld, buddy: int, tier: int) -> Rule:
    """Buddy number `buddy` upgraded to berry index `tier` (0 = Blueberry, the starting tier)."""
    rule: Rule = Has("Progressive Berry Buddy", count=buddy)
    if tier == 0:
        return rule
    if star_locked(world):  # the Buddy Tier items upgrade every Buddy; no Star Wand, no orbs
        return rule & Has("Progressive Buddy Tier", count=tier)
    rule = rule & Has("Star Wand") & can_collect_star_orbs(world, buddy_tier_star_orbs(tier))
    if world.options.buddy_tier_sanity:
        rule = rule & Has("Progressive Buddy Tier", count=tier)
    return rule


def can_cross_wall_set(world: BerryBuryBerryWorld, wall_set: int) -> Rule:
    # Sledgehammer N breaks wall set N. The Chainsaw only breaks walls the hammer already can, so it adds nothing.
    if world.options.no_walls:
        return True_()
    return Has("Progressive Sledgehammer", count=wall_set)


def all_black_stars() -> Rule:
    rule: Rule = CanReachLocation(BLACK_STARS[0])
    for name in BLACK_STARS[1:]:
        rule = rule & CanReachLocation(name)
    return rule


TAXI_DAY_LENGTH_ITEMS = 3  # a 90 s day; the taxi arrives at 75 s. Its stop point is unknown: distance = farthest prop.


def taxi_rule(world: BerryBuryBerryWorld) -> Rule:
    taxi = next(p for p in PROPS if p.name == "Taxi")
    rule = _and(prop_zone_access(world, taxi.zone), can_eat(world, taxi.hole, taxi.hole_with_fountain, taxi.distance))
    # Its 75 s countdown runs on real time while the day is active (Taxi_SplineHandler), not on the day timer, so an
    # infinite day from the start is long enough.
    if world.options.infinite_day_length != world.options.infinite_day_length.option_start_with:
        rule = _and(rule, Has("Progressive Day Length", count=TAXI_DAY_LENGTH_ITEMS))
    return rule


def all_props(world: BerryBuryBerryWorld) -> Rule:
    return can_eat_all(world, [p for p in PROPS if not p.name.startswith("Speech Bubble - ")])


def ending_rules(world: BerryBuryBerryWorld) -> dict[str, Rule]:
    outer_wall = CanReachRegion(ZONES[-1])
    if star_locked(world):  # the 12th Buddy Tier item makes a Buddy the Belladonna Buddy
        belladonna = can_reach_buddy_tier(world, 1, BELLADONNA_TIER)
    else:
        belladonna = (
            can_reach_buddy_tier(world, 1, BUDDY_TIER_UPGRADES) & can_collect_star_orbs(world, BELLADONNA_STAR_ORBS)
        )
    return {
        "Happiness": Has("Star Key") & outer_wall,
        # Final cassette + grey disk. The final cassette needs all black stars, the disk is vanilla.
        "Chainsaw": all_black_stars(),
        # Every gnome in one run (gnomes sit in every zone), then the red disk.
        "Gnome": can_eat_all(world, [p for p in PROPS if p.gnome]),
        "Belladonna Buddy": belladonna,
    }


def set_all_rules(world: BerryBuryBerryWorld) -> None:
    options = world.options

    for i in range(1, len(ZONES)):
        rule = can_cross_wall_set(world, i)
        if i + 1 == ABILITY_ZONE:
            rule = _and(rule, HasAll(*ABILITIES))
        if not isinstance(rule, True_):
            world.set_rule(world.get_entrance(entrance_name(i)), rule)

    # Shop: buying a slot needs its page's price. The purchase chain is implied, because every slot's chain only holds
    # cheaper slots (checked in the scene). Shop N also needs the (N-1)-th Rewind.
    # Star Locked: a slot is unlocked with Star Orbs first. Its chain only holds cheaper slots, so it is enough that ONE
    # run's orbs pay for the slot itself (a safe simplification: orbs carry over between runs).
    for page in range(1, world.shop_pages + 1):
        opener = world.rewind_cost(page - 1) if page > 1 else 0
        for loc in SHOP_LOCATION_NAMES:
            location = world.get_location(shop_page_location_name(page, loc))
            price = max(opener, page_price(SHOP_PRICE_BY_LOCATION[loc], page, world.shop_pages))
            rule: Rule = can_afford(world, price)
            if star_locked(world):
                rule = _and(rule, can_collect_star_orbs(
                    world, shop_orb_cost(SHOP_PRICE_BY_LOCATION[loc], page, world.shop_pages)))
            if not isinstance(rule, True_):
                world.set_rule(location, rule)
            # Your own Fuel Refill never sits in your own shop: a new day already starts with a full tank.
            add_item_rule(location, lambda item, p=world.player: not (item.player == p and item.name == "Fuel Refill"))

    if options.rewind_checks:
        for n in range(1, options.rewind_check_count.value + 1):
            world.set_rule(world.get_location(rewind_location_name(n)), can_afford(world, world.rewind_cost(n)))

    for n in coin_milestones(world):
        if n > FREE_PRICE:
            world.set_rule(world.get_location(coin_milestone_name(n)), can_afford(world, n))
    for n in STAR_MILESTONES:
        world.set_rule(world.get_location(star_milestone_name(n)), can_collect_star_orbs(world, n))
    for n, zone in PROP_MILESTONES:
        world.set_rule(world.get_location(prop_milestone_name(n)), milestone_rule(world, n, zone, False))
    for n, zone in GNOME_MILESTONES:
        world.set_rule(world.get_location(gnome_milestone_name(n)), milestone_rule(world, n, zone, True))

    # Props: zone access + travel + hole size. Identical rules are shared (distances are bucketed in can_travel).
    eat_rules: dict[tuple[int, int, int, float], Rule] = {}
    prop_checks = set(prop_check_names(world))
    for prop in PROPS:
        location = PROP_LOCATION_NAMES[prop.name]
        if prop.name == "Taxi" or location not in prop_checks:
            continue  # the Taxi is set below with the black star
        if prop.name.startswith("Speech Bubble - "):
            rule = hole_fits(world, prop.hole, prop.hole_with_fountain)
            if prop.name in SPEECH_BUBBLE_ITEMS:
                rule = _and(Has(SPEECH_BUBBLE_ITEMS[prop.name]), rule)
            if not isinstance(rule, True_):
                world.set_rule(world.get_location(location), rule)
            continue
        key = (prop.zone, prop.hole, prop.hole_with_fountain, round_distance(prop.distance))
        if key not in eat_rules:
            eat_rules[key] = _and(prop_zone_access(world, prop.zone),
                                  can_eat(world, prop.hole, prop.hole_with_fountain, prop.distance))
        world.set_rule(world.get_location(location), eat_rules[key])

    for n, hammer in [] if options.no_walls else WALL_MILESTONES:
        world.set_rule(world.get_location(wall_milestone_name(n)), Has("Progressive Sledgehammer", count=hammer))

    if options.buddy_tier_sanity and not star_locked(world):
        for b in range(1, VANILLA_MAX_BUDDIES + 1):
            for t in range(1, BUDDY_TIER_UPGRADES + 1):
                world.set_rule(world.get_location(buddy_tier_location_name(b, t)), can_reach_buddy_tier(world, b, t))

    # Golden berries of a type only drop from a Buddy at that tier (or the plant, which drops up to the best Buddy's
    # tier), so pedestal N needs some Buddy at tier N.
    pedestal_rules = [can_reach_buddy_tier(world, 1, t) for t in range(len(BERRIES))]
    if options.golden_pedestal_sanity:
        for t, rule in enumerate(pedestal_rules):
            # The pedestals are on a higher level of the display room that needs the Bibble.
            world.set_rule(world.get_location(pedestal_location_name(t)), Has("Bibble") & rule)

    # Black stars. Zones are set in locations.py (data.BLACK_STAR_ZONES); these are the extra requirements.
    # Golden Idols: all 12 pedestals (the Pumpkin one implies the others).
    world.set_rule(world.get_location("Black Star - Golden Idols"), Has("Bibble") & pedestal_rules[-1])
    # Picture Memory needs only Zone 2 (tiles are selected with berries picked up by hand). Red String is under the
    # ground layer of the final zone: the hole has to travel there to reveal it.
    world.set_rule(world.get_location("Black Star - Red String Puzzle"), can_travel(world, RED_STRING_DISTANCE))
    # Smoothie: the Chainsaw is the blender, and the smoothie needs berries up to the highest tier in the recipe.
    smoothie_tier = max(i for i, n in enumerate(world.smoothie_recipe) if n)
    world.set_rule(world.get_location("Black Star - Smoothie Puzzle"),
                   Has("Chainsaw") & pedestal_rules[smoothie_tier])
    # The taxi drives in 75 s into the day (Taxi_SplineHandler.animationStartTime) and waits 5 s; eating it completes
    # the puzzle. Both the prop check and the black star need its rule.
    world.set_rule(world.get_location("Black Star - Taxi Puzzle"), taxi_rule(world))
    taxi = PROP_LOCATION_NAMES["Taxi"]
    if taxi in prop_checks:
        world.set_rule(world.get_location(taxi), taxi_rule(world))

    if options.cassette_sanity:
        # Cassette 13 appears after opening the PC's Trash, which needs all 7 black stars.
        world.set_rule(world.get_location(cassette_location_name(CASSETTE_COUNT)), all_black_stars())
        world.set_rule(world.get_location(cassette_location_name(STAR_DOOR_CASSETTE)), Has("Star Key"))
        for n, stars in CASSETTE_BLACK_STARS.items():
            rule: Rule = CanReachLocation(stars[0])
            for star in stars[1:]:
                rule = rule & CanReachLocation(star)
            world.set_rule(world.get_location(cassette_location_name(n)), rule)

    endings = ending_rules(world)
    goal_ending = GOAL_ENDING.get(options.goal.value)
    for ending in ENDINGS:
        if ending != goal_ending:
            world.set_rule(world.get_location(ending_location_name(ending)), endings[ending])

    set_goal(world, endings)


def set_goal(world: BerryBuryBerryWorld, endings: dict[str, Rule]) -> None:
    goal = world.options.goal
    every_ending = endings["Happiness"] & endings["Chainsaw"] & endings["Gnome"] & endings["Belladonna Buddy"]
    if goal == goal.option_consume_all_props:
        rule = all_props(world)
    elif goal == goal.option_all_endings:
        rule = every_ending
    elif goal == goal.option_all_endings_and_props:
        rule = every_ending & all_props(world)
    else:
        rule = endings[GOAL_ENDING[goal.value]]

    rewinds = world.options.rewind_goal_count.value
    if rewinds > 0:
        # Each Rewind must be afforded within a single run; the most expensive one bounds the rest.
        rule = _and(rule, can_afford(world, max(world.rewind_cost(n) for n in range(1, rewinds + 1))))

    world.set_rule(world.get_location("Goal"), rule)
    world.set_completion_rule(Has("Victory"))
