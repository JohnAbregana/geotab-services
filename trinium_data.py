from config import EXCLUDED_DRIVER_CODES
from odbc_client import odbc_query


def get_driver_legs():
    """Each driver's undelivered legs, as Trinium's dispatch screen holds them.

    priority 2 = picked up, on the way to delivery
    priority 3 = assigned, not picked up yet
    priority 1 = queued behind another leg
    """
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
