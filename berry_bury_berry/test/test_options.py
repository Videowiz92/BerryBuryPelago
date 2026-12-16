"""
Each class below generates a world with the given options. WorldTestBase then automatically checks that the seed fills,
that every location is reachable with all items, and that the goal is beatable.
Run: python -m pytest worlds/berry_bury_berry/test
"""

import random
import unittest

from BaseClasses import CollectionState, ItemClassification

from ..data import BUDDY_TIER_UPGRADES, FILLER_NAMES, HOLE_LEVELS, VANILLA_MAX_BUDDIES
from ..locations import PROP_LOCATION_NAMES
from ..prop_data import PROPS
from ..options import RewindCheckCount
from ..rules import economy_setup
from . import BerryBuryBerryTestBase as FullTestBase


class BerryBuryBerryTestBase(FullTestBase):
    place_first_days_items = False


class TestDefault(BerryBuryBerryTestBase):
    def test_buddy_tier_checks_exist(self) -> None:
        tiers = [loc for loc in self.multiworld.get_locations(self.player) if loc.name.startswith("Berry Buddy ")]
        self.assertEqual(len(tiers), VANILLA_MAX_BUDDIES * BUDDY_TIER_UPGRADES)  # 7 Buddies x 11 = 77

    def test_item_totals_in_slot_data(self) -> None:
        totals = self.world.fill_slot_data()["item_totals"]
        self.assertEqual(totals["Progressive Berry Buddy"], 7)    # vanilla's 7, no extras
        self.assertEqual(totals["Progressive Sledgehammer"], 4)
        self.assertNotIn("Coin Bundle", totals)                   # filler is left out
        self.assertNotIn("Heavy Feet Trap", totals)

    def test_growth_items_follow_their_option(self) -> None:
        growth = [i for i in self.multiworld.itempool if i.name == "Progressive Berry Growth"]
        self.assertEqual(len(growth), 8)  # berry_growth_count default

    def test_popgun_is_useful_and_its_bubble_no_check(self) -> None:
        self.assertEqual(self.world.create_item("PopGun").classification, ItemClassification.useful)
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertNotIn("Speech Bubble - Popgun Tutorial", names)
        self.assertIn("Speech Bubble - Star Wand", names)

    def test_no_own_fuel_refill_in_own_shop(self) -> None:
        fuel = self.world.create_item("Fuel Refill")
        self.assertFalse(self.world.get_location("Shop 1 Vacuum").item_rule(fuel))
        self.assertFalse(self.world.get_location("Shop 3 Vacuum").item_rule(fuel))
        self.assertTrue(self.world.get_location("Shop 1 Vacuum").item_rule(self.world.create_item("Daylight Bonus")))
        self.assertTrue(self.world.get_location(PROP_LOCATION_NAMES["Rock 6 (1)"]).item_rule(fuel))

    def test_area_3_needs_both_abilities(self) -> None:
        self.collect(self.get_items_by_name("Progressive Sledgehammer")[:2])
        self.assertFalse(self.multiworld.get_region("Zone 3", self.player).can_reach(self.multiworld.state))
        self.collect_by_name(["Berry Blitz"])
        self.assertFalse(self.multiworld.get_region("Zone 3", self.player).can_reach(self.multiworld.state))
        self.collect_by_name(["Berry Fountain"])
        self.assertTrue(self.multiworld.get_region("Zone 3", self.player).can_reach(self.multiworld.state))

    def test_no_extra_coin_milestones(self) -> None:
        self.assertNotIn("15 Coins", {loc.name for loc in self.multiworld.get_locations(self.player)})

    def test_goal_ending_is_not_a_check(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        # Default goal is Consume All Props, so all 4 endings are checks.
        for ending in ("Happiness", "Chainsaw", "Gnome", "Belladonna Buddy"):
            self.assertIn(f"{ending} Ending", names)

    def test_every_prop_is_a_check(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertEqual(len(PROPS), 1152)
        missing = [p.name for p in PROPS if PROP_LOCATION_NAMES[p.name] not in names]
        self.assertEqual(missing, ["Speech Bubble - Popgun Tutorial"])  # never a check
        self.assertIn("Taxi (Area 5)", names)

    def test_hole_items_in_pool(self) -> None:
        holes = [i for i in self.multiworld.itempool if i.name == "Progressive Hole Size"]
        self.assertEqual(len(holes), HOLE_LEVELS - 1)

    def test_house_needs_hole_items(self) -> None:
        # House (1): Zone 4, hole level 14 (9 with the Fountain). Give zone access (both abilities for Area 3), lots of
        # income and enough juice to feed the hole (Buddy tiers via the Star Wand, Berry Blitz) first.
        self.collect_by_name(["Progressive Sledgehammer", "Movable Hole", "Progressive Hole Movement Speed",
                              "Progressive Hole Movement Range", "Progressive Day Length", "Star Wand",
                              "Star Orb Generator", "Berry Blitz", "Berry Fountain"])
        self.collect(self.get_items_by_name(["Progressive Berry Buddy", "Progressive Day Length",
                                             "Progressive Golden Berry Chance", "Progressive Golden Berry Multiplier",
                                             "Progressive JUICED Multiplier", "Progressive Plant Upgrade", "Chainsaw", "Vacuum",
                                             "Progressive Buddy Tier", "Progressive Berry Growth"]))
        self.assertFalse(self.can_reach_location(PROP_LOCATION_NAMES["House (1)"]))
        self.collect(self.get_items_by_name("Progressive Hole Size")[:7])  # level 8
        self.assertFalse(self.can_reach_location(PROP_LOCATION_NAMES["House (1)"]))
        self.collect(self.get_items_by_name("Progressive Hole Size")[7:8])  # level 9 + the Fountain
        self.assertTrue(self.can_reach_location(PROP_LOCATION_NAMES["House (1)"]))

    def test_price_gates(self) -> None:
        gated = {"Progressive Sledgehammer", "Berry Blitz", "Berry Fountain"}
        self.collect([item for item in self.multiworld.itempool
                      if item.player == self.player and item.advancement and item.name not in gated])
        hammers = self.get_items_by_name("Progressive Sledgehammer")
        self.collect(hammers[:1])
        self.assertTrue(self.can_reach_location("10,000 Coins"))
        self.assertFalse(self.can_reach_location("25,000 Coins"))  # needs both abilities and Sledgehammer 2
        self.collect_by_name(["Berry Blitz", "Berry Fountain"])
        self.assertFalse(self.can_reach_location("25,000 Coins"))
        self.collect(hammers[1:3])
        self.assertTrue(self.can_reach_location("250,000 Coins"))
        self.assertFalse(self.can_reach_location("2,000,000 Coins"))  # needs Sledgehammer 4
        self.collect(hammers[3:])
        self.assertTrue(self.can_reach_location("2,000,000 Coins"))

    def test_tier_needs_tier_item(self) -> None:
        self.collect_by_name(["Vacuum", "Progressive Berry Buddy", "Star Wand", "Star Orb Generator"])
        self.assertFalse(self.can_reach_location("Berry Buddy 1 - Raspberry"))
        self.collect_by_name(["Progressive Buddy Tier"])
        self.assertTrue(self.can_reach_location("Berry Buddy 1 - Raspberry"))


class TestEverythingOn(BerryBuryBerryTestBase):
    options = {
        "goal": "all_endings_and_props",
        "rewind_goal_count": 25,
        "rewind_check_count": 25,
        "berry_growth_count": 16,
        "cassette_sanity": True,
        "golden_pedestal_sanity": True,
        "infinite_day_length": True,
        "trap_chance": 100,
    }


class TestEverythingOff(BerryBuryBerryTestBase):
    options = {
        "rewind_checks": False,
        "hole_growth": "vanilla",
        "rewind_check_count": 5,
        "rewind_growth_bonus": True,
        "buddy_tier_sanity": False,
        "randomize_puzzles": False,
        "trap_chance": 0,
    }

    def test_no_tier_or_growth_items(self) -> None:
        names = {i.name for i in self.multiworld.itempool}
        self.assertNotIn("Progressive Buddy Tier", names)
        self.assertNotIn("Progressive Berry Growth", names)
        self.assertNotIn("Progressive Hole Size", names)

    def test_vanilla_radio_code(self) -> None:
        self.assertEqual(self.world.fill_slot_data()["radio_code"], "42414")


class TestGoalChainsaw(BerryBuryBerryTestBase):
    options = {"goal": "chainsaw", "cassette_sanity": True}


class TestGoalGnome(BerryBuryBerryTestBase):
    options = {"goal": "gnome"}


class TestGoalBelladonna(BerryBuryBerryTestBase):
    options = {"goal": "belladonna", "golden_pedestal_sanity": True}


class TestGoalHappinessPlusRewind(BerryBuryBerryTestBase):
    options = {"goal": "happiness", "rewind_goal_count": 25}

    def test_goal_ending_is_not_a_check(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertNotIn("Happiness Ending", names)


class TestGoalAllEndings(BerryBuryBerryTestBase):
    options = {"goal": "all_endings"}


class TestHoleDirect(BerryBuryBerryTestBase):
    options = {"hole_growth": "progressive_direct"}

    def test_hole_items_alone_are_enough(self) -> None:
        self.collect_by_name(["Progressive Sledgehammer", "Movable Hole", "Progressive Hole Movement Speed",
                              "Progressive Hole Movement Range", "Progressive Day Length"])
        self.collect_by_name(["Berry Blitz"])  # Area 3 needs both abilities; the Fountain is left out on purpose
        self.collect(self.get_items_by_name("Progressive Hole Size")[:13])  # level 14
        self.assertFalse(self.can_reach_location(PROP_LOCATION_NAMES["House (1)"]))
        self.collect_by_name(["Berry Fountain"])
        self.assertTrue(self.can_reach_location(PROP_LOCATION_NAMES["House (1)"]))


class TestPropAccess(BerryBuryBerryTestBase):
    options = {"hole_growth": "progressive_direct"}

    def test_props_need_movable_hole(self) -> None:
        # Wheel Barrow / Rock etc. in Zone 1 fit a level-1 hole, but the hole still has to travel to them.
        small = next(p for p in PROPS if p.zone == 1 and p.hole == 1 and not p.name.startswith("Speech"))
        self.assertFalse(self.can_reach_location(PROP_LOCATION_NAMES[small.name]))
        self.collect_by_name(["Movable Hole", "Progressive Hole Movement Range"])
        self.assertTrue(self.can_reach_location(PROP_LOCATION_NAMES[small.name]))

    def test_speech_bubbles_are_carried(self) -> None:
        # No Movable Hole needed, but the starting hole is too small (level 3 needed).
        self.assertFalse(self.can_reach_location("Speech Bubble - Basic Controls and throwing"))
        self.collect(self.get_items_by_name("Progressive Hole Size")[:2])  # level 3
        self.assertTrue(self.can_reach_location("Speech Bubble - Basic Controls and throwing"))
        self.assertFalse(self.can_reach_location("Speech Bubble - Chainsaw"))
        self.collect_by_name(["Chainsaw"])
        self.assertTrue(self.can_reach_location("Speech Bubble - Chainsaw"))


class TestFarPropsNeedMovement(BerryBuryBerryTestBase):
    options = {"hole_growth": "progressive_direct"}

    def test_zone_5_prop_needs_speed_day_or_range(self) -> None:
        far = max((p for p in PROPS if p.zone == 5 and p.hole == 1 and p.name != "Taxi"), key=lambda p: p.distance)
        self.collect_by_name(["Progressive Sledgehammer", "Movable Hole", "Berry Blitz", "Berry Fountain"])
        self.assertFalse(self.can_reach_location(PROP_LOCATION_NAMES[far.name]))
        self.collect_by_name(["Progressive Hole Movement Speed", "Progressive Day Length",
                              "Progressive Hole Movement Range"])
        self.assertTrue(self.can_reach_location(PROP_LOCATION_NAMES[far.name]))


class TestHammerGatesZones(BerryBuryBerryTestBase):
    def test_zone_2_needs_hammer(self) -> None:
        self.assertFalse(self.can_reach_region("Zone 2"))
        self.collect_by_name(["Progressive Sledgehammer", "Movable Hole"])
        self.assertTrue(self.can_reach_region("Zone 2"))


class TestRewindCountBands(BerryBuryBerryTestBase):
    def test_bands(self) -> None:
        random.seed(0)
        for text, (low, high) in RewindCheckCount.BANDS.items():
            for _ in range(50):
                value = RewindCheckCount.from_text(text).value
                self.assertTrue(low <= value <= high, f"{text} gave {value}")
        self.assertEqual(RewindCheckCount.from_text("20").value, 20)


class TestPagePrices(BerryBuryBerryTestBase):
    def test_formula(self) -> None:
        from ..data import MAX_MONEY, MAX_SHOP_PAGES, page_price, rewind_price
        self.assertEqual([page_price(1_000, p, 5) for p in range(1, 6)], [250, 500, 750, 1_000, 1_250])
        self.assertEqual([page_price(100, p, 2) for p in (1, 2)], [52, 104])
        self.assertEqual(page_price(15, 1, 5), 4)  # 3.75 rounded up
        self.assertEqual(page_price(125, 1, 1), 125)
        self.assertEqual([rewind_price(n, 5) for n in (1, 5, 6, 25)], [2_500, 1_250_000, 2_500_000, 2_500_000])
        self.assertEqual([rewind_price(n) for n in (1, 6, 25)], [10_000, 2_000_000, 2_000_000])
        # The priciest slot fits in the game's Money with one page to spare.
        self.assertLessEqual(page_price(150_000_000, MAX_SHOP_PAGES + 1, MAX_SHOP_PAGES + 1), MAX_MONEY)
        self.assertGreater(page_price(150_000_000, MAX_SHOP_PAGES + 2, MAX_SHOP_PAGES + 2), MAX_MONEY)

    def test_no_duplicate_ids(self) -> None:
        from ..locations import LOCATION_NAME_TO_ID
        self.assertEqual(len(set(LOCATION_NAME_TO_ID.values())), len(LOCATION_NAME_TO_ID))


class TestPuzzleRules(BerryBuryBerryTestBase):
    options = {"cassette_sanity": True}

    def test_smoothie_needs_chainsaw(self) -> None:
        self.collect_all_but(["Chainsaw"])
        self.assertFalse(self.can_reach_location("Black Star - Smoothie Puzzle"))
        self.collect_by_name(["Chainsaw"])
        self.assertTrue(self.can_reach_location("Black Star - Smoothie Puzzle"))

    def test_cassette_7_needs_radio_black_star(self) -> None:
        self.collect_by_name(["Progressive Sledgehammer", "Berry Blitz", "Berry Fountain"])
        self.assertTrue(self.can_reach_location("Black Star - Radio Puzzle"))
        self.assertTrue(self.can_reach_location("Cassette 7"))
        self.assertTrue(self.can_reach_location("Cassette 1"))  # lies in Zone 2
        self.assertFalse(self.can_reach_location("Cassette 13"))  # needs all 7 black stars


class TestNewLocationRules(BerryBuryBerryTestBase):
    options = {"cassette_sanity": True, "golden_pedestal_sanity": True}

    def test_star_door_cassette_needs_star_key(self) -> None:
        self.collect_all_but(["Star Key"])
        self.assertFalse(self.can_reach_location("Cassette 12"))
        self.collect_by_name(["Star Key"])
        self.assertTrue(self.can_reach_location("Cassette 12"))

    def test_pedestals_need_bibble(self) -> None:
        self.collect_all_but(["Bibble"])
        self.assertFalse(self.can_reach_location("Golden Pedestal - Blueberry"))
        self.assertFalse(self.can_reach_location("Black Star - Golden Idols"))
        self.collect_by_name(["Bibble"])
        self.assertTrue(self.can_reach_location("Golden Pedestal - Blueberry"))


class TestShopPagesDefault(BerryBuryBerryTestBase):
    def test_pages_2_to_5_exist(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertIn("Shop 5 Star Key", names)
        self.assertNotIn("Shop 6 Star Key", names)
        self.assertEqual(sum(1 for n in names if n.startswith(("Shop 2 ", "Shop 3 ", "Shop 4 ", "Shop 5 "))), 4 * 87)

    def test_vanilla_golden_items(self) -> None:
        pool = [i.name for i in self.multiworld.itempool]
        self.assertEqual(pool.count("Progressive Golden Berry Chance"), 4)      # no extras
        self.assertEqual(pool.count("Progressive Golden Berry Multiplier"), 5)

    def test_page_2_needs_rewind(self) -> None:
        # Cheap on page 1; page 2 needs the 1st Rewind ($2,500 with 5 pages).
        self.assertTrue(self.can_reach_location("Shop 1 Vacuum"))
        self.assertFalse(self.can_reach_location("Shop 2 Vacuum"))
        self.collect_by_name(["Vacuum", "Progressive Berry Buddy", "Progressive Berry Growth", "Star Wand",
                              "Star Orb Generator", "Progressive Buddy Tier"])
        self.assertTrue(self.can_reach_location("Shop 2 Vacuum"))


class TestRewindsPastLastPage(BerryBuryBerryTestBase):
    options = {"shop_pages": 2, "rewind_check_count": 10}

    def test_only_the_chosen_pages_exist(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertIn("Shop 2 Star Key", names)
        for page in range(3, 36):
            self.assertFalse([n for n in names if n.startswith(f"Shop {page} ")])
        self.assertIn("Rewind 10", names)  # Rewind checks have their own count

    def test_rewind_prices_keep_the_last_percentage(self) -> None:
        self.assertEqual([self.world.rewind_cost(n) for n in (1, 2, 3, 6, 10)],
                         [5_200, 52_000, 208_000, 2_080_000, 2_080_000])


class TestEconomyClamp(BerryBuryBerryTestBase):
    """More pages than the pool can pay for: the count gets lowered, and prices use the lowered count."""
    # Fewest growth sources: Rewind Growth Bonus with only 5 Rewinds counted (the estimate counts each affordable one).
    options = {"shop_pages": 35, "rewind_growth_bonus": True, "rewind_check_count": 5}

    def test_clamped(self) -> None:
        self.assertLess(self.world.shop_pages, 35)
        self.assertEqual(self.world.fill_slot_data()["shop_pages"], self.world.shop_pages)


class TestEconomyFull(BerryBuryBerryTestBase):
    options = {"shop_pages": 35}

    def test_kept(self) -> None:
        self.assertEqual(self.world.shop_pages, 35)


class TestNoWalls(BerryBuryBerryTestBase):
    options = {"no_walls": True, "goal": "all_endings_and_props"}

    def test_no_hammer_items(self) -> None:
        self.assertNotIn("Progressive Sledgehammer", {i.name for i in self.multiworld.itempool})

    def test_hammer_shop_slots_stay(self) -> None:
        self.assertIn("Shop 1 Sledgehammer 4", {loc.name for loc in self.multiworld.get_locations(self.player)})

    def test_no_wall_checks(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertNotIn("Break 1 Wall", names)
        self.assertNotIn("Speech Bubble - Hammer", names)

    def test_zone_5_open(self) -> None:
        self.assertTrue(self.can_reach_region("Zone 2"))
        self.assertFalse(self.can_reach_region("Zone 3"))  # both abilities, also without walls
        self.collect_by_name(["Berry Blitz", "Berry Fountain"])
        self.assertTrue(self.can_reach_region("Zone 5"))


class TestNGPlusModifiersAsItems(BerryBuryBerryTestBase):
    # Defaults: infinite day / infinite hole movement / fast cooldowns are all items.
    def test_item_counts(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertEqual(names.count("Progressive Day Length"), 9)
        self.assertEqual(names.count("Progressive Hole Movement Range"), 9)
        self.assertEqual(names.count("Progressive Fast Ability Cooldowns"), 4)

    def test_slot_data(self) -> None:
        data = self.world.fill_slot_data()
        for key in ("infinite_day_length", "infinite_hole_movement", "fast_ability_cooldowns", "no_walls"):
            self.assertIn(key, data)
        self.assertNotIn("skip_ending_cutscenes", data)  # a mod config setting


class TestNGPlusModifiersStartWith(BerryBuryBerryTestBase):
    options = {"infinite_day_length": "start_with", "infinite_hole_movement": "start_with",
               "fast_ability_cooldowns": "start_with"}

    def test_item_counts(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertNotIn("Progressive Day Length", names)
        self.assertNotIn("Progressive Hole Movement Range", names)
        self.assertNotIn("Progressive Fast Ability Cooldowns", names)
        self.assertIn("Shop 1 Day Length 8", {loc.name for loc in self.multiworld.get_locations(self.player)})

    def test_any_distance_at_base_speed(self) -> None:
        # Infinite day + infinite fuel: the farthest prop needs no Speed, Day Length or Range items.
        from ..rules import DAY_LENGTHS, FUEL_TANKS, _movement_options, _ng_plus_table
        farthest = max(p.distance for p in PROPS)
        self.assertEqual(_movement_options(farthest, _ng_plus_table(DAY_LENGTHS, 2), _ng_plus_table(FUEL_TANKS, 2),
                                           True), [(0, 0, 0, 0)])

    def test_ninth_range_item_is_infinite(self) -> None:
        from ..rules import DAY_LENGTHS, FUEL_TANKS, _movement_options, _ng_plus_table
        # Base speed, infinite day: only fuel limits; with the item mode the 9th Range item is the infinite tank.
        options = _movement_options(500, _ng_plus_table(DAY_LENGTHS, 2), _ng_plus_table(FUEL_TANKS, 1), True)
        self.assertIn((0, 0, 9, 0), options)


class TestNGPlusModifiersOff(BerryBuryBerryTestBase):
    options = {"infinite_day_length": "off", "infinite_hole_movement": "off", "fast_ability_cooldowns": "off"}

    def test_item_counts(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertEqual(names.count("Progressive Day Length"), 8)
        self.assertEqual(names.count("Progressive Hole Movement Range"), 8)
        self.assertNotIn("Progressive Fast Ability Cooldowns", names)

    def test_old_yaml_bool(self) -> None:
        from ..options import InfiniteDayLength
        self.assertEqual(InfiniteDayLength.from_any(True).value, InfiniteDayLength.option_item)
        self.assertEqual(InfiniteDayLength.from_any(False).value, InfiniteDayLength.option_off)


class TestStarOrbSources(BerryBuryBerryTestBase):
    # Default Prop Star Orbs = First Eat Check Only.
    def test_small_orbs_from_generator(self) -> None:
        self.collect_by_name(["Progressive Berry Buddy", "Star Wand", "Progressive Buddy Tier", "Vacuum"])
        self.assertFalse(self.can_reach_location("Berry Buddy 1 - Raspberry"))
        self.collect_by_name(["Star Orb Generator"])
        self.assertTrue(self.can_reach_location("Berry Buddy 1 - Raspberry"))

    def test_popgun_and_popper_give_no_orbs(self) -> None:
        self.collect_by_name(["PopGun", "Auto Star Orb Popper"])
        self.assertFalse(self.can_reach_location("10 Stars"))

    def test_props_need_a_rewind_first(self) -> None:
        # 10 orbs from Zone 1 props: Movable Hole, fuel, plus the first Rewind ($2,500 at 5 shop pages).
        self.collect_by_name(["Movable Hole", "Progressive Hole Movement Range", "Vacuum"])
        self.assertFalse(self.can_reach_location("10 Stars"))
        self.collect_by_name(["Progressive Berry Buddy", "Progressive Berry Growth", "Progressive Day Length",
                              "Star Wand", "Progressive Buddy Tier", "Star Orb Generator"])
        self.assertTrue(self.can_reach_location("10 Stars"))


class TestPropStarOrbsAlways(BerryBuryBerryTestBase):
    options = {"prop_star_orbs": "always"}

    def test_no_rewind_needed(self) -> None:
        self.collect_by_name(["Movable Hole", "Progressive Hole Movement Range"])
        self.assertTrue(self.can_reach_location("10 Stars"))


class TestFiller(BerryBuryBerryTestBase):
    options = {"trap_chance": 100, "trap_weights": {"Heavy Feet Trap": 1}}

    def test_only_heavy_feet(self) -> None:
        traps = {i.name for i in self.multiworld.itempool if i.classification & ItemClassification.trap}
        self.assertEqual(traps, {"Heavy Feet Trap"})


class TestFillerNoUselessItems(BerryBuryBerryTestBase):
    options = {"infinite_day_length": "start_with", "infinite_hole_movement": "start_with", "trap_chance": 50}

    def test_no_daylight_or_fuel_filler(self) -> None:
        names = {i.name for i in self.multiworld.itempool}
        for useless in ("Daylight Bonus", "Sundown Trap", "Fuel Refill", "Fuel Leak Trap"):
            self.assertNotIn(useless, names)
        self.assertIn("Coin Bundle", names)


def _filler_names(test: FullTestBase) -> set[str]:
    return {i.name for i in test.multiworld.itempool if i.name in FILLER_NAMES}


class TestFillerWeightsOne(BerryBuryBerryTestBase):
    options = {"trap_chance": 0, "filler_weights": {"Star Orb (100)": 5}}

    def test_only_that_filler(self) -> None:
        self.assertEqual(_filler_names(self), {"Star Orb (100)"})


class TestFillerWeightsAllZero(BerryBuryBerryTestBase):
    options = {"trap_chance": 0, "filler_weights": {name: 0 for name in FILLER_NAMES}}

    def test_falls_back_to_coin_bundle(self) -> None:
        self.assertEqual(_filler_names(self), {"Coin Bundle"})


class TestFillerWeightsOnlyFuelRefill(BerryBuryBerryTestBase):
    # Nearly every location is a shop slot, where your own Fuel Refill may not go: the rest must become other filler.
    options = {"trap_chance": 0, "filler_weights": {"Fuel Refill": 1}, "shop_pages": 35, "prop_star_orbs": "no_check"}

    def test_fuel_refills_capped(self) -> None:
        self.assertEqual(_filler_names(self), {"Fuel Refill", "Coin Bundle"})


class TestRadioCode(BerryBuryBerryTestBase):
    def test_code_always_needs_presses(self) -> None:
        # Right = +2 / Left = -1 from 0: the first digit isn't 0 and no digit repeats the previous one.
        code = self.world.fill_slot_data()["radio_code"]
        self.assertEqual(len(code), 5)
        self.assertNotEqual(code[0], "0")
        for a, b in zip(code, code[1:]):
            self.assertNotEqual(a, b)


class TestRandomPuzzles(BerryBuryBerryTestBase):
    def test_smoothie_recipe_shape(self) -> None:
        recipe = self.world.fill_slot_data()["smoothie_recipe"]
        self.assertEqual(sum(recipe), 10)                       # a smoothie is always 10 berries
        self.assertEqual(sorted(n for n in recipe if n)[-1], 5)  # "half" of one berry
        self.assertEqual(len([n for n in recipe if n]), 4)
        self.assertTrue(all(n == 0 for n in recipe[8:]))         # nothing above Peach

    def test_red_string_seed(self) -> None:
        self.assertNotEqual(self.world.fill_slot_data()["red_string_seed"], 0)


class TestVanillaPuzzles(BerryBuryBerryTestBase):
    options = {"randomize_puzzles": False}

    def test_vanilla(self) -> None:
        data = self.world.fill_slot_data()
        self.assertEqual(data["smoothie_recipe"], [5, 0, 3, 1, 0, 0, 0, 1, 0, 0, 0, 0])
        self.assertEqual(data["red_string_seed"], 0)
        self.assertEqual(data["radio_code"], "42414")


class TestEarlyGame(BerryBuryBerryTestBase):
    """The stuck start from an early playtest: Movable Hole, no Buddies, no Range = 9 berries a day."""

    NEAREST = ("Rock 6 (1)", "Rock 2 With Hole Move Tut X", "Rock 7 (1)")

    def test_only_the_nearest_rocks_without_buddies(self) -> None:
        self.collect_by_name(["Movable Hole"])
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        reachable = {p.name for p in PROPS
                     if PROP_LOCATION_NAMES[p.name] in names and self.can_reach_location(PROP_LOCATION_NAMES[p.name])}
        self.assertEqual(reachable, set(self.NEAREST))

    def test_level_2_needs_a_buddy(self) -> None:
        # 10 berries in one day; the flower grows 9. Flamingo (56) needs level 2.
        self.collect_by_name(["Movable Hole", "Progressive Hole Movement Range", "Progressive Hole Size",
                              "Vacuum"])
        self.assertFalse(self.can_reach_location(PROP_LOCATION_NAMES["Flamingo (56)"]))
        self.collect(self.get_items_by_name("Progressive Berry Buddy")[:1])
        self.assertTrue(self.can_reach_location(PROP_LOCATION_NAMES["Flamingo (56)"]))

    def test_money_without_buddies(self) -> None:
        self.assertTrue(self.can_reach_location("Shop 1 Movable Hole"))  # $50
        for name in ("100 Coins", "500 Coins", "Shop 1 Berry Buddy 4", "Shop 1 Hole Movement Range 2"):
            self.assertFalse(self.can_reach_location(name), name)
        self.collect(self.get_items_by_name("Progressive Berry Buddy")[:1])
        self.assertFalse(self.can_reach_location("100 Coins"))  # Buddies barely help without the Vacuum
        self.collect_by_name(["Vacuum"])
        self.collect(self.get_items_by_name("Progressive Berry Buddy")[1:2])
        self.assertTrue(self.can_reach_location("100 Coins"))
        self.assertFalse(self.can_reach_location("500 Coins"))

    def test_reach_without_vacuum(self) -> None:
        # Second playtest: Range 1 and several Buddies still only barely reached a gnome 3.6 away.
        self.collect_by_name(["Movable Hole"])
        self.collect(self.get_items_by_name("Progressive Hole Movement Range")[:1])
        self.collect(self.get_items_by_name("Progressive Berry Buddy")[:3])
        self.assertTrue(self.can_reach_location(PROP_LOCATION_NAMES["Gnome 1 (1)"]))
        self.assertFalse(self.can_reach_location(PROP_LOCATION_NAMES["Watering Can (1)"]))  # 4.8 away
        self.collect_by_name(["Vacuum"])
        self.assertTrue(self.can_reach_location(PROP_LOCATION_NAMES["Watering Can (1)"]))

    def test_first_buddy_is_local_and_early(self) -> None:
        self.assertEqual(self.multiworld.local_early_items[self.player]["Progressive Berry Buddy"], 1)
        self.assertEqual(self.multiworld.local_early_items[self.player]["Vacuum"], 1)
        self.assertNotIn("Progressive Sledgehammer", self.multiworld.early_items[self.player])


class TestFirstDays(FullTestBase):
    def test_items_are_in_the_first_days_checks(self) -> None:
        placed = {loc.item.name: loc for loc in self.multiworld.get_filled_locations(self.player) if loc.address}
        self.assertEqual(set(placed), set(self.world.FIRST_DAYS_ITEMS))
        for loc in placed.values():
            self.assertFalse(loc.can_reach(CollectionState(self.multiworld)), loc.name)

    def test_item_totals_still_complete(self) -> None:
        totals = self.world.fill_slot_data()["item_totals"]
        self.assertEqual(totals["Progressive Sledgehammer"], 4)
        self.assertEqual(totals["Star Wand"], 1)


class TestEconomy(BerryBuryBerryTestBase):
    def test_estimates_match_play(self) -> None:
        from .. import economy
        setup = economy_setup(self.world)

        def daily(**have: int) -> float:
            return economy.daily(tuple(have.get(n.replace(" ", "_"), 0) for n in economy.ITEMS), setup)[0]
        self.assertEqual(daily(), 10)
        # Playtest: 4 Buddies + Vacuum made $35-58 a day.
        self.assertTrue(35 <= daily(Vacuum=1, Progressive_Berry_Buddy=4) <= 60)

    def test_more_items_never_lower_the_estimate(self) -> None:
        from .. import economy
        setup, rng = economy_setup(self.world), random.Random(1)
        for _ in range(3000):
            have = [rng.randint(0, 4) for _ in economy.ITEMS]
            before = economy.daily(tuple(have), setup)
            have[rng.randrange(len(have))] += 1
            after = economy.daily(tuple(have), setup)
            self.assertGreaterEqual(after[0], before[0] - 1e-6)
            self.assertGreaterEqual(after[1], before[1])

    def test_more_items_never_lower_the_hole_level(self) -> None:
        from .. import economy
        setup, rng = economy_setup(self.world), random.Random(2)
        for _ in range(3000):
            have = [rng.randint(0, 4) for _ in economy.ITEMS]
            before = economy.feed_level(tuple(have), setup)
            have[rng.randrange(len(have))] += 1
            self.assertGreaterEqual(economy.feed_level(tuple(have), setup), before)

    def test_berry_blitz_feeds_the_hole(self) -> None:
        # Both vanilla runs: levels 4 to about 9 came on Berry Blitz days (about 3x a normal day's juice).
        from .. import economy
        setup = economy_setup(self.world)

        def level(**have: int) -> int:
            return economy.feed_level(tuple(have.get(n.replace(" ", "_"), 0) for n in economy.ITEMS), setup)
        mid = dict(Vacuum=1, Progressive_Berry_Buddy=5, Star_Wand=1, Star_Orb_Generator=1, Progressive_Buddy_Tier=6,
                   Movable_Hole=1, Progressive_Sledgehammer=2, Progressive_Hole_Size=19, Progressive_Day_Length=3,
                   Progressive_Plant_Upgrade=1)
        self.assertGreater(level(**mid, Berry_Blitz=1), level(**mid))
        self.assertEqual(level(Vacuum=1, Progressive_Berry_Buddy=1), 2)  # levels 2-3 by growers alone
        self.assertEqual(level(Vacuum=1, Progressive_Berry_Buddy=3), 3)

    def test_rewind_needs_better_berries(self) -> None:
        self.collect_by_name(["Vacuum", "Progressive Berry Buddy", "Progressive Berry Growth",
                              "Progressive Day Length", "Star Orb Generator"])
        self.assertFalse(self.can_reach_location("Rewind 1"))
        self.collect_by_name(["Star Wand", "Progressive Buddy Tier"])
        self.assertTrue(self.can_reach_location("Rewind 1"))


class TestStarLocked(BerryBuryBerryTestBase):
    options = {"shop_style": "star_locked", "golden_pedestal_sanity": True}

    def test_item_totals_count_the_locked_movable_hole(self) -> None:
        # The Movable Hole sits on "10 Coins" outside the pool; it still counts in item_totals.
        self.assertEqual(self.world.fill_slot_data()["item_totals"]["Movable Hole"], 1)

    def test_items(self) -> None:
        names = [i.name for i in self.multiworld.itempool]
        self.assertNotIn("Star Wand", names)
        self.assertEqual(names.count("Progressive Buddy Tier"), 12)  # 11 berries + Belladonna

    def test_no_buddy_tier_checks_or_wand_bubble(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertFalse([n for n in names if n.startswith("Berry Buddy ")])
        self.assertNotIn("Speech Bubble - Star Wand", names)
        self.assertIn("Shop 1 Star Wand", names)  # the slot stays a check

    def test_movable_hole_on_10_coins(self) -> None:
        self.assertEqual(self.world.get_location("10 Coins").item.name, "Movable Hole")

    def test_slots_need_star_orbs(self) -> None:
        # Shop Vacuum ($25, free in Classic) is locked behind 48 Star Orbs at 5 pages.
        self.assertFalse(self.can_reach_location("Shop 1 Vacuum"))
        costs = self.world.fill_slot_data()["shop_orb_costs"]
        self.assertEqual(len(costs), 5)
        self.assertEqual((costs[0][0], costs[3][0]), (1, 21))  # Berry Buddy 1 on Shop 1 and Shop 4

    def test_tiers_from_items(self) -> None:
        self.collect_by_name(["Progressive Berry Buddy", "Bibble", "Progressive Sledgehammer"])
        self.assertFalse(self.can_reach_location("Golden Pedestal - Raspberry"))
        self.collect_by_name(["Progressive Buddy Tier"])
        self.assertTrue(self.can_reach_location("Golden Pedestal - Raspberry"))


class TestStarLockedNoCheck(BerryBuryBerryTestBase):
    options = {"shop_style": "star_locked", "prop_star_orbs": "no_check", "goal": "belladonna"}

    def test_extra_coin_milestones(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        for n in ("15 Coins", "3,840 Coins", "10 Coins"):
            self.assertIn(n, names)
        self.assertNotIn(PROP_LOCATION_NAMES["Rock 6 (1)"], names)


class TestNoPropChecks(BerryBuryBerryTestBase):
    options = {"prop_star_orbs": "no_check"}

    def test_goal_becomes_all_endings(self) -> None:
        self.assertEqual(self.world.options.goal.value, self.world.options.goal.option_all_endings)

    def test_no_props(self) -> None:
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertFalse([p.name for p in PROPS if PROP_LOCATION_NAMES[p.name] in names])
        self.assertIn("Black Star - Taxi Puzzle", names)
        self.assertNotIn("15 Coins", names)  # only with the Star Locked shop


class TestSmoothieRecipes(FullTestBase):
    def test_every_recipe_is_valid(self) -> None:
        # The mod only accepts 12 counts adding to 10 (MorePuzzles.Recipe); the game's blender counts any tier 0-11.
        from ..data import SMOOTHIE_MAX_TIER, SMOOTHIE_SIZE, random_smoothie_recipe
        rng, used = random.Random(3), set()
        for _ in range(5000):
            recipe = random_smoothie_recipe(rng)
            self.assertEqual(len(recipe), 12)
            self.assertEqual(sum(recipe), SMOOTHIE_SIZE)
            tiers = [t for t, n in enumerate(recipe) if n]
            self.assertEqual(len(tiers), 4)
            self.assertLessEqual(max(tiers), SMOOTHIE_MAX_TIER)
            self.assertIn(5, recipe)
            used.update(tiers)
        self.assertEqual(used, set(range(SMOOTHIE_MAX_TIER + 1)))  # every berry Blueberry..Peach shows up


class TestBuddyNamesDefault(BerryBuryBerryTestBase):
    def test_no_names(self) -> None:
        self.assertEqual(self.world.fill_slot_data()["buddy_names"], [])


class TestBuddyNamesShort(BerryBuryBerryTestBase):
    options = {"buddy_names": ["Alice", "Bob", "Charlie"]}

    def test_order_kept(self) -> None:
        self.assertEqual(self.world.fill_slot_data()["buddy_names"], ["Alice", "Bob", "Charlie"])


class TestBuddyNamesLong(BerryBuryBerryTestBase):
    names = [f"Name {i}" for i in range(12)]
    options = {"buddy_names": names}

    def test_shuffled_and_complete(self) -> None:
        sent = self.world.fill_slot_data()["buddy_names"]
        self.assertEqual(sorted(sent), sorted(self.names))  # every name kept, none lost or repeated


class TestBuddyNamesOption(unittest.TestCase):
    def test_cleans_entries(self) -> None:
        from ..options import BuddyNames
        self.assertEqual(BuddyNames.from_any(["  Alice ", "", 42, None, "Bob"]).value, ["Alice", "42", "Bob"])
        self.assertEqual(BuddyNames.from_any([]).value, [])

    def test_rejects_long_names(self) -> None:
        from ..options import BuddyNames
        with self.assertRaises(ValueError):
            BuddyNames.from_any(["x" * (BuddyNames.max_length + 1)])
