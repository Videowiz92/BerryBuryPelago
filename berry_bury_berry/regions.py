from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Region

from .data import SHOP_REGION, ZONES

if TYPE_CHECKING:
    from .world import BerryBuryBerryWorld

# Regions model the yard's wall sets:
#   Upgrade Screen (shop, always reachable) -> Zone 1 (start) -> Zone 2 -> ... -> Zone 5 (outer wall / Star Door)
# Wall set N separates Zone N from Zone N+1. Rules for crossing are in rules.py.


def entrance_name(from_zone: int) -> str:
    """Entrance from Zone N to Zone N+1."""
    return f"Wall Set {from_zone}"


def create_and_connect_regions(world: BerryBuryBerryWorld) -> None:
    names = (SHOP_REGION, *ZONES)
    world.multiworld.regions += [Region(name, world.player, world.multiworld) for name in names]

    world.get_region(SHOP_REGION).connect(world.get_region(ZONES[0]), "Start Day")
    for i in range(len(ZONES) - 1):
        world.get_region(ZONES[i]).connect(world.get_region(ZONES[i + 1]), entrance_name(i + 1))
