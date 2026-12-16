from __future__ import annotations

import re
from typing import TYPE_CHECKING

from BaseClasses import Location

from . import items
from .data import MAX_SHOP_PAGES, SHOP_LOCATION_NAMES, shop_page_location_id, shop_page_location_name
from .prop_data import PROPS
from .data import (
    BERRIES, BLACK_STAR_ZONES, BLACK_STARS, BUDDY_TIER_UPGRADES, CASSETTE_COUNT, CASSETTE_ZONES, DISPLAY_ROOM_ZONE, COIN_MILESTONES, ENDINGS, EXTRA_COIN_MILESTONES, GAME_NAME,
    GNOME_MILESTONES, MAX_REWINDS, PROP_MILESTONES, SHOP_REGION, SHOP_UPGRADES, STAR_MILESTONES, VANILLA_MAX_BUDDIES,
    WALL_MILESTONES, ZONES, buddy_tier_location_name, cassette_location_name, coin_milestone_name,
    ending_location_name, gnome_milestone_name, pedestal_location_name, prop_milestone_name, rewind_location_name,
    star_milestone_name, wall_milestone_name,
)

if TYPE_CHECKING:
    from .world import BerryBuryBerryWorld

# ---------------------------------------------------------------------------------------------------------------------
# Location IDs. Every location that can exist under ANY options must be listed. Permanent once released: append only.
#   1-199 shop · 200-299 rewinds · 300-399 milestones · 400-449 black stars · 450-469 endings
#   600-649 golden pedestals · 650-699 cassettes · 700-999 reserved (walls) · 1000-1999 buddy tiers
#   2000+ props (2000 + index in the game's milestoneObjects_MasterList) · 5001-8387 shop pages 2-35
# ---------------------------------------------------------------------------------------------------------------------
LOCATION_NAME_TO_ID: dict[str, int] = {}

_shop_names = [loc for up in SHOP_UPGRADES for loc in up.location_names]
LOCATION_NAME_TO_ID.update({name: i for i, name in enumerate(_shop_names, start=1)})

LOCATION_NAME_TO_ID.update({rewind_location_name(n): 200 + n for n in range(1, MAX_REWINDS + 1)})

_milestone_names = (
    [gnome_milestone_name(n) for n, _ in GNOME_MILESTONES]
    + [prop_milestone_name(n) for n, _ in PROP_MILESTONES]
    + [coin_milestone_name(n) for n in COIN_MILESTONES]
    + [star_milestone_name(n) for n in STAR_MILESTONES]
    + [wall_milestone_name(n) for n, _ in WALL_MILESTONES]
)
LOCATION_NAME_TO_ID.update({name: i for i, name in enumerate(_milestone_names, start=300)})
# AP-only Coin milestones come after the game's milestones (IDs 348-356).
LOCATION_NAME_TO_ID.update({coin_milestone_name(n): i
                            for i, n in enumerate(EXTRA_COIN_MILESTONES, start=300 + len(_milestone_names))})

LOCATION_NAME_TO_ID.update({name: i for i, name in enumerate(BLACK_STARS, start=400)})
LOCATION_NAME_TO_ID.update({ending_location_name(e): i for i, e in enumerate(ENDINGS, start=450)})
LOCATION_NAME_TO_ID.update({pedestal_location_name(t): 600 + t for t in range(len(BERRIES))})
LOCATION_NAME_TO_ID.update({cassette_location_name(n): 650 + n for n in range(1, CASSETTE_COUNT + 1)})
LOCATION_NAME_TO_ID.update({
    buddy_tier_location_name(b, t): 1000 + (b - 1) * 20 + t
    for b in range(1, VANILLA_MAX_BUDDIES + 1)
    for t in range(1, BUDDY_TIER_UPGRADES + 1)
})

