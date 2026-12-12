from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Item, ItemClassification

from .data import (
    BELLADONNA_TIER, BUDDY_TIER_UPGRADES, FAST_COOLDOWN_MULTIPLIERS, FILLER_NAMES, GAME_NAME, HOLE_LEVELS, SHOP_LOCATION_NAMES,
    SHOP_UPGRADES,
    TRAP_NAMES,
)

if TYPE_CHECKING:
    from .world import BerryBuryBerryWorld

P = ItemClassification.progression
U = ItemClassification.useful
F = ItemClassification.filler
T = ItemClassification.trap

# ---------------------------------------------------------------------------------------------------------------------
# Item IDs. Permanent once released: append only.
# 1-99 shop upgrades · 100-149 other upgrades · 200-249 filler · 300-349 traps
# ---------------------------------------------------------------------------------------------------------------------
_SHOP_ITEM_NAMES = [up.item_name for up in SHOP_UPGRADES]

ITEM_NAME_TO_ID: dict[str, int] = {name: i for i, name in enumerate(_SHOP_ITEM_NAMES, start=1)}
ITEM_NAME_TO_ID.update({
    "Progressive Buddy Tier": 100,
    "Progressive Berry Growth": 101,
    "Progressive Hole Size": 102,
    "Progressive Fast Ability Cooldowns": 103,
    # Filler 200+, traps 300+. Retired, IDs kept unused: 208 Ability Recharge, 210 Growth Spurt,
    # 305 Cooldown Trap.
    "Coin Bundle": 200, "Star Orb (1)": 201, "Star Orb (5)": 202, "Star Orb (25)": 203, "Star Orb (100)": 204,
    "Berry Shower": 205, "Golden Touch": 206, "Fuel Refill": 207, "Daylight Bonus": 209,
    "Growth Slowdown Trap": 300, "Hole Tax Trap": 301, "Sundown Trap": 302, "Hole Recall Trap": 303,
    "Fuel Leak Trap": 304, "Golden Berry Rot Trap": 306, "Heavy Feet Trap": 307, "Vacuum Jam Trap": 308,
})
assert all(name in ITEM_NAME_TO_ID for name in (*FILLER_NAMES, *TRAP_NAMES))

# Items that make coins faster. Coin-price logic counts how many of these you have (see rules.py),
# so they must be progression.
INCOME_ITEMS = (
    "Progressive Berry Buddy",
    "Progressive Plant Upgrade",
    "Progressive Day Length",
    "Progressive Golden Berry Chance",
    "Progressive Golden Berry Multiplier",
    "Chainsaw",
    "Progressive JUICED Multiplier",
    "Progressive Berry Growth",
    # The hole level estimate counts the Blitz's bonus x duration (economy.BLITZ_SHARE).
    "Progressive Berry Blitz Bonus Growth",
    "Progressive Berry Blitz Duration",
)



DEFAULT_ITEM_CLASSIFICATIONS: dict[str, ItemClassification] = {name: U for name in _SHOP_ITEM_NAMES}
DEFAULT_ITEM_CLASSIFICATIONS.update({name: P for name in INCOME_ITEMS})
DEFAULT_ITEM_CLASSIFICATIONS.update({
    "Progressive Sledgehammer": P,  # opens zones
    "Star Wand": P,                 # Buddy tiers, Belladonna
    "Star Key": P,                  # Happiness ending
    "Progressive Buddy Tier": P,
    "Progressive Hole Size": P,    # bigger props
    "Progressive Fast Ability Cooldowns": U,  # NG+ modifier as an item; not in logic
    "Movable Hole": P,             # the hole must travel to every prop
    # Star Orbs come only from props and the Star Orb Generator. PopGun and Auto Star Orb Popper
    # only make orbs easier to collect: both Useful (the PopGun's speech bubble is not a check).
    "Star Orb Generator": P,
    "Progressive Hole Movement Speed": P,  # far props must be reached within one day ...
    "Progressive Hole Movement Range": P,  # ... and one tank of fuel (rules.can_travel)
    # Each of these makes a speech-bubble prop appear (rules.SPEECH_BUBBLE_ITEMS).
    "Vacuum": P,
    "Bibble": P,
    "Berry Blitz": P,
    "Berry Fountain": P,           # +25 hole size while active: the cheap way to eat big props
    **{name: F for name in FILLER_NAMES},
    **{name: T for name in TRAP_NAMES},
})

