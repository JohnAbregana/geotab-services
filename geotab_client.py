import os

import requests
from dotenv import load_dotenv

from config import REQUEST_TIMEOUT_SECONDS

load_dotenv()

GEOTAB_LOGIN_URL = "https://my.geotab.com/apiv1"

_session = {"credentials": None, "url": GEOTAB_LOGIN_URL}


def geotab_authenticate():
    if _session["credentials"]:
        return _session["credentials"]

    body = {
        "method": "Authenticate",
        "params": {
            "userName": os.getenv("GEOTAB_USERNAME"),
            "password": os.getenv("GEOTAB_PASSWORD"),
            "database": os.getenv("GEOTAB_DATABASE"),
        },
    }
    response = requests.post(GEOTAB_LOGIN_URL, json=body, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    data = response.json()

    if "error" in data:
        raise RuntimeError(f"Geotab login failed: {data['error'].get('message')}")

    """'path' is the hostname holding this database, or 'ThisServer' for the login one."""
    server_hostname = data["result"].get("path")
    if server_hostname and server_hostname != "ThisServer":
        _session["url"] = f"https://{server_hostname}/apiv1"

    _session["credentials"] = data["result"]["credentials"]
    return _session["credentials"]


def geotab_call(method, params=None):
    body = {
        "method": method,
        "params": {**(params or {}), "credentials": geotab_authenticate()},
    }
    response = requests.post(_session["url"], json=body, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    data = response.json()

    if "error" in data:
        raise RuntimeError(f"Geotab {method} failed: {data['error'].get('message')}")

    return data["result"]


def geotab_multi_call(calls):
    """Send many calls in one request. Returns one result per call, in the same order.

    calls is a list of (method, params) pairs, e.g. [("Get", {"typeName": "Device"})].
    """
    batch = [{"method": method, "params": params} for method, params in calls]
    return geotab_call("ExecuteMultiCall", {"calls": batch})



if __name__ == "__main__":
    print(len(geotab_authenticate()))
    
# data_credentials = geotab_authenticate()
# print(len(data_credentials))