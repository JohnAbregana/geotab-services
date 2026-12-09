import math

EARTH_RADIUS_MILES = 3958.8


def distance_miles(lat1, lon1, lat2, lon2):
    """Straight-line distance between two points on the Earth's surface (haversine formula)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))

    half_chord = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return EARTH_RADIUS_MILES * 2 * math.asin(math.sqrt(half_chord))


def is_inside_outline(lat, lon, outline):
    """True if the point is inside the outline. The outline is a list of (lat, lon) corners.

    Imagine a line drawn east from the point. If it crosses the outline's edges an odd
    number of times, the point is inside. This is called ray casting.
    """
    if len(outline) < 3:
        return False

    inside = False
    previous_lat, previous_lon = outline[-1]

    for corner_lat, corner_lon in outline:
        edge_spans_point = (corner_lat > lat) != (previous_lat > lat)
        if edge_spans_point:
            crossing_lon = corner_lon + (lat - corner_lat) * (previous_lon - corner_lon) / (previous_lat - corner_lat)
            if lon < crossing_lon:
                inside = not inside
        previous_lat, previous_lon = corner_lat, corner_lon

    return inside
