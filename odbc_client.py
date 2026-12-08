import os

import requests
from dotenv import load_dotenv

from config import REQUEST_TIMEOUT_SECONDS

load_dotenv()


def odbc_query(sql):
    url = os.getenv("ODBC_BASE_URL").rstrip("/") + "/query"
    headers = {"X-API-Key": os.getenv("ODBC_API_KEY")}
    body = {"query": sql}

    response = requests.post(url, headers=headers, json=body, timeout=REQUEST_TIMEOUT_SECONDS)

    # A failed query comes back as an error status with the reason in the body.
    if response.status_code != 200:
        raise RuntimeError(f"Trinium query failed ({response.status_code}): {response.text[:300]}")

    data = response.json()

    # Column names come back in mixed case, so make them all lowercase.
    rows = []
    for row in data.get("data") or []:
        lowercase_row = {}
        for column, value in row.items():
            lowercase_row[column.lower()] = value
        rows.append(lowercase_row)

    return rows


if __name__ == "__main__":
    print(f"Query result: {odbc_query('SELECT TOP 1 \"_File-Name\" FROM PUB.\"_File\"')}")
