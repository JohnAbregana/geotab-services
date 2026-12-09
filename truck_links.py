import bisect
import json
from datetime import date, timedelta

from config import LINKS_FILE
from geo_math import distance_miles

# Checked against live data. Changing one means running the checks again.
HIT_FEET = 500
MIN_MOVING_PINGS = 8
MIN_SHARE_OF_PINGS = 0.7
MOVING_MPH = 7
LINK_MAX_AGE_DAYS = 3
FEET_PER_MILE = 5280


def _truck_position_at(points, when):
    """Where a truck was at one moment, estimated from the logged points just before and after."""
    index = bisect.bisect_right(points, when, key=lambda point: point[0])
    if index == 0 or index == len(points):
        return None

    before_time, before_lat, before_lon = points[index - 1]
    after_time, after_lat, after_lon = points[index]

    gap_seconds = (after_time - before_time).total_seconds()
    fraction = (when - before_time).total_seconds() / gap_seconds
    lat = before_lat + fraction * (after_lat - before_lat)
    lon = before_lon + fraction * (after_lon - before_lon)
    return lat, lon


def _count_hits(moving_pings, truck_tracks):
    """For each truck, how many of the driver's pings it was within HIT_FEET of."""
    hits = {}
    for ping in moving_pings:
        for device_id, points in truck_tracks.items():
            position = _truck_position_at(points, ping["time"])
            if position is None:
                continue
            truck_lat, truck_lon = position

            # Skip trucks more than about half a mile away before doing the exact maths.
            if abs(truck_lat - ping["lat"]) > 0.01 or abs(truck_lon - ping["lon"]) > 0.01:
                continue

            feet_apart = distance_miles(ping["lat"], ping["lon"], truck_lat, truck_lon) * FEET_PER_MILE
            if feet_apart <= HIT_FEET:
                hits[device_id] = hits.get(device_id, 0) + 1
    return hits


def _clear_winner(hits, ping_count):
    """The one truck that was beside the driver for enough of the pings. None if no truck was, or two were."""
    hits_needed = MIN_SHARE_OF_PINGS * ping_count

    close_trucks = []
    for device_id, hit_count in hits.items():
        if hit_count >= hits_needed:
            close_trucks.append(device_id)

    if len(close_trucks) != 1:
        return None
    return close_trucks[0]


def learn_truck_links(mc2_tablet_tracks, truck_tracks):
    """Pair each driver with the truck that travelled with their MC2 tablet. Returns {driver_code: device_id}."""
    candidates = {}
    for driver_code, pings in mc2_tablet_tracks.items():
        moving_pings = [ping for ping in pings if ping["speed_mph"] >= MOVING_MPH]
        if len(moving_pings) < MIN_MOVING_PINGS:
            continue

        hits = _count_hits(moving_pings, truck_tracks)
        best_truck = _clear_winner(hits, len(moving_pings))
        if best_truck:
            candidates[driver_code] = best_truck

    # A truck claimed by two drivers is linked to neither.
    claims = {}
    for device_id in candidates.values():
        claims[device_id] = claims.get(device_id, 0) + 1

    links = {}
    for driver_code, device_id in candidates.items():
        if claims[device_id] == 1:
            links[driver_code] = device_id
    return links


def _read_saved_links(path):
    try:
        with open(path) as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def load_truck_links(today, path=LINKS_FILE):
    """Saved links confirmed in the last LINK_MAX_AGE_DAYS days. Returns {driver_code: device_id}."""
    oldest_allowed = today - timedelta(days=LINK_MAX_AGE_DAYS)

    links = {}
    for driver_code, link in _read_saved_links(path).items():
        if date.fromisoformat(link["last_confirmed"]) >= oldest_allowed:
            links[driver_code] = link["device_id"]
    return links


def save_truck_links(learned_links, today, path=LINKS_FILE):
    """Write today's learned links into the saved file, dated today."""
    saved = _read_saved_links(path)

    for driver_code, device_id in learned_links.items():
        # A truck has one driver at a time, so an older link from another driver to this truck is removed.
        for other_driver in list(saved):
            if other_driver != driver_code and saved[other_driver]["device_id"] == device_id:
                del saved[other_driver]

        saved[driver_code] = {"device_id": device_id, "last_confirmed": today.isoformat()}

    with open(path, "w") as file:
        json.dump(saved, file, indent=2)
