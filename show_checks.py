import json
import os
import time
from datetime import datetime, timedelta, timezone

from checks import check_moving, check_position
from config import COMPARE_MAX_AGE_MINUTES, REFRESH_SECONDS, REPORTS_FOLDER
from geotab_data import get_truck_positions, get_truck_tracks
from trinium_data import get_driver_legs, get_mc2_tablet_positions, get_mc2_tablet_tracks
from truck_links import learn_truck_links, load_truck_links, save_truck_links

# Links are learned from this many minutes of driving, and learned again when they are this old.
# Checked against live data: one hour of truck points fits under Geotab's row limit.
LEARN_WINDOW_MINUTES = 60

CHECKS = {
    "position": check_position,
    "moving": check_moving,
}

VERDICTS = ("agree", "differ", "geotab only", "trinium only", "neither")


def build_driver_checks(now, links, truck_positions, mc2_tablet_positions):
    """Every check's result for each driver who has a tablet reading today or a linked truck."""
    driver_codes = set(mc2_tablet_positions) | set(links)

    drivers = {}
    for driver_code in sorted(driver_codes):
        device_id = links.get(driver_code)
        truck_position = truck_positions.get(device_id)
        mc2_tablet_position = mc2_tablet_positions.get(driver_code)

        checks = {}
        for check_name, check in CHECKS.items():
            checks[check_name] = check(now, truck_position, mc2_tablet_position)

        drivers[driver_code] = {
            "device_id": device_id,
            "truck_position": truck_position,
            "mc2_tablet_position": mc2_tablet_position,
            "checks": checks,
        }
    return drivers


def _summarize_one_check(drivers, check_name):
    """How many of these drivers got each verdict, and what percent of the compared ones agreed."""
    counts = {}
    for driver in drivers.values():
        verdict = driver["checks"][check_name]["verdict"]
        counts[verdict] = counts.get(verdict, 0) + 1

    verdicts = {}
    for verdict, count in counts.items():
        verdicts[verdict] = {"count": count, "percent": round(100 * count / len(drivers), 1)}

    compared = counts.get("agree", 0) + counts.get("differ", 0)
    agree_percent = None
    if compared > 0:
        agree_percent = round(100 * counts.get("agree", 0) / compared, 1)

    return {
        "drivers": len(drivers),
        "compared": compared,
        "agree_percent_of_compared": agree_percent,
        "verdicts": verdicts,
    }


def summarize_checks(drivers):
    """Each check's verdict counts and percents, for all drivers and again for only the drivers with a linked truck.
    Not every Trinium driver has a Geotab truck, so the second set is the fair one for judging Geotab."""
    drivers_with_truck = {}
    for driver_code, driver in drivers.items():
        if driver["device_id"] is not None:
            drivers_with_truck[driver_code] = driver

    summary = {}
    for check_name in CHECKS:
        summary[check_name] = _summarize_one_check(drivers, check_name)
        summary[check_name]["with_truck"] = _summarize_one_check(drivers_with_truck, check_name)
    return summary


def to_records(now, drivers):
    """Flatten the checks into one record per driver per check, ready to save as JSON or load into a table."""
    records = []
    for driver_code, driver in drivers.items():
        for check_name, check in driver["checks"].items():
            records.append({
                "checked_at": now.isoformat(),
                "driver_code": driver_code,
                "check": check_name,
                "device_id": driver["device_id"],
                "verdict": check["verdict"],
                "detail": check["detail"],
            })
    return records


def _pick_current_leg(driver_legs):
    """The leg a driver is working on: a picked-up leg (priority 2), else an assigned one (priority 3)."""
    for wanted_priority in (2, 3):
        for leg in driver_legs:
            if leg["priority"] == wanted_priority:
                return leg
    return None


def _reading_for_json(position, now):
    """A position with its time as text and its age in seconds. None stays None."""
    if position is None:
        return None
    return {
        "lat": position["lat"],
        "lon": position["lon"],
        "speed_mph": round(position["speed_mph"], 1),
        "time": position["time"].isoformat(),
        "age_seconds": round((now - position["time"]).total_seconds()),
    }


def to_snapshot(now, drivers, summary, legs):
    """Everything known about each driver right now, in a form that saves as JSON."""
    legs_by_driver = {}
    for leg in legs:
        if leg["driver_code"] not in legs_by_driver:
            legs_by_driver[leg["driver_code"]] = []
        legs_by_driver[leg["driver_code"]].append(leg)

    driver_records = []
    for driver_code, driver in drivers.items():
        leg = _pick_current_leg(legs_by_driver.get(driver_code, []))
        leg_record = None
        if leg is not None:
            leg_record = {
                "leg_id": leg["leg_id"],
                "priority": leg["priority"],
                "order_and_container": leg["order_and_container"],
                "pickup_code": leg["pickup_code"],
                "delivery_code": leg["delivery_code"],
            }

        checks = {}
        for check_name, check in driver["checks"].items():
            checks[check_name] = {"verdict": check["verdict"], "detail": check["detail"]}

        driver_records.append({
            "driver_code": driver_code,
            "device_id": driver["device_id"],
            "leg": leg_record,
            "geotab": _reading_for_json(driver["truck_position"], now),
            "trinium": _reading_for_json(driver["mc2_tablet_position"], now),
            "checks": checks,
        })

    return {
        "checked_at": now.isoformat(),
        "summary": summary,
        "drivers": driver_records,
    }


