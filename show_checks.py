from checks import check_moving, check_position

CHECKS = {
    "position": check_position,
    "moving": check_moving,
}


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
            "checks": checks,
        }
    return drivers
