import unittest

from geo_math import distance_miles, is_inside_outline

CHICAGO = (41.8781, -87.6298)
KANSAS_CITY = (39.0997, -94.5786)

SQUARE = [(0, 0), (0, 10), (10, 10), (10, 0)]

# An L: the corner between latitudes 4-10 and longitudes 4-10 is cut out.
L_SHAPE = [(0, 0), (0, 10), (4, 10), (4, 4), (10, 4), (10, 0)]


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


class TestIsInsideOutline(unittest.TestCase):

    def test_centre_of_square_is_inside(self):
        self.assertTrue(is_inside_outline(5, 5, SQUARE))

    def test_points_beside_square_are_outside(self):
        self.assertFalse(is_inside_outline(5, 11, SQUARE))
        self.assertFalse(is_inside_outline(-1, 5, SQUARE))

    def test_arm_of_l_shape_is_inside(self):
        self.assertTrue(is_inside_outline(8, 2, L_SHAPE))

    def test_cut_out_corner_of_l_shape_is_outside(self):
        self.assertFalse(is_inside_outline(8, 8, L_SHAPE))

    def test_corner_order_does_not_matter(self):
        backwards = list(reversed(L_SHAPE))
        self.assertTrue(is_inside_outline(8, 2, backwards))
        self.assertFalse(is_inside_outline(8, 8, backwards))

    def test_fewer_than_three_corners_is_never_inside(self):
        self.assertFalse(is_inside_outline(5, 5, [(0, 0), (10, 10)]))
        self.assertFalse(is_inside_outline(5, 5, []))


if __name__ == "__main__":
    unittest.main()
