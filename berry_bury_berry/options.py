from __future__ import annotations

import random
import typing
from dataclasses import dataclass

from Options import (
    Choice, DeathLink, DefaultOnToggle, OptionCounter, OptionGroup, OptionList, PerGameCommonOptions, Range, StartInventoryPool, Toggle,
)

from .data import FILLER_DEFAULT_WEIGHTS, FILLER_NAMES, TRAP_NAMES

# Player-facing options. Every option here shows up in the template YAML and on the website.


class Goal(Choice):
    """
    What you need to do to complete your game.

    Consume All Props: Get every prop check (eat every prop on the map at least once; progress is kept across Rewinds).
    Happiness: Use the Star Key to open the door in the outer wall.
    Chainsaw: Solve all 7 Black Star puzzles, listen to the final cassette, and put the grey disk in the computer.
    Gnome: Consume every gnome on the map in a single run, then put the red disk in the computer.
    Belladonna: Upgrade a Berry Buddy past Pumpkin into a Belladonna Buddy and throw its fruit in the hole.
    All Endings: Get all 4 endings above on your save file.
    All Endings and Props: All 4 endings, and every prop check.

    Rewind Goal Count can add a Rewind requirement on top of any of these.
    """

    display_name = "Goal"

    option_consume_all_props = 0
    option_happiness = 1
    option_chainsaw = 2
    option_gnome = 3
    option_belladonna = 4
    option_all_endings = 5
    option_all_endings_and_props = 6

    # Caigan's original option name for the Happiness ending.
    alias_star_key = option_happiness

    default = option_consume_all_props


class RewindGoalCount(Range):
    """
    Adds a Rewind requirement to your goal: you also need to Rewind this many times. 0 means no Rewind requirement.
    """

    display_name = "Rewind Goal Count"

    range_start = 0
    range_end = 25
    default = 0


class HoleGrowth(Choice):
    """
    How the hole gets bigger. A bigger hole can swallow bigger props.

    Progressive Cap: The hole still grows by feeding it berries, but it can never be bigger than the number of
    Progressive Hole Size items you have received (19 in the pool, one per level above level 1).
    Progressive Direct: Each Progressive Hole Size item makes the hole one level bigger, permanently (Rewind does not
    shrink it). Feeding berries no longer grows the hole.
    Vanilla: The hole grows by feeding it berries, like the base game. No Progressive Hole Size items.
    """

    display_name = "Hole Growth"

    option_progressive_cap = 0
    option_progressive_direct = 1
    option_vanilla = 2

    default = option_progressive_cap


class RewindChecks(DefaultOnToggle):
    """
    Each Rewind you buy is a check (location). The number of these checks is set by Rewind Check Count.
    """

    display_name = "Rewind Checks"


class RewindCheckCount(Range):
    """
    How many Rewinds are checks, when Rewind Checks is on.

    Besides a number, you can use:
    random-low: 5 to 12
    random-middle: 12 to 18
    random-high: 18 to 25
    random: 5 to 25
    """

    display_name = "Rewind Check Count"

    range_start = 5
    range_end = 25
    default = 15

    # Exact bands, not Archipelago's default weighted "random-low/middle/high" curves.
    BANDS = {
        "random-low": (5, 12),
        "random-middle": (12, 18),
        "random-mid": (12, 18),
        "random-high": (18, 25),
    }

    @classmethod
    def from_text(cls, text: str) -> Range:
        band = cls.BANDS.get(text.lower().strip())
        if band is not None:
            # Option rolling uses the generator-seeded global random, same as Range.from_text itself.
            return cls(random.randint(*band))
        return super().from_text(text)


class ShopPages(Range):
    """
    How many shop pages there are. Shop 1 is the normal shop. Every Rewind you buy opens the next page (Shop 2 after
    the 1st Rewind, Shop 3 after the 2nd, ...): a full copy of the shop where every slot is a new check.
    Prices climb from page to page: normal price x (page / pages), then raised by (pages x pages)%, rounded up.
    For example, 5 pages cost 25%, 50%, 75%, 100% and 125% of the normal price. Rewinds scale the same way: Rewind 1
    uses Shop 1's percentage, Rewind 2 Shop 2's, and so on (after the last page, the last page's).
    1 = only the normal shop, at normal prices. Every page adds 87 checks.
    If your options can't produce the money for the last pages in logic, the generator removes them and logs a warning.
    """

    display_name = "Shop Pages"

    range_start = 1
    range_end = 35
    default = 5


