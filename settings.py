import json
import os

SETTINGS_FILE = "settings.json"

DEFAULT_SETTINGS = {
    "rows": 5,
    "cols": 3,
    "format": "JPEG",
    "output_folder": ""
}


def load_settings():

    if not os.path.exists(SETTINGS_FILE):
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS

    with open(SETTINGS_FILE, "r") as f:
        return json.load(f)


def save_settings(data):

    with open(SETTINGS_FILE, "w") as f:
        json.dump(data, f, indent=4)