def _prop_location_names() -> dict[str, str]:
    """Internal prop name -> the location name players see in hints and item messages.

    Copies of a prop are numbered per area, nearest to the hole's starting point first: 'Rock 3 (Area 1)'. A prop
    with only one copy in its area gets no number: 'Taxi (Area 5)'. Rock and Gnome model variants count together.
    Speech bubbles keep their own names (all are in Area 1 and carried to the hole).
    """
    names: dict[str, str] = {}
    groups: dict[tuple[str, int], list] = {}
    for prop in PROPS:
        if prop.name.startswith("Speech Bubble - "):
            names[prop.name] = re.sub(r" \(\d+\)$", "", prop.name)
            continue
        base = re.sub(r" \(\d+\)$", "", prop.name)
        base = re.sub(r" #\d+$", "", base)
        for family in ("Rock", "Gnome"):
            if base.startswith(family + " "):
                base = family
        groups.setdefault((base, prop.zone), []).append(prop)
    for (base, zone), props in groups.items():
        props.sort(key=lambda p: (p.distance, p.index))
        for n, prop in enumerate(props, 1):
            names[prop.name] = f"{base} (Area {zone})" if len(props) == 1 else f"{base} {n} (Area {zone})"
    assert len(set(names.values())) == len(PROPS), "prop location names must be unique"
    return names


PROP_LOCATION_NAMES = _prop_location_names()

LOCATION_NAME_TO_ID.update({PROP_LOCATION_NAMES[prop.name]: 2000 + prop.index for prop in PROPS})
LOCATION_NAME_TO_ID.update({
    shop_page_location_name(page, loc): shop_page_location_id(page, i)
    for page in range(2, MAX_SHOP_PAGES + 1)
    for i, loc in enumerate(SHOP_LOCATION_NAMES)
})

location_name_groups: dict[str, set[str]] = {
    "Props": set(PROP_LOCATION_NAMES.values()),
    "Gnomes": {PROP_LOCATION_NAMES[prop.name] for prop in PROPS if prop.gnome},
    **{f"{ZONES[z - 1]} Props": {PROP_LOCATION_NAMES[prop.name] for prop in PROPS if prop.zone == z}
       for z in range(1, len(ZONES) + 1)},
    "Shop": {shop_page_location_name(page, loc) for page in range(1, MAX_SHOP_PAGES + 1) for loc in SHOP_LOCATION_NAMES},
    **{f"Shop {page}": {shop_page_location_name(page, loc) for loc in SHOP_LOCATION_NAMES}
       for page in range(1, MAX_SHOP_PAGES + 1)},
    "Rewinds": {rewind_location_name(n) for n in range(1, MAX_REWINDS + 1)},
    "Black Stars": set(BLACK_STARS),
    "Endings": {ending_location_name(e) for e in ENDINGS},
    "Golden Pedestals": {pedestal_location_name(t) for t in range(len(BERRIES))},
    "Cassettes": {cassette_location_name(n) for n in range(1, CASSETTE_COUNT + 1)},
}

# Props that can't exist with the No Walls option: the Hammer speech bubble only appears once the Sledgehammer is
# unlocked, and No Walls removes the Sledgehammer items.
NO_WALLS_REMOVED_PROPS = ("Speech Bubble - Hammer",)
# Never a check: the PopGun is Useful only, so its bubble would hold a check behind a useless item.
NEVER_CHECK_PROPS = ("Speech Bubble - Popgun Tutorial",)
# Not a check with the Star Locked shop style: it has no Star Wand item.
STAR_LOCKED_REMOVED_PROPS = ("Speech Bubble - Star Wand",)


def coin_milestones(world: BerryBuryBerryWorld) -> tuple[int, ...]:
    """The game's Coin milestones, plus the AP-only ones with the Star Locked shop + Prop Star Orbs = No Check."""
    options = world.options
    if (options.shop_style == options.shop_style.option_star_locked
            and options.prop_star_orbs == options.prop_star_orbs.option_no_check):
        return tuple(sorted(COIN_MILESTONES + EXTRA_COIN_MILESTONES))
    return COIN_MILESTONES