class RewindGrowthBonus(Toggle):
    """
    Rewinding gives +25% permanent Berry Grow Speed, like the base game.

    When off, Rewinding gives no growth bonus. Instead, Progressive Berry Growth items (+25% each) are shuffled into
    the item pool: as many as Berry Growth Count.
    """

    display_name = "Rewind Growth Bonus"


class BerryGrowthCount(Range):
    """
    How many Progressive Berry Growth items are in the item pool when Rewind Growth Bonus is off. Each one makes
    berries grow 25% faster (8 items = 3.00x). Ignored when Rewind Growth Bonus is on.
    """

    display_name = "Berry Growth Count"

    range_start = 0
    range_end = 16  # data.MAX_BERRY_GROWTH
    default = 8


class ShopStyle(Choice):
    """
    How the shop works.

    Classic: Shop slots cost Money. Berry Buddies are upgraded by throwing the Star Wand at them, for Star Orbs.
    Star Locked: Every shop slot is locked behind a Star Orb price first (1 to 300 orbs, rising with the slot's
    Money price). Unlock it with Star Orbs, then buy it with Money to get its check. Slots unlock in the same order
    they are bought (Sledgehammer 2 after Sledgehammer 1). Star Orbs no longer upgrade Buddies: 12 Progressive Buddy
    Tier items upgrade every Buddy at once, new ones too (the 12th makes one Buddy the Belladonna Buddy, until its
    ending is done). There is no Star Wand item and no Buddy Tier Sanity in this style.
    """

    display_name = "Shop Style"

    option_classic = 0
    option_star_locked = 1

    default = option_classic


class BuddyTierSanity(DefaultOnToggle):
    """
    Every Berry Buddy reaching every berry tier with the Star Wand is a check (11 tiers x 7 Buddies = 77 checks).
    Not used with the Star Locked shop style.

    Adds 11 Progressive Buddy Tier items: the Star Wand can only upgrade a Buddy up to the highest tier you have
    received (Blueberry > Raspberry > Strawberry > Kiwi > Plum > Apple > Pear > Peach > Banana > Pineapple >
    Watermelon > Pumpkin).
    """

    display_name = "Buddy Tier Sanity"


class PropStarOrbs(Choice):
    """
    Whether props are checks, and what they drop when the hole eats them.

    No Check: Props are not checks. They always drop their normal Star Orbs. Can't be used with the Consume All Props
    or All Endings and Props goals (the goal becomes All Endings).
    First Eat Check Only: Every prop is a check. The first time you eat a prop it only sends its check and drops no
    Star Orbs. Eating it again in a later run (props come back after a Rewind) drops its normal Star Orbs.
    Always: Every prop is a check, and props always drop their normal Star Orbs, the first time too.
    """

    display_name = "Prop Star Orbs"

    option_first_eat_check_only = 0
    option_always = 1
    option_no_check = 2

    default = option_first_eat_check_only


class CassetteSanity(Toggle):
    """
    Each of the 13 cassette tapes is a check.
    """

    display_name = "Cassette Sanity"


class GoldenPedestalSanity(Toggle):
    """
    Placing a golden berry on each of the 12 golden pedestals (one per berry type) is a check.
    """

    display_name = "Golden Pedestal Sanity"


class RandomizePuzzles(DefaultOnToggle):
    """
    Scrambles puzzles that are normally the same every game: the picture memory puzzle layout and the 5-digit radio
    code. The new radio code is still written on the wall behind the starting area.
    """

    display_name = "Randomize Puzzles"


class NGPlusModifierChoice(Choice):
    """Shared shape of the New Game+ modifiers that became options: off, an item in the pool, or on from the start."""

    option_off = 0
    option_item = 1
    option_start_with = 2

    # Older YAMLs used true/false. ("on" is avoided as a value name: YAML reads a bare `on` as true.)
    alias_false = option_off
    alias_true = option_item

    default = option_item


