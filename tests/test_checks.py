import unittest
from datetime import datetime, timedelta, timezone

from checks import check_position

NOW = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)


def position(minutes_old, lat=41.80, lon=-87.70):
    return {"lat": lat, "lon": lon, "time": NOW - timedelta(minutes=minutes_old)}


class TestCheckPosition(unittest.TestCase):

    def test_fresh_positions_close_together_agree(self):
        result = check_position(NOW, position(1), position(1, lat=41.801))
        self.assertEqual(result["verdict"], "agree")
        self.assertEqual(result["detail"], "0.07 mi apart")

    def test_fresh_positions_two_miles_apart_differ(self):
        result = check_position(NOW, position(1), position(1, lat=41.83))
        self.assertEqual(result["verdict"], "differ")

    def test_old_tablet_reading_is_geotab_only(self):
        result = check_position(NOW, position(1), position(10))
        self.assertEqual(result["verdict"], "geotab only")

    def test_no_linked_truck_is_trinium_only(self):
        result = check_position(NOW, None, position(1))
        self.assertEqual(result["verdict"], "trinium only")

    def test_both_old_is_neither(self):
        result = check_position(NOW, position(10), position(10))
        self.assertEqual(result["verdict"], "neither")

    def test_both_missing_is_neither(self):
        result = check_position(NOW, None, None)
        self.assertEqual(result["verdict"], "neither")

    def test_result_keeps_both_readings(self):
        truck = position(1)
        tablet = position(1, lat=41.801)
        result = check_position(NOW, truck, tablet)
        self.assertIs(result["geotab"], truck)
        self.assertIs(result["trinium"], tablet)


if __name__ == "__main__":
    unittest.main()
