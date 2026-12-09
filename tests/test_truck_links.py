import os
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone

from truck_links import (
    _clear_winner,
    _count_hits,
    _truck_position_at,
    learn_truck_links,
    load_truck_links,
    save_truck_links,
)

START = datetime(2026, 12, 9, 15, 0, tzinfo=timezone.utc)


def minutes_in(minutes):
    return START + timedelta(minutes=minutes)


# A truck driving east for 10 minutes along latitude 41.80, one hundredth of a degree per minute.
TRUCK_POINTS = [(minutes_in(0), 41.80, -87.70), (minutes_in(10), 41.80, -87.60)]


def ping_on_the_road(minutes, speed_mph=40):
    """A tablet ping at the spot the truck above reaches after `minutes`."""
    return {"time": minutes_in(minutes), "lat": 41.80, "lon": -87.70 + 0.01 * minutes, "speed_mph": speed_mph}


def pings_on_the_road(count, speed_mph=40):
    pings = []
    for number in range(count):
        pings.append(ping_on_the_road(0.5 + number * 0.9, speed_mph))
    return pings


class TestTruckPositionAt(unittest.TestCase):

    def test_halfway_between_two_points(self):
        lat, lon = _truck_position_at(TRUCK_POINTS, minutes_in(5))
        self.assertAlmostEqual(lat, 41.80)
        self.assertAlmostEqual(lon, -87.65)

    def test_before_the_first_point_is_unknown(self):
        self.assertIsNone(_truck_position_at(TRUCK_POINTS, minutes_in(-1)))

    def test_after_the_last_point_is_unknown(self):
        self.assertIsNone(_truck_position_at(TRUCK_POINTS, minutes_in(11)))

    def test_truck_with_no_points_is_unknown(self):
        self.assertIsNone(_truck_position_at([], minutes_in(5)))


class TestCountHits(unittest.TestCase):

    def test_truck_beside_the_tablet_counts(self):
        hits = _count_hits([ping_on_the_road(2), ping_on_the_road(6)], {"beside": TRUCK_POINTS})
        self.assertEqual(hits, {"beside": 2})

    def test_truck_a_mile_north_does_not_count(self):
        a_mile_north = [(minutes_in(0), 41.8145, -87.70), (minutes_in(10), 41.8145, -87.60)]
        hits = _count_hits([ping_on_the_road(2)], {"far": a_mile_north})
        self.assertEqual(hits, {})

    def test_truck_1800_feet_north_does_not_count(self):
        nearby = [(minutes_in(0), 41.805, -87.70), (minutes_in(10), 41.805, -87.60)]
        hits = _count_hits([ping_on_the_road(2)], {"nearby": nearby})
        self.assertEqual(hits, {})


class TestClearWinner(unittest.TestCase):

    def test_one_truck_with_enough_hits_wins(self):
        self.assertEqual(_clear_winner({"a": 9, "b": 3}, 10), "a")

    def test_exactly_seventy_percent_is_enough(self):
        self.assertEqual(_clear_winner({"a": 7}, 10), "a")

    def test_no_hits_is_no_winner(self):
        self.assertIsNone(_clear_winner({}, 10))

    def test_under_seventy_percent_is_no_winner(self):
        self.assertIsNone(_clear_winner({"a": 6}, 10))

    def test_two_trucks_with_enough_hits_is_no_winner(self):
        self.assertIsNone(_clear_winner({"a": 9, "b": 8}, 10))


class TestLearnTruckLinks(unittest.TestCase):

    def test_driver_is_linked_to_the_truck_they_rode_in(self):
        links = learn_truck_links({"DRIVER1": pings_on_the_road(10)}, {"truck_1": TRUCK_POINTS})
        self.assertEqual(links, {"DRIVER1": "truck_1"})

    def test_too_few_moving_pings_is_not_linked(self):
        links = learn_truck_links({"DRIVER1": pings_on_the_road(7)}, {"truck_1": TRUCK_POINTS})
        self.assertEqual(links, {})

    def test_slow_pings_are_not_counted_as_moving(self):
        links = learn_truck_links({"DRIVER1": pings_on_the_road(10, speed_mph=2)}, {"truck_1": TRUCK_POINTS})
        self.assertEqual(links, {})

    def test_two_drivers_claiming_one_truck_links_neither(self):
        tracks = {"DRIVER1": pings_on_the_road(10), "DRIVER2": pings_on_the_road(10)}
        links = learn_truck_links(tracks, {"truck_1": TRUCK_POINTS})
        self.assertEqual(links, {})


class TestSavedLinks(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, "truck_links.json")

    def tearDown(self):
        self.folder.cleanup()

    def test_missing_file_gives_no_links(self):
        self.assertEqual(load_truck_links(date(2026, 12, 9), self.path), {})

    def test_saved_links_load_back_the_same(self):
        save_truck_links({"DRIVER1": "truck_1", "DRIVER2": "truck_2"}, date(2026, 12, 9), self.path)
        self.assertEqual(load_truck_links(date(2026, 12, 9), self.path), {"DRIVER1": "truck_1", "DRIVER2": "truck_2"})

    def test_link_is_kept_for_three_days(self):
        save_truck_links({"DRIVER1": "truck_1"}, date(2026, 12, 6), self.path)
        self.assertEqual(load_truck_links(date(2026, 12, 9), self.path), {"DRIVER1": "truck_1"})

    def test_link_older_than_three_days_is_ignored(self):
        save_truck_links({"DRIVER1": "truck_1"}, date(2026, 12, 5), self.path)
        self.assertEqual(load_truck_links(date(2026, 12, 9), self.path), {})

    def test_learning_a_link_again_renews_its_date(self):
        save_truck_links({"DRIVER1": "truck_1"}, date(2026, 12, 5), self.path)
        save_truck_links({"DRIVER1": "truck_1"}, date(2026, 12, 9), self.path)
        self.assertEqual(load_truck_links(date(2026, 12, 9), self.path), {"DRIVER1": "truck_1"})

    def test_truck_moves_to_the_driver_who_was_linked_last(self):
        save_truck_links({"DRIVER1": "truck_1"}, date(2026, 12, 8), self.path)
        save_truck_links({"DRIVER2": "truck_1"}, date(2026, 12, 9), self.path)
        self.assertEqual(load_truck_links(date(2026, 12, 9), self.path), {"DRIVER2": "truck_1"})


if __name__ == "__main__":
    unittest.main()
