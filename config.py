# How often the table reprints. 0 means print once and exit.
REFRESH_SECONDS = 60

# A Geotab reading older than this is ignored and the MC2 tablet is used instead.
GEOTAB_MAX_AGE_MINUTES = 5

# An MC2 tablet reading older than this is shown as "no recent fix".
MC2_TABLET_MAX_AGE_MINUTES = 15

# Where a stop has no outline, a driver this close to its map point is "near stop".
NEAR_STOP_MILES = 0.5

# Seconds to wait for Geotab or Trinium before giving up.
REQUEST_TIMEOUT_SECONDS = 60

# Driver codes that are not a person on the road: DARRIN is a placeholder for company yard moves, TEST and TD2 are Trinium test accounts.
EXCLUDED_DRIVER_CODES = ("DARRIN", "TEST", "TD2")

# How many days a truck is listed as inactive after being idle before being untracked
TRACKER_MAX_SILENCE_DAYS = 7

# Where learned driver-to-truck links are saved.
LINKS_FILE = "private/truck_links.json"

# Folder where reports are filed into but ignored
REPORTS_FOLDER = "reports"

# Geotab and MC2 tablet positions are compared only when both are this recent.
COMPARE_MAX_AGE_MINUTES = 2

# Positions this close to each other agree.
AGREE_MILES = 1
