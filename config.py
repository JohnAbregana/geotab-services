# How often the checks run again. 0 means run once and exit.
REFRESH_SECONDS = 60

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
