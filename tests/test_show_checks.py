import unittest
from datetime import datetime, timedelta, timezone

from show_checks import CHECKS, build_driver_checks

NOW = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)


def position(minutes_old, lat=41.80, lon=-87.70, speed_mph=0):
    return {"lat": lat, "lon": lon, "speed_mph": speed_mph, "time": NOW - timedelta(minutes=minutes_old)}


class TestBuildDriverChecks(unittest.TestCase):

    def test_linked_driver_gets_every_check(self):
        drivers = build_driver_checks(NOW, {"DRIVER1": "truck_1"}, {"truck_1": position(1)}, {"DRIVER1": position(1)})
        self.assertEqual(drivers["DRIVER1"]["device_id"], "truck_1")
        self.assertEqual(list(drivers["DRIVER1"]["checks"]), list(CHECKS))
        self.assertEqual(drivers["DRIVER1"]["checks"]["position"]["verdict"], "agree")
        self.assertEqual(drivers["DRIVER1"]["checks"]["moving"]["verdict"], "agree")

    def test_driver_with_no_link_is_trinium_only(self):
        drivers = build_driver_checks(NOW, {}, {"truck_1": position(1)}, {"DRIVER1": position(1)})
        self.assertIsNone(drivers["DRIVER1"]["device_id"])
        self.assertEqual(drivers["DRIVER1"]["checks"]["position"]["verdict"], "trinium only")

    def test_linked_driver_with_no_tablet_reading_is_geotab_only(self):
        drivers = build_driver_checks(NOW, {"DRIVER1": "truck_1"}, {"truck_1": position(1)}, {})
        self.assertEqual(drivers["DRIVER1"]["checks"]["position"]["verdict"], "geotab only")

    def test_linked_truck_that_is_not_reporting_is_trinium_only(self):
        drivers = build_driver_checks(NOW, {"DRIVER1": "truck_1"}, {}, {"DRIVER1": position(1)})
        self.assertEqual(drivers["DRIVER1"]["device_id"], "truck_1")
        self.assertEqual(drivers["DRIVER1"]["checks"]["position"]["verdict"], "trinium only")

    def test_drivers_come_out_in_alphabetical_order(self):
        tablets = {"ZED": position(1), "ABLE": position(1), "MIKE": position(1)}
        drivers = build_driver_checks(NOW, {}, {}, tablets)
        self.assertEqual(list(drivers), ["ABLE", "MIKE", "ZED"])


if __name__ == "__main__":
    unittest.main()
