from config import AGREE_MILES, COMPARE_MAX_AGE_MINUTES
from geo_math import distance_miles


def _is_fresh(position, now):
    if position is None:
        return False
    age_seconds = (now - position["time"]).total_seconds()
    return age_seconds <= COMPARE_MAX_AGE_MINUTES * 60


def check_position(now, truck_position, mc2_tablet_position):
    """Compare where Geotab and the MC2 tablet say a driver is. Either position can be None."""
    truck_is_fresh = _is_fresh(truck_position, now)
    tablet_is_fresh = _is_fresh(mc2_tablet_position, now)

    if truck_is_fresh and tablet_is_fresh:
        miles_apart = distance_miles(
            truck_position["lat"], truck_position["lon"],
            mc2_tablet_position["lat"], mc2_tablet_position["lon"],
        )
        if miles_apart <= AGREE_MILES:
            verdict = "agree"
        else:
            verdict = "differ"
        detail = f"{miles_apart:.2f} mi apart"
    elif truck_is_fresh:
        verdict = "geotab only"
        detail = "tablet reading is old or missing"
    elif tablet_is_fresh:
        verdict = "trinium only"
        detail = "truck reading is old or missing"
    else:
        verdict = "neither"
        detail = "both readings are old or missing"

    return {
        "geotab": truck_position,
        "trinium": mc2_tablet_position,
        "verdict": verdict,
        "detail": detail,
    }
