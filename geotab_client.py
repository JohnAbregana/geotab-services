import os
import json
import requests

from dotenv import load_dotenv

load_dotenv()

def geotab_authenticate():
    body = {
        "method": "Authenticate",
        "params": 
            {
                "userName": os.getenv("GEOTAB_USERNAME"),
                "password": os.getenv("GEOTAB_PASSWORD"),
                "database": os.getenv("GEOTAB_DATABASE")
            }
    }

    response = requests.post("https://my.geotab.com/apiv1", json=body, timeout=30)
    response.raise_for_status()
    data = response.json()

    if "error" in data:
        raise Exception(f"Geotab Authentication failed: {data['error'].get('message')}")

    return data["result"]



# def get_name():
#     name = os.getenv("TEST_NAME")
#     return name
# print(get_name())


print(len(geotab_authenticate()))