def prop_check_names(world: BerryBuryBerryWorld) -> list[str]:
    """The location names of the props that are checks with this player's options."""
    options = world.options
    if options.prop_star_orbs == options.prop_star_orbs.option_no_check:
        return []
    skip = set(NEVER_CHECK_PROPS)
    if options.no_walls:
        skip |= set(NO_WALLS_REMOVED_PROPS)
    if options.shop_style == options.shop_style.option_star_locked:
        skip |= set(STAR_LOCKED_REMOVED_PROPS)
    return [PROP_LOCATION_NAMES[prop.name] for prop in PROPS if prop.name not in skip]

GOAL_ENDING = {1: "Happiness", 2: "Chainsaw", 3: "Gnome", 4: "Belladonna Buddy"}
"""Goal option value -> the ending that IS the goal (so it isn't also a check)."""


class BerryBuryBerryLocation(Location):
    game = GAME_NAME


def _add(world: BerryBuryBerryWorld, region_name: str, names: list[str]) -> None:
    world.get_region(region_name).add_locations(
        {name: LOCATION_NAME_TO_ID[name] for name in names}, BerryBuryBerryLocation
    )


def create_all_locations(world: BerryBuryBerryWorld) -> None:
    options = world.options

    # Shop + rewinds: bought from the upgrade screen.
    _add(world, SHOP_REGION, _shop_names)
    # Extra shop pages (the effective count can be lowered in generate_early, see world.py).
    for page in range(2, world.shop_pages + 1):
        _add(world, SHOP_REGION, [shop_page_location_name(page, loc) for loc in SHOP_LOCATION_NAMES])
    if options.rewind_checks:
        _add(world, SHOP_REGION, [rewind_location_name(n) for n in range(1, options.rewind_check_count.value + 1)])

    # Milestones. Coins/Stars/Walls get item rules in rules.py; gnome/prop counts depend on zone access.
    for n, zone in GNOME_MILESTONES:
        _add(world, ZONES[zone - 1], [gnome_milestone_name(n)])
    for n, zone in PROP_MILESTONES:
        _add(world, ZONES[zone - 1], [prop_milestone_name(n)])
    _add(world, "Zone 1", [coin_milestone_name(n) for n in coin_milestones(world)])
    _add(world, "Zone 1", [star_milestone_name(n) for n in STAR_MILESTONES])
    if not options.no_walls:
        _add(world, "Zone 1", [wall_milestone_name(n) for n, _ in WALL_MILESTONES])

    # Black stars, cassettes and pedestals in the zone they are in (data.py). Extra requirements are in rules.py.
    for name in BLACK_STARS:
        _add(world, ZONES[BLACK_STAR_ZONES[name] - 1], [name])
    if options.cassette_sanity:
        for n in range(1, CASSETTE_COUNT + 1):
            # Cassettes not lying in the world appear in the display room after black stars are solved.
            _add(world, ZONES[CASSETTE_ZONES.get(n, DISPLAY_ROOM_ZONE) - 1], [cassette_location_name(n)])
    if options.golden_pedestal_sanity:
        _add(world, ZONES[DISPLAY_ROOM_ZONE - 1], [pedestal_location_name(t) for t in range(len(BERRIES))])

    if options.buddy_tier_sanity and options.shop_style == options.shop_style.option_classic:
        _add(world, "Zone 1", [
            buddy_tier_location_name(b, t)
            for b in range(1, VANILLA_MAX_BUDDIES + 1)
            for t in range(1, BUDDY_TIER_UPGRADES + 1)
        ])

    # Every prop is a check (unless Prop Star Orbs = No Check), sent the first time it is eaten (props still reset on
    # Rewind). They all live in Zone 1 (where the hole starts); each prop's rule adds its own zone access, travel and
    # hole size (rules.py).
    _add(world, "Zone 1", prop_check_names(world))

    # Endings are checks too, except the one that is the goal.
    goal_ending = GOAL_ENDING.get(options.goal.value)
    _add(world, "Zone 1", [ending_location_name(e) for e in ENDINGS if e != goal_ending])

    # The goal itself is an event: a location holding the "Victory" item. Its rule is set in rules.py.
    world.get_region(SHOP_REGION).add_event(
        "Goal", "Victory", location_type=BerryBuryBerryLocation, item_type=items.BerryBuryBerryItem
    )
