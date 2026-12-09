import unittest
from datetime import datetime, timedelta, timezone

from show_checks import CHECKS, build_driver_checks, summarize_checks, to_records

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


class TestSummarizeChecks(unittest.TestCase):

    def setUp(self):
        links = {"AGREES": "truck_1", "DIFFERS": "truck_2"}
        trucks = {"truck_1": position(1), "truck_2": position(1, lat=41.90)}
        tablets = {"AGREES": position(1), "DIFFERS": position(1), "NO_TRUCK": position(1), "OLD": position(30)}
        self.drivers = build_driver_checks(NOW, links, trucks, tablets)
        self.summary = summarize_checks(self.drivers)

    def test_counts_and_percents_of_all_drivers(self):
        verdicts = self.summary["position"]["verdicts"]
        self.assertEqual(verdicts["agree"], {"count": 1, "percent": 25.0})
        self.assertEqual(verdicts["differ"], {"count": 1, "percent": 25.0})
        self.assertEqual(verdicts["trinium only"], {"count": 1, "percent": 25.0})
        self.assertEqual(verdicts["neither"], {"count": 1, "percent": 25.0})

    def test_agreement_is_a_percent_of_the_compared_drivers(self):
        self.assertEqual(self.summary["position"]["drivers"], 4)
        self.assertEqual(self.summary["position"]["compared"], 2)
        self.assertEqual(self.summary["position"]["agree_percent_of_compared"], 50.0)

    def test_no_compared_drivers_gives_no_agreement_percent(self):
        summary = summarize_checks(build_driver_checks(NOW, {}, {}, {"NO_TRUCK": position(1)}))
        self.assertIsNone(summary["position"]["agree_percent_of_compared"])


class TestToRecords(unittest.TestCase):

    def test_one_record_per_driver_per_check(self):
        drivers = build_driver_checks(NOW, {"DRIVER1": "truck_1"}, {"truck_1": position(1)}, {"DRIVER1": position(1), "DRIVER2": position(1)})
        records = to_records(NOW, drivers)
        self.assertEqual(len(records), 2 * len(CHECKS))
        self.assertEqual(records[0], {
            "checked_at": "2026-12-09T15:00:00+00:00",
            "driver_code": "DRIVER1",
            "check": "position",
            "device_id": "truck_1",
            "verdict": "agree",
            "detail": "0.00 mi apart",
        })

    def test_key_fields_are_unique(self):
        drivers = build_driver_checks(NOW, {}, {}, {"DRIVER1": position(1), "DRIVER2": position(1)})
        keys = set()
        for record in to_records(NOW, drivers):
            keys.add((record["checked_at"], record["driver_code"], record["check"]))
        self.assertEqual(len(keys), 4)


if __name__ == "__main__":
    unittest.main()