# Relative weights. Bigger Star Orbs and Golden Touch are rarer. Tune by playtesting.
FILLER_WEIGHTS = {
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
assert set(FILLER_WEIGHTS) == set(FILLER_NAMES)


def useless_filler_names(world: BerryBuryBerryWorld) -> set[str]:
    """Filler and traps that would do nothing with this player's options, so they never get rolled."""
    options = world.options
    names: set[str] = set()
    if options.infinite_day_length == options.infinite_day_length.option_start_with:
        names |= {"Daylight Bonus", "Sundown Trap"}
    if options.infinite_hole_movement == options.infinite_hole_movement.option_start_with:
        names |= {"Fuel Refill", "Fuel Leak Trap"}
    return names

item_name_groups: dict[str, set[str]] = {
    "Abilities": {"Berry Fountain", "Berry Blitz", "Bibble", "Movable Hole", "Progressive Fast Ability Cooldowns"},
    "Hole": {"Progressive Hole Size", "Berry Fountain", "Movable Hole"},
    "Tools": {"Vacuum", "Chainsaw", "Progressive Sledgehammer", "PopGun", "Star Wand"},
    "Traps": set(TRAP_NAMES),
    "Star Orbs": {name for name in FILLER_NAMES if name.startswith("Star Orb (")},
}


class BerryBuryBerryItem(Item):
    game = GAME_NAME


def create_item_with_correct_classification(world: BerryBuryBerryWorld, name: str) -> BerryBuryBerryItem:
    classification = DEFAULT_ITEM_CLASSIFICATIONS[name]
    return BerryBuryBerryItem(name, classification, ITEM_NAME_TO_ID[name], world.player)


def get_random_filler_item_name(world: BerryBuryBerryWorld) -> str:
    options = world.options
    useless = useless_filler_names(world)
    trap_weights = {name: options.trap_weights.get(name, 0) for name in TRAP_NAMES if name not in useless}
    filler_weights = {name: w for name, w in FILLER_WEIGHTS.items() if name not in useless}
    # Always use world.random so the same seed generates the same game.
    if sum(trap_weights.values()) > 0 and world.random.randint(0, 99) < options.trap_chance:
        return world.random.choices(list(trap_weights), weights=list(trap_weights.values()))[0]
    return world.random.choices(list(filler_weights), weights=list(filler_weights.values()))[0]


def get_item_counts(world: BerryBuryBerryWorld) -> dict[str, int]:
    """How many of each non-filler item goes into the pool for this player's options."""
    options = world.options
    counts = {up.item_name: len(up.location_names) for up in SHOP_UPGRADES}

    # New Game+ modifiers as items: Infinite Day = 9th Day Length, Infinite Hole Movement = 9th Range.
    if options.infinite_day_length == options.infinite_day_length.option_item:
        counts["Progressive Day Length"] += 1
    if options.infinite_hole_movement == options.infinite_hole_movement.option_item:
        counts["Progressive Hole Movement Range"] += 1
    # With an infinite day / infinite fuel from the start, the normal Day Length / Range items would do almost
    # nothing, so they are left out (their shop slots stay as checks and hold other items).
    if options.infinite_day_length == options.infinite_day_length.option_start_with:
        del counts["Progressive Day Length"]
    if options.infinite_hole_movement == options.infinite_hole_movement.option_start_with:
        del counts["Progressive Hole Movement Range"]
    if options.fast_ability_cooldowns == options.fast_ability_cooldowns.option_item:
        counts["Progressive Fast Ability Cooldowns"] = len(FAST_COOLDOWN_MULTIPLIERS)
    if options.no_walls:
        # No walls to break. The Sledgehammer shop slots stay as checks; they just hold other items.
        del counts["Progressive Sledgehammer"]
    if options.shop_style == options.shop_style.option_star_locked:
        # Buddy tiers come only from items, the 12th = Belladonna. There is nothing to use a Star Wand on.
        counts["Progressive Buddy Tier"] = BELLADONNA_TIER
        del counts["Star Wand"]
    elif options.buddy_tier_sanity:
        counts["Progressive Buddy Tier"] = BUDDY_TIER_UPGRADES
    if not options.rewind_growth_bonus and options.berry_growth_count.value:
        counts["Progressive Berry Growth"] = options.berry_growth_count.value
    if options.hole_growth != options.hole_growth.option_vanilla:
        counts["Progressive Hole Size"] = HOLE_LEVELS - 1
    return counts


def create_all_items(world: BerryBuryBerryWorld) -> None:
    counts = get_item_counts(world)
    set_aside = world.set_aside_items(counts)
    itempool: list[Item] = [world.create_item(name) for name, count in counts.items() for _ in range(count)]

    unfilled = len(world.multiworld.get_unfilled_locations(world.player)) - len(set_aside)
    if len(itempool) > unfilled:
        raise RuntimeError(
            f"Berry Bury Berry player {world.player_name}: {len(itempool)} items but only {unfilled} locations."
        )
    filler = [world.get_filler_item_name() for _ in range(unfilled - len(itempool))]
    # Your own Fuel Refill can't go in your own shop (rules.py). With many shop pages and no prop checks nearly every
    # location is a shop slot, so keep the Fuel Refills to a quarter of the other locations and reroll the rest.
    shop_slots = len(SHOP_LOCATION_NAMES) * world.shop_pages
    room = max(0, (len(world.multiworld.get_locations(world.player)) - shop_slots) // 4)
    for i, name in enumerate(filler):
        if name == "Fuel Refill":
            if room > 0:
                room -= 1
            else:
                while filler[i] == "Fuel Refill":
                    filler[i] = world.get_filler_item_name()
    itempool += [world.create_item(name) for name in filler]

    world.multiworld.itempool += itempool
