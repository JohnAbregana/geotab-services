import unittest
from datetime import datetime, timedelta, timezone

from checks import check_moving, check_position

NOW = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)


def position(minutes_old, lat=41.80, lon=-87.70, speed_mph=0):
    return {"lat": lat, "lon": lon, "speed_mph": speed_mph, "time": NOW - timedelta(minutes=minutes_old)}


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


class TestCheckMoving(unittest.TestCase):

    def test_both_moving_agree(self):
        result = check_moving(NOW, position(1, speed_mph=45), position(1, speed_mph=40))
        self.assertEqual(result["verdict"], "agree")
        self.assertEqual(result["geotab"], True)
        self.assertEqual(result["trinium"], True)
        self.assertEqual(result["detail"], "truck 45 mph, tablet 40 mph")

    def test_both_stopped_agree(self):
        result = check_moving(NOW, position(1, speed_mph=0), position(1, speed_mph=2))
        self.assertEqual(result["verdict"], "agree")
        self.assertEqual(result["geotab"], False)

    def test_truck_moving_tablet_stopped_differ(self):
        result = check_moving(NOW, position(1, speed_mph=30), position(1, speed_mph=0))
        self.assertEqual(result["verdict"], "differ")

    def test_old_tablet_reading_is_geotab_only(self):
        result = check_moving(NOW, position(1, speed_mph=30), position(10, speed_mph=30))
        self.assertEqual(result["verdict"], "geotab only")
        self.assertIsNone(result["trinium"])

    def test_no_linked_truck_is_trinium_only(self):
        result = check_moving(NOW, None, position(1, speed_mph=30))
        self.assertEqual(result["verdict"], "trinium only")
        self.assertIsNone(result["geotab"])

    def test_both_missing_is_neither(self):
        result = check_moving(NOW, None, None)
        self.assertEqual(result["verdict"], "neither")


if __name__ == "__main__":
    unittest.main()
