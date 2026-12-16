# Berry Bury Berry

## Where is the options page?

The [player options page for this game](../player-options) contains all the options you need to configure and export a
config file.

## What does randomization do to this game?

Every purchase in the upgrade shop is a check. Buying a shop upgrade costs its normal price but sends an item into the
multiworld instead of giving you the upgrade. Each shop button shows whose item it holds. Your own upgrades arrive
from the multiworld instead, and stay with you permanently, even through a Rewind. Hold Tab in game to see the
upgrades you have received.

## What counts as a check?

- Every upgrade purchase in the shop, on every shop page: each Rewind you buy opens another page (Shop 2, Shop 3,
  ...) with the whole shop again at higher prices (5 pages by default)
- Rewinds (optional, 5 to 25 of them)
- Every prop on the map (about 1,150), the first time you eat it. Props still come back after a Rewind, but each one
  only counts once
- Milestones: gnomes eaten, props eaten, Money banked, Star Orbs banked, walls broken
- The 7 Black Star puzzles
- Endings you reach that aren't your goal
- Optional: every Berry Buddy reaching every berry tier, the 13 cassettes, the 12 golden pedestals

## What items are there?

Every shop upgrade (Berry Buddies, Sledgehammer strength, Vacuum, Movable Hole, Berry Blitz, and so on), plus
Progressive Hole Size (how big your hole may grow, so bigger props need more of them), Progressive Buddy Tiers,
Progressive Berry Growth, and filler: Coin Bundle, Star Orb (1, 5, 25 or 100), Berry Shower, Golden Touch, Fuel Refill
and Daylight Bonus. How often each filler appears can be set in your YAML (Filler Weights), and some filler can be
replaced by traps (Trap Chance, Trap Weights).

With the Star Locked shop style, every shop slot must first be unlocked with Star Orbs before you can buy it with
Money, and Progressive Buddy Tiers upgrade all your Buddies at once (there is no Star Wand).

## What else is randomized?

The radio code, Picture Memory, the smoothie recipe and the Red String puzzle are shuffled for each seed (on by
default). The clues in the game change to match.

Your Berry Buddies can be named from a list in your YAML (Buddy Names).

## Tips

- Berry Blitz is the best way to grow the hole: a Blitz day feeds it about three times as much as a normal day, and
  the hole's progress bar empties every morning.
- For big props, use the Berry Fountain on its own. If you also fire Berry Blitz, the flood of coins coming out of
  the hole can hold the prop up until the Fountain runs out.

## Does this game support DeathLink?

Yes (`death_link` in your YAML, off by default). Falling into the hole sends a death to everyone linked. A death you
receive works like falling in: the day ends at once and you lose half of the money you are carrying (banked money is
safe). A death that arrives at night hits at once. One that arrives in the shop hits a few seconds into the next
day.

## What is the goal?

By default: eat every prop on the map (collect every prop check, over as many runs as you like). Or pick the
Happiness, Chainsaw, Gnome or Belladonna Buddy ending, all four endings, or all four endings plus every prop. You can
also add "Rewind a set number of times" on top of any goal.
