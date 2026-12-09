import unittest

from geo_math import distance_miles

CHICAGO = (41.8781, -87.6298)
KANSAS_CITY = (39.0997, -94.5786)


class TestDistanceMiles(unittest.TestCase):

    def test_same_point_is_zero(self):
        self.assertEqual(distance_miles(*CHICAGO, *CHICAGO), 0)

    def test_chicago_to_kansas_city(self):
        # Surveyed (ellipsoid) distance is 413.0 miles.
        self.assertAlmostEqual(distance_miles(*CHICAGO, *KANSAS_CITY), 413.0, delta=1.5)

    def test_one_degree_of_latitude_is_about_69_miles(self):
        self.assertAlmostEqual(distance_miles(41.0, -87.7, 42.0, -87.7), 69.0, delta=0.2)

    def test_one_degree_of_longitude_is_shorter_at_chicago(self):
        self.assertAlmostEqual(distance_miles(41.8, -88.7, 41.8, -87.7), 51.6, delta=0.2)

    def test_direction_does_not_matter(self):
        there = distance_miles(*CHICAGO, *KANSAS_CITY)
        back = distance_miles(*KANSAS_CITY, *CHICAGO)
        self.assertAlmostEqual(there, back)


if __name__ == "__main__":
    unittest.main()
