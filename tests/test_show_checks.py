import json
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

from show_checks import (
    CHECKS,
    build_driver_checks,
    save_records,
    save_snapshot,
    summarize_checks,
    to_records,
    to_snapshot,
)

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

    def test_drivers_with_a_truck_are_also_summarized_on_their_own(self):
        links = {"DRIVER1": "truck_1", "DRIVER2": "truck_2"}
        truck_positions = {"truck_1": position(1), "truck_2": position(1)}
        mc2_tablet_positions = {"DRIVER1": position(1), "DRIVER3": position(1), "DRIVER4": position(1)}
        drivers = build_driver_checks(NOW, links, truck_positions, mc2_tablet_positions)
        with_truck = summarize_checks(drivers)["position"]["with_truck"]
        self.assertEqual(with_truck["drivers"], 2)
        self.assertEqual(with_truck["verdicts"]["agree"], {"count": 1, "percent": 50.0})
        self.assertEqual(with_truck["verdicts"]["geotab only"], {"count": 1, "percent": 50.0})
        self.assertNotIn("trinium only", with_truck["verdicts"])

    def test_no_drivers_with_a_truck_gives_an_empty_summary(self):
        drivers = build_driver_checks(NOW, {}, {}, {"DRIVER1": position(1)})
        with_truck = summarize_checks(drivers)["position"]["with_truck"]
        self.assertEqual(with_truck["drivers"], 0)
        self.assertEqual(with_truck["verdicts"], {})
        self.assertIsNone(with_truck["agree_percent_of_compared"])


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


def leg(driver_code, leg_id, priority):
    return {
        "driver_code": driver_code,
        "leg_id": leg_id,
        "priority": priority,
        "order_and_container": "ORDER CONTAINER",
        "pickup_code": "PICKUP",
        "delivery_code": "DELIVERY",
    }


class TestToSnapshot(unittest.TestCase):

    def snapshot(self, legs):
        drivers = build_driver_checks(NOW, {"DRIVER1": "truck_1"}, {"truck_1": position(1, speed_mph=40)}, {"DRIVER1": position(1)})
        return to_snapshot(NOW, drivers, summarize_checks(drivers), legs)

    def test_picked_up_leg_is_chosen_over_an_assigned_one(self):
        snapshot = self.snapshot([leg("DRIVER1", 100, 3), leg("DRIVER1", 200, 2)])
        self.assertEqual(snapshot["drivers"][0]["leg"]["leg_id"], 200)

    def test_assigned_leg_is_chosen_when_nothing_is_picked_up(self):
        snapshot = self.snapshot([leg("DRIVER1", 100, 1), leg("DRIVER1", 200, 3)])
        self.assertEqual(snapshot["drivers"][0]["leg"]["leg_id"], 200)

    def test_driver_with_only_a_queued_leg_has_no_leg(self):
        snapshot = self.snapshot([leg("DRIVER1", 100, 1)])
        self.assertIsNone(snapshot["drivers"][0]["leg"])

    def test_another_drivers_leg_is_not_used(self):
        snapshot = self.snapshot([leg("DRIVER2", 100, 2)])
        self.assertIsNone(snapshot["drivers"][0]["leg"])

    def test_reading_has_time_as_text_and_age_in_seconds(self):
        reading = self.snapshot([])["drivers"][0]["geotab"]
        self.assertEqual(reading, {
            "lat": 41.80,
            "lon": -87.70,
            "speed_mph": 40,
            "time": "2026-12-09T14:59:00+00:00",
            "age_seconds": 60,
        })

    def test_missing_reading_stays_none(self):
        drivers = build_driver_checks(NOW, {}, {}, {"DRIVER1": position(1)})
        snapshot = to_snapshot(NOW, drivers, summarize_checks(drivers), [])
        self.assertIsNone(snapshot["drivers"][0]["geotab"])
        self.assertIsNone(snapshot["drivers"][0]["device_id"])

    def test_checks_keep_only_verdict_and_detail(self):
        checks = self.snapshot([])["drivers"][0]["checks"]
        self.assertEqual(checks["position"], {"verdict": "agree", "detail": "0.00 mi apart"})

    def test_whole_snapshot_saves_as_json(self):
        snapshot = self.snapshot([leg("DRIVER1", 100, 2)])
        self.assertEqual(json.loads(json.dumps(snapshot)), snapshot)


class TestSaveFiles(unittest.TestCase):

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.folder = os.path.join(self.temporary.name, "reports")

    def tearDown(self):
        self.temporary.cleanup()

    def read_lines(self, file_name):
        with open(os.path.join(self.folder, "checks", file_name)) as file:
            return [json.loads(line) for line in file]

    def test_saved_snapshot_reads_back_the_same(self):
        save_snapshot({"checked_at": "now", "drivers": []}, self.folder)
        with open(os.path.join(self.folder, "checks_latest.json")) as file:
            self.assertEqual(json.load(file), {"checked_at": "now", "drivers": []})

    def test_second_snapshot_replaces_the_first(self):
        save_snapshot({"round": 1}, self.folder)
        save_snapshot({"round": 2}, self.folder)
        with open(os.path.join(self.folder, "checks_latest.json")) as file:
            self.assertEqual(json.load(file), {"round": 2})
        self.assertEqual(os.listdir(self.folder), ["checks_latest.json"])

    def test_records_from_two_rounds_share_the_days_file(self):
        save_records([{"round": 1}, {"round": 1}], date(2026, 12, 9), self.folder)
        save_records([{"round": 2}], date(2026, 12, 9), self.folder)
        self.assertEqual(self.read_lines("2026-12-09.jsonl"), [{"round": 1}, {"round": 1}, {"round": 2}])

    def test_another_day_goes_to_another_file(self):
        save_records([{"round": 1}], date(2026, 12, 9), self.folder)
        save_records([{"round": 2}], date(2026, 12, 10), self.folder)
        self.assertEqual(self.read_lines("2026-12-09.jsonl"), [{"round": 1}])
        self.assertEqual(self.read_lines("2026-12-10.jsonl"), [{"round": 2}])


if __name__ == "__main__":
    unittest.main()
