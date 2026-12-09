import json
from datetime import datetime

from config import EXCLUDED_DRIVER_CODES
from odbc_client import odbc_query


# Trinium stores coordinates and speed as text. Some are blank, and 44 geofence
# rows hold a single space, which float() cannot convert.
def _text_to_number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def get_driver_legs():
    """Each driver's undelivered legs, as Trinium's dispatch screen holds them.
        priority 2 = picked up, on the way to delivery
        priority 3 = assigned, not picked up yet
        priority 1 = queued behind another leg"""
    legs = odbc_query("""
        SELECT UPPER(RTRIM(s.dds_sup_code)) AS driver_code,
               s.dds_dsp_seq                AS leg_id,
               s.dds_dsp_priority           AS priority,
               s.dds_dsp_type               AS leg_type,
               s.dds_current_order          AS order_and_container,
               s.dds_pickup_csx_code        AS pickup_code,
               s.dds_pickup_csx_name        AS pickup_name,
               s.dds_delivery_csx_code      AS delivery_code,
               s.dds_delivery_csx_name      AS delivery_name,
               d.dsp_pickup_in_time         AS pickup_in_time,
               d.dsp_pickup_out_time        AS pickup_out_time,
               d.dsp_delv_in_time           AS delivery_in_time
        FROM PUB.driverdispatch s
        JOIN PUB.despatch d ON d.dsp_seq = s.dds_dsp_seq
        WHERE s.dds_dsp_priority IN (1, 2, 3)
          AND d.dsp_delv_delivery_date IS NULL
    """)
    return [leg for leg in legs if leg["driver_code"] not in EXCLUDED_DRIVER_CODES]


def get_stop_locations():
    """Map point and gate outline for every stop on a current leg, keyed by stop code."""
    rows = odbc_query("""
        SELECT g.cgl_csx_code    AS stop_code,
               g.cgl_latitude    AS lat,
               g.cgl_longitude   AS lon,
               g.cgl_coordinates AS outline_json
        FROM PUB.csxgeolocation g
        WHERE g.cgl_csx_code IN (SELECT dds_pickup_csx_code FROM PUB.driverdispatch)
           OR g.cgl_csx_code IN (SELECT dds_delivery_csx_code FROM PUB.driverdispatch)
    """)

    stops = {}
    for row in rows:
        outline = []
        for corner in json.loads(row["outline_json"] or "[]"):
            outline.append((corner["lat"], corner["lng"]))

        stops[row["stop_code"]] = {
            "lat": _text_to_number(row["lat"]),
            "lon": _text_to_number(row["lon"]),
            "outline": outline,
        }
    return stops


def get_phone_positions():
    """Newest phone position per driver today, keyed by driver code."""
    rows = odbc_query("""
        SELECT UPPER(RTRIM(g.gps_sup_code)) AS driver_code,
               g.gps_latitude               AS lat,
               g.gps_longitude              AS lon,
               g.gps_speed                  AS speed,
               g.gps_date_time_dtz          AS phone_time
        FROM PUB.gpsdata g
        JOIN (SELECT gps_sup_code AS code, MAX(gps_date_time_dtz) AS newest
              FROM PUB.gpsdata
              WHERE gps_date = CURDATE() AND gps_latitude <> ''
              GROUP BY gps_sup_code) m
          ON g.gps_sup_code = m.code AND g.gps_date_time_dtz = m.newest
        WHERE g.gps_date = CURDATE()
    """)

    positions = {}
    for row in rows:
        lat = _text_to_number(row["lat"])
        lon = _text_to_number(row["lon"])
        phone_time = datetime.fromisoformat(row["phone_time"])

        # Some phones send a blank or 0,0 position, or a clock set to 1970.
        if not lat or not lon or phone_time.year < 2020:
            continue

        driver_code = row["driver_code"]
        if driver_code not in positions or phone_time > positions[driver_code]["time"]:
            positions[driver_code] = {
                "lat": lat,
                "lon": lon,
                "speed": _text_to_number(row["speed"]) or 0.0,
                "time": phone_time,
            }
    return positions
