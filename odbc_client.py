import os
import json
import requests

from dotenv import load_dotenv

load_dotenv()

def odbc_query(sql):
    url = os.getenv("ODBC_BASE_URL") + "/query"
    headers = {"X-API-Key": os.getenv("ODBC_API_KEY")}
    body = {"query": sql}

    response = requests.post(url, headers=headers, json=body, timeout=int(os.getenv("ODBC_TIMEOUT")))
    response.raise_for_status()
    data = response.json()
    print(list(data.keys()))

    if "error" in data:
        raise Exception(f"ODBC Query failed: {data['error'].get('message')}")

    return data["data"]

if __name__ == "__main__":
    print(f"Query result: {odbc_query('SELECT TOP 1 \"_File-Name\" FROM PUB.\"_File\"')}")