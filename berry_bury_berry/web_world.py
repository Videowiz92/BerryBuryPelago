from BaseClasses import Tutorial
from worlds.AutoWorld import WebWorld

from .options import option_groups, option_presets


class BerryBuryBerryWebWorld(WebWorld):
    game = "BerryBuryBerry"  # must match the World class
    theme = "grass"

    setup_en = Tutorial(
        "Multiworld Setup Guide",
        "A guide to setting up Berry Bury Berry for MultiWorld.",
        "English",
        "setup_en.md",
        "setup/en",
        ["Caigan","Videowiz92"],
    )
    tutorials = [setup_en]

    option_groups = option_groups
    options_presets = option_presets
