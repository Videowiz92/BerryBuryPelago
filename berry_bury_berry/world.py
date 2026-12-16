import logging
from collections.abc import Mapping
from typing import Any

from BaseClasses import CollectionState, Item, LocationProgressType
from worlds.AutoWorld import World

from . import economy, items, locations, regions, rules, web_world
from . import options as berryburyberry_options  # renamed: World already has an "options" attribute
from .data import (
    COIN_MILESTONES, FILLER_NAMES, GAME_NAME, MAX_MONEY, SHOP_LOCATION_NAMES, SHOP_PRICE_BY_LOCATION, SHOP_REGION, SMOOTHIE_SOLUTION,
    TRAP_NAMES, VANILLA_MAX_BUDDIES, coin_milestone_name, page_price, random_smoothie_recipe, rewind_price, shop_orb_cost,
)


class BerryBuryBerryWorld(World):
    """
    Berry Bury Berry is a cozy incremental game: grow berries, feed them to a hungry hole in your yard, and spend the
    coins on upgrades to grow even more berries, smash through walls, and uncover what lies beyond.
    """

    game = GAME_NAME
    web = web_world.BerryBuryBerryWebWorld()

    options_dataclass = berryburyberry_options.BerryBuryBerryOptions
    options: berryburyberry_options.BerryBuryBerryOptions  # must be a colon, not "="

    location_name_to_id = locations.LOCATION_NAME_TO_ID
    item_name_to_id = items.ITEM_NAME_TO_ID
    item_name_groups = items.item_name_groups
    location_name_groups = locations.location_name_groups

    origin_region_name = SHOP_REGION

    # Filled in generate_early when puzzles are randomized; sent to the mod in slot_data.
    radio_code: str = "42414"
    picture_memory_seed: int = 0
    red_string_seed: int = 0          # 0 = vanilla pin layout
    smoothie_recipe: tuple[int, ...] = SMOOTHIE_SOLUTION
    buddy_names: list[str] = []       # the Buddy Names option, shuffled when it has more than 7
    # Effective values (the options, lowered in generate_early if the logic can't afford them). Sent in slot_data.
    shop_pages: int = 1

    def rewind_cost(self, n: int) -> int:
        """Price of the n-th Rewind with this player's options."""
        return rewind_price(n, self.shop_pages)

    def generate_early(self) -> None:
        options = self.options
        # Props that aren't checks can't make up a goal.
        if (options.prop_star_orbs == options.prop_star_orbs.option_no_check
                and options.goal.value in (options.goal.option_consume_all_props,
                                           options.goal.option_all_endings_and_props)):
            logging.warning(f"Berry Bury Berry ({self.player_name}): Prop Star Orbs is No Check, so props are not "
                            f"checks; the goal is changed from {options.goal.current_option_name} to All Endings.")
            options.goal.value = options.goal.option_all_endings

        # Make sure the first days aren't a dead end.
        early = self.multiworld.early_items[self.player]
        # Star Locked + No Check: only ~4 checks are free at the start (Coin milestones up to $50, Shop Berry Buddy 1),
        # so only the 3 local early items below get them; the other early items fill normally.
        few_first_checks = len(locations.coin_milestones(self)) > len(COIN_MILESTONES)
        if not rules.star_locked(self):  # Star Locked: the Movable Hole sits on "10 Coins" (set_aside_items)
            early["Movable Hole"] = 1
        if not few_first_checks:
            early["Progressive Berry Buddy"] = 2
            if self.options.infinite_hole_movement != self.options.infinite_hole_movement.option_start_with:
                early["Progressive Hole Movement Range"] = 1
            early["Auto Pickup Coins"] = 1
        # The first Buddy and the Vacuum must be in this player's own world, on checks they can afford with the flower
        # alone. The Sledgehammer is NOT early: in the base game it comes around day 10.
        local = self.multiworld.local_early_items[self.player]
        local["Progressive Berry Buddy"] = 1
        local["Vacuum"] = 1
        if self.options.hole_growth != self.options.hole_growth.option_vanilla:
            local["Progressive Hole Size"] = 1

        self._fit_options_to_economy()

        if self.options.randomize_puzzles:
            # The radio puzzle starts at 0 and moves with Right = +2 / Left = -1 (an in-world legend shows this), so the
            # first digit can't be 0 and no digit may repeat the one before it (that step would need no presses).
            digits: list[int] = []
            while len(digits) < 5:
                d = self.random.randint(0, 9)
                if d != (digits[-1] if digits else 0):
                    digits.append(d)
            self.radio_code = "".join(map(str, digits))
            self.picture_memory_seed = self.random.randint(1, 2**31 - 1)
            self.red_string_seed = self.random.randint(1, 2**31 - 1)
            self.smoothie_recipe = random_smoothie_recipe(self.random)

        # Up to 7 names (the Buddies of a normal game) keep the player's order; a longer list is shuffled so any of
        # its names can come up. The mod hands them out in this order to new Buddies.
        self.buddy_names = list(self.options.buddy_names.value)
        if len(self.buddy_names) > VANILLA_MAX_BUDDIES:
            self.random.shuffle(self.buddy_names)

    def _fit_options_to_economy(self) -> None:
        """Lower the shop page count to what this player's items can pay for in logic."""
        counts = items.get_item_counts(self)
        setup = rules.economy_setup(self)
        have = tuple(counts.get(name, 0) for name in economy.ITEMS)
        budget = min(MAX_MONEY, int(economy.daily(have, setup)[0] * economy.LATER_DAYS))

        most_expensive = max(SHOP_PRICE_BY_LOCATION.values())
        self.shop_pages = self.options.shop_pages.value
        while self.shop_pages > 1 and (page_price(most_expensive, self.shop_pages, self.shop_pages) > budget
                                       or self.rewind_cost(self.shop_pages - 1) > budget):
            self.shop_pages -= 1
        if self.shop_pages < self.options.shop_pages.value:
            logging.warning(f"Berry Bury Berry ({self.player_name}): Shop Pages lowered from "
                            f"{self.options.shop_pages.value} to {self.shop_pages}: the items in this seed can't "
                            f"earn enough Money for more pages in logic.")

    def create_regions(self) -> None:
        regions.create_and_connect_regions(self)
        locations.create_all_locations(self)

    def set_rules(self) -> None:
        rules.set_all_rules(self)

    # Items placed in the first days' checks (after the early items, before anything above $250). Class switch so tests
    # can look at a pool without them set aside.
    place_first_days_items = True
    FIRST_DAYS_ITEMS = ("Progressive Sledgehammer", "Star Wand", "Star Orb Generator", "Progressive Buddy Tier")
    # What the player has by then; the checks below must be reachable with exactly this.
    FIRST_DAYS_KIT = ("Movable Hole", "Vacuum", "Progressive Berry Buddy", "Progressive Berry Buddy",
                      "Progressive Berry Buddy", "Progressive Hole Movement Range", "Progressive Hole Size")

    # Star Locked: every shop slot needs Star Orbs, and a new game has no orb source, so the Movable Hole goes on the
    # earliest check there is. The 3 rocks next to the hole are in logic right after it.
    STAR_LOCKED_MOVABLE_HOLE_CHECK = coin_milestone_name(10)

    def set_aside_items(self, counts: dict[str, int]) -> list[Item]:
        """Takes the first days' items out of the pool counts (create_items); pre_fill places them."""
        self.locked_items: list[Item] = []  # placed here, outside the pool: item_totals counts them too
        if (rules.star_locked(self) and counts.get("Movable Hole", 0) > 0
                and "Movable Hole" not in self.options.non_local_items.value):
            counts["Movable Hole"] -= 1
            hole = self.create_item("Movable Hole")
            self.get_location(self.STAR_LOCKED_MOVABLE_HOLE_CHECK).place_locked_item(hole)
            self.locked_items.append(hole)
        self.first_days_items: list[Item] = []
        if self.place_first_days_items:
            for name in self.FIRST_DAYS_ITEMS:
                if counts.get(name, 0) > 0 and name not in self.options.non_local_items.value:
                    counts[name] -= 1
                    self.first_days_items.append(self.create_item(name))
        return self.first_days_items

    def get_pre_fill_items(self) -> list[Item]:
        return list(self.first_days_items)

    def pre_fill(self) -> None:
        if not self.first_days_items:
            return
        start = CollectionState(self.multiworld)
        later = CollectionState(self.multiworld)
        for name in self.FIRST_DAYS_KIT:
            later.collect(self.create_item(name), prevent_sweep=True)
        unfilled = [loc for loc in self.multiworld.get_unfilled_locations(self.player)
                    if loc.address is not None and loc.progress_type != LocationProgressType.EXCLUDED
                    and loc.can_reach(later)]
        spots = [loc for loc in unfilled if not loc.can_reach(start)]
        if len(spots) < len(self.first_days_items):  # very restrictive options: use the cheapest checks too
            spots = unfilled
        self.random.shuffle(spots)
        for item, loc in zip(self.first_days_items, spots, strict=False):
            loc.place_locked_item(item)
        if len(spots) < len(self.first_days_items):
            raise RuntimeError(f"Berry Bury Berry player {self.player_name}: no room for the first days' items.")

    def create_items(self) -> None:
        items.create_all_items(self)

    def create_item(self, name: str) -> items.BerryBuryBerryItem:
        return items.create_item_with_correct_classification(self, name)

    def get_filler_item_name(self) -> str:
        return items.get_random_filler_item_name(self)

    def fill_slot_data(self) -> Mapping[str, Any]:
        # Everything the mod needs to know about this player's game. Sent on every connect.
        data: dict[str, Any] = dict(self.options.as_dict(
            "goal",
            "rewind_goal_count",
            "hole_growth",
            "rewind_checks",
            "rewind_check_count",
            "shop_style",
            "rewind_growth_bonus",
            "berry_growth_count",
            "buddy_tier_sanity",
            "prop_star_orbs",
            "cassette_sanity",
            "golden_pedestal_sanity",
            "randomize_puzzles",
            "infinite_day_length",
            "infinite_hole_movement",
            "fast_ability_cooldowns",
            "no_walls",
            "death_link",
        ))
        data["shop_pages"] = self.shop_pages            # effective value (may be lower than the option)
        data["radio_code"] = self.radio_code
        data["picture_memory_seed"] = self.picture_memory_seed
        data["red_string_seed"] = self.red_string_seed
        data["smoothie_recipe"] = list(self.smoothie_recipe)  # count per berry tier, Blueberry .. Pumpkin
        data["buddy_names"] = self.buddy_names                # names for new Buddies, in order
        data["item_totals"] = self.item_totals()              # for the mod's Tab screen ("2 / 4")
        if rules.star_locked(self):
            # Star Orbs to unlock each slot: one list per page, in location order (Shop 1 IDs 1-87).
            data["shop_orb_costs"] = [
                [shop_orb_cost(SHOP_PRICE_BY_LOCATION[loc], page, self.shop_pages) for loc in SHOP_LOCATION_NAMES]
                for page in range(1, self.shop_pages + 1)
            ]
        return data

    def item_totals(self) -> dict[str, int]:
        """How many of each upgrade this player has in the multiworld (item pool + starting items), no filler/traps."""
        skip = set(FILLER_NAMES) | set(TRAP_NAMES)
        totals: dict[str, int] = {}
        pool = (item for item in self.multiworld.itempool if item.player == self.player)
        for item in [*pool, *self.locked_items, *self.first_days_items, *self.multiworld.precollected_items[self.player]]:
            if item.name not in skip:
                totals[item.name] = totals.get(item.name, 0) + 1
        return dict(sorted(totals.items()))