class InfiniteDayLength(NGPlusModifierChoice):
    """
    The New Game+ Infinite Daytime modifier: the day never ends (a small bed appears so you can end it yourself).

    Off: Not available.
    Item: A 9th Progressive Day Length is shuffled into the item pool. Receiving all 9 makes the day infinite.
    Start With: The day is infinite from the start. The Day Length items are left out of the pool (their shop slots
    stay as checks).
    """

    display_name = "Infinite Day Length"


class InfiniteHoleMovement(NGPlusModifierChoice):
    """
    The New Game+ Infinite Hole Movement modifier: moving the hole never uses up its fuel.

    Off: Not available.
    Item: A 9th Progressive Hole Movement Range is shuffled into the item pool. Receiving all 9 makes hole fuel
    infinite.
    Start With: Hole fuel is infinite from the start (you still need the Movable Hole item to move it). The 8 normal
    Range items are left out of the pool (their shop slots stay as checks).
    """

    display_name = "Infinite Hole Movement"


class FastAbilityCooldowns(NGPlusModifierChoice):
    """
    The New Game+ Fast Ability Cooldowns modifier: Berry Blitz and Berry Fountain recharge 3 times faster.

    Off: Not available.
    Item: 4 Progressive Fast Ability Cooldowns are shuffled into the item pool: 1.5x, 2x, 2.5x, then 3x (the full
    New Game+ speed).
    Start With: Abilities recharge 3 times faster from the start.
    """

    display_name = "Fast Ability Cooldowns"


class NoWalls(Toggle):
    """
    The New Game+ No Walls modifier: there are no walls, so every zone is open from the start.

    The Progressive Sledgehammer items are removed from the pool (the Sledgehammer shop slots stay as checks), and so
    are the "Break N Walls" checks and the Hammer speech bubble. The Chainsaw stays, because it also makes JUICE.
    """

    display_name = "No Walls"


class FillerWeights(OptionCounter):
    """
    How likely each filler item is (the items left over once every upgrade is placed). 0 turns a filler off.
    If every filler is 0, Coin Bundle is used.

    Coin Bundle: Money equal to 10% of your best day.
    Star Orb (1) / (5) / (25) / (100): a Star Orb of that size pops out of the hole.
    Berry Shower: the plant grows berries 3x faster for 10 seconds.
    Golden Touch: 30% of the normal berries on the map turn golden.
    Fuel Refill: the hole gets back 20% of its fuel tank. Never placed in your own shop.
    Daylight Bonus: 15 seconds of daylight are added to the day.

    Filler goes off during the day while you are walking around (not at night or in a cutscene). Coin Bundles also
    pay out in the shop.
    """

    display_name = "Filler Weights"
    valid_keys = FILLER_NAMES
    min = 0
    max = 100
    default = dict(FILLER_DEFAULT_WEIGHTS)


class TrapChance(Range):
    """
    Percentage chance that each filler item is replaced with a trap.
    """

    display_name = "Trap Chance"

    range_start = 0
    range_end = 100
    default = 10


class TrapWeights(OptionCounter):
    """
    How likely each trap is, when a filler item becomes a trap (see Trap Chance). 0 turns a trap off.

    Growth Slowdown: berries grow at half speed until the day ends (2 traps: 0.25x, 3: 0.125x). A day takes 3 at
    most; more wait for the next day.
    Hole Tax: the hole takes Money equal to 50% of your best day (at most what you have). The day goes on.
    Sundown: 20 seconds of daylight are lost.
    Hole Recall: the hole snaps back to the middle of the yard.
    Fuel Leak: the hole loses a quarter of its full fuel tank.
    Golden Berry Rot: 70% of the golden berries on the map turn into normal berries.
    Heavy Feet: you walk slower for 30 seconds.
    Vacuum Jam: the vacuum stops working for 30 seconds.

    Traps go off during the day while you are walking around (not at night or in a cutscene). Hole Tax also goes off
    in the shop.
    """

    display_name = "Trap Weights"
    valid_keys = TRAP_NAMES
    min = 0
    max = 100
    default = {name: 50 for name in TRAP_NAMES}