def save_snapshot(snapshot, folder=REPORTS_FOLDER):
    """Write the snapshot to checks_latest.json in the reports folder, replacing the previous one."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "checks_latest.json")
    unfinished_path = path + ".tmp"

    with open(unfinished_path, "w") as file:
        json.dump(snapshot, file, indent=2)

    # The finished file takes the old one's place in one step, so a reader never opens half a file.
    os.replace(unfinished_path, path)


def save_records(records, day, folder=REPORTS_FOLDER):
    """Add the records to that day's file in reports/checks, one JSON record per line."""
    day_folder = os.path.join(folder, "checks")
    os.makedirs(day_folder, exist_ok=True)
    path = os.path.join(day_folder, f"{day.isoformat()}.jsonl")

    with open(path, "a") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")


def _print_summary_table(title, summary):
    header = f"{title:<24}"
    for check_name in summary:
        header += f"{check_name.upper():<18}"
    print(header)

    for verdict in VERDICTS:
        line = f"{verdict:<24}"
        for check in summary.values():
            entry = check["verdicts"].get(verdict, {"count": 0, "percent": 0.0})
            cell = f"{entry['count']} ({entry['percent']}%)"
            line += f"{cell:<18}"
        print(line)

    line = f"{'compared':<24}"
    for check in summary.values():
        cell = f"{check['compared']} of {check['drivers']}"
        line += f"{cell:<18}"
    print(line)

    line = f"{'agreed, of compared':<24}"
    for check in summary.values():
        if check["agree_percent_of_compared"] is None:
            cell = "-"
        else:
            cell = f"{check['agree_percent_of_compared']}%"
        line += f"{cell:<18}"
    print(line)


def print_summary(summary):
    """Print each check's verdict counts and percents twice: for all drivers, then for drivers with a linked truck."""
    _print_summary_table("ALL DRIVERS", summary)

    with_truck = {}
    for check_name, check in summary.items():
        with_truck[check_name] = check["with_truck"]
    print()
    _print_summary_table("DRIVERS WITH A TRUCK", with_truck)


def print_checks(drivers):
    """Print one line per driver: the linked truck, then each check's verdict and detail.
    Drivers whose every check is "neither" are counted, not listed."""
    header = f"{'DRIVER':<12}{'TRUCK':<10}"
    for check_name in CHECKS:
        header += f"{check_name.upper():<14}{'DETAIL':<34}"
    print(header)

    hidden = 0
    for driver_code, driver in drivers.items():
        has_a_reading = False
        for check in driver["checks"].values():
            if check["verdict"] != "neither":
                has_a_reading = True
        if not has_a_reading:
            hidden += 1
            continue

        line = f"{driver_code:<12}{driver['device_id'] or '-':<10}"
        for check_name in CHECKS:
            check = driver["checks"][check_name]
            line += f"{check['verdict']:<14}{check['detail']:<34}"
        print(line)

    print(f"{hidden} drivers not listed: no reading under {COMPARE_MAX_AGE_MINUTES} minutes old from either source")


def refresh_links(today):
    """Learn links from the last hour, add them to the saved file, and return every saved link still in date."""
    mc2_tablet_tracks = get_mc2_tablet_tracks(LEARN_WINDOW_MINUTES)
    truck_tracks = get_truck_tracks(LEARN_WINDOW_MINUTES)
    learned_links = learn_truck_links(mc2_tablet_tracks, truck_tracks)

    save_truck_links(learned_links, today)
    return load_truck_links(today)


def run_one_round(now, links):
    """Fetch both sources, run the checks, save both report files and print the summary."""
    truck_positions = get_truck_positions()
    mc2_tablet_positions = get_mc2_tablet_positions()
    legs = get_driver_legs()

    drivers = build_driver_checks(now, links, truck_positions, mc2_tablet_positions)
    summary = summarize_checks(drivers)

    save_snapshot(to_snapshot(now, drivers, summary, legs))
    save_records(to_records(now, drivers), now.astimezone().date())

    print(f"\n{now.astimezone():%H:%M:%S}  {len(links)} links")
    print_summary(summary)


def main():
    links = {}
    links_learned_at = None

    while True:
        now = datetime.now(timezone.utc)
        try:
            links_are_old = links_learned_at is None or now - links_learned_at > timedelta(minutes=LEARN_WINDOW_MINUTES)
            if links_are_old:
                links = refresh_links(now.astimezone().date())
                links_learned_at = now
            run_one_round(now, links)
        except Exception as error:
            print(f"{now.astimezone():%H:%M:%S}  round skipped: {error}")

        if REFRESH_SECONDS == 0:
            break
        time.sleep(REFRESH_SECONDS)


if __name__ == "__main__":
    main()
