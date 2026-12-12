from test.bases import WorldTestBase

from ..world import BerryBuryBerryWorld


class BerryBuryBerryTestBase(WorldTestBase):
    game = "BerryBuryBerry"
    # The first days' items are locked into checks by pre_fill; off for tests that hand out items from the pool.
    place_first_days_items = True

    def setUp(self) -> None:
        BerryBuryBerryWorld.place_first_days_items = self.place_first_days_items
        self.addCleanup(setattr, BerryBuryBerryWorld, "place_first_days_items", True)
        super().setUp()