class BerryBuryBerryDeathLink(DeathLink):
    """
    When you die, everyone who enabled death link dies. Of course, the reverse is true too.

    In Berry Bury Berry, falling into the hole is a death: it sends a death to everyone linked. A death you receive
    works like falling in: the day ends at once and you lose half of the money you are carrying (banked money is safe).
    A death also hits at night. One that arrives in the shop hits a few seconds into the next day.
    """


class BuddyNames(OptionList):
    """
    Names for your Berry Buddies, used before the game's own random names. Empty by default: [].

    Example: ["Alice", "Bob", "Charlie"]

    With 7 names or fewer, new Buddies get them in the order you wrote them; Buddies after that get the game's names.
    With more than 7, the list is shuffled for this seed, and every new Buddy (also extra ones received with /send)
    takes the next name until the list runs out. Names are at most 32 characters.
    """

    display_name = "Buddy Names"
    max_length = 32

    @classmethod
    def from_any(cls, data: typing.Any) -> BuddyNames:
        option = super().from_any(data)
        names = [str(name).strip() for name in option.value if name is not None]
        names = [name for name in names if name]
        too_long = [name for name in names if len(name) > cls.max_length]
        if too_long:
            raise ValueError(f"Buddy Names: names can be at most {cls.max_length} characters: {too_long}")
        option.value = names
        return option


@dataclass
class BerryBuryBerryOptions(PerGameCommonOptions):
    goal: Goal
    rewind_goal_count: RewindGoalCount
    hole_growth: HoleGrowth
    rewind_checks: RewindChecks
    rewind_check_count: RewindCheckCount
    shop_pages: ShopPages
    shop_style: ShopStyle
    rewind_growth_bonus: RewindGrowthBonus
    berry_growth_count: BerryGrowthCount
    buddy_tier_sanity: BuddyTierSanity
    prop_star_orbs: PropStarOrbs
    cassette_sanity: CassetteSanity
    golden_pedestal_sanity: GoldenPedestalSanity
    randomize_puzzles: RandomizePuzzles
    infinite_day_length: InfiniteDayLength
    infinite_hole_movement: InfiniteHoleMovement
    fast_ability_cooldowns: FastAbilityCooldowns
    no_walls: NoWalls
    filler_weights: FillerWeights
    trap_chance: TrapChance
    trap_weights: TrapWeights
    death_link: BerryBuryBerryDeathLink
    buddy_names: BuddyNames
    start_inventory_from_pool: StartInventoryPool


option_groups = [
    OptionGroup("Goal", [Goal, RewindGoalCount]),
    OptionGroup("Hole", [HoleGrowth]),
    OptionGroup("Rewind", [RewindChecks, RewindCheckCount, RewindGrowthBonus, BerryGrowthCount]),
    OptionGroup("Shop and Economy", [ShopStyle, ShopPages]),
    OptionGroup(
        "Checks",
        [BuddyTierSanity, CassetteSanity, GoldenPedestalSanity, PropStarOrbs],
    ),
    OptionGroup("Gameplay", [RandomizePuzzles, BerryBuryBerryDeathLink]),
    OptionGroup("New Game+ Modifiers", [InfiniteDayLength, InfiniteHoleMovement, FastAbilityCooldowns,
                                        NoWalls]),
    OptionGroup(
        "Filler and Traps",
        [FillerWeights, TrapChance, TrapWeights],
    ),
    OptionGroup("Cosmetic", [BuddyNames]),
]

option_presets = {
    "short": {
        "goal": Goal.option_happiness,
        "rewind_checks": False,
        "shop_pages": 1,
        "buddy_tier_sanity": False,
        "cassette_sanity": False,
        "golden_pedestal_sanity": False,
    },
    "everything": {
        "goal": Goal.option_all_endings_and_props,
        "rewind_check_count": 25,
        "shop_pages": 10,
        "buddy_tier_sanity": True,
        "cassette_sanity": True,
        "golden_pedestal_sanity": True,
    },
}
