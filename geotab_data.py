from datetime import datetime, timedelta, timezone

from geotab_client import geotab_call

KMH_TO_MPH = 0.621371
GEOTAB_MAX_ROWS = 50000

# A truck tracker silent for longer than this is treated as out of service.
# Checked against live data. Changing it means running the checks again.
TRACKER_MAX_SILENCE_DAYS = 7


def get_truck_positions():
    """Latest position of every truck whose tracker is in service, keyed by Geotab device id."""
    statuses = geotab_call("Get", {"typeName": "DeviceStatusInfo"})
    oldest_allowed = datetime.now(timezone.utc) - timedelta(days=TRACKER_MAX_SILENCE_DAYS)

    positions = {}
    for status in statuses:
        reported_at = datetime.fromisoformat(status["dateTime"])
        if reported_at < oldest_allowed:
            continue

        positions[status["device"]["id"]] = {
            "lat": status["latitude"],
            "lon": status["longitude"],
            "speed_mph": status["speed"] * KMH_TO_MPH,
            "is_driving": status["isDriving"],
            "time": reported_at,
        }
    return positions


def get_truck_tracks(minutes):
    """Every position each truck logged in the last `minutes`, keyed by device id, oldest first."""
    since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    records = geotab_call("Get", {
        "typeName": "LogRecord",
        "search": {"fromDate": since.strftime("%Y-%m-%dT%H:%M:%SZ")},
    })

    # Geotab returns at most 50,000 rows. Past that it keeps the oldest
    # and drops the newest without an error. A busy hour is about 39,000.
    if len(records) >= GEOTAB_MAX_ROWS:
        raise RuntimeError(
            f"Geotab returned {len(records)} truck points, which is its limit, "
            f"so the newest ones are missing. Ask for fewer than {minutes} minutes."
        )

    tracks = {}
    for record in records:
        device_id = record["device"]["id"]
        if device_id not in tracks:
            tracks[device_id] = []
        logged_at = datetime.fromisoformat(record["dateTime"])
        tracks[device_id].append((logged_at, record["latitude"], record["longitude"]))

    for points in tracks.values():
        points.sort()
    return tracks
