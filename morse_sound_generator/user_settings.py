"""Load per-user station settings without treating text as proof of a license."""

import importlib

DEFAULT_THEIR_CALLSIGN = ["コールサインを選択"]
DEFAULT_STATION = {
    "callsign": "",
    "name": "",
    "license_number": "",
    "verification_status": "unverified",
    "state": "",
    "city": "",
}
VALID_VERIFICATION_STATUSES = ("unverified", "verified", "synthetic")
_AUTO_CONFIG = object()


def _text(value):
    if value is None or not isinstance(value, str):
        return ""
    return value.strip()


def _load_station(config_module):
    raw = getattr(config_module, "MY_STATION", {})
    if not isinstance(raw, dict):
        raw = {}

    callsign = _text(raw.get("callsign")).upper()
    name = _text(raw.get("name")).upper()
    license_number = _text(raw.get("license_number"))
    status = _text(raw.get("verification_status")).lower()
    if status not in VALID_VERIFICATION_STATUSES:
        status = "unverified"

    if status == "synthetic":
        # "synthetic" is a status, not a license-number value.
        license_number = ""
    elif status == "verified" and not (callsign and license_number):
        status = "unverified"

    return {
        "callsign": callsign,
        "name": name,
        "license_number": license_number,
        "verification_status": status,
        "state": _text(raw.get("state")).upper(),
        "city": _text(raw.get("city")).upper(),
    }


def _load_their_stations(config_module):
    """Normalize structured station records and legacy callsign-only entries."""
    raw_stations = getattr(config_module, "THEIR_STATIONS", None)
    if isinstance(raw_stations, dict):
        raw_stations = [
            dict(value, callsign=key) if isinstance(value, dict) else key
            for key, value in raw_stations.items()
        ]
    if not isinstance(raw_stations, (list, tuple)) or not raw_stations:
        # An empty structured setting (as in the example config) must not
        # mask a populated legacy callsign list.
        raw_stations = getattr(config_module, "THEIR_CALLSIGN", [])
    if not isinstance(raw_stations, (list, tuple)):
        return []

    stations = []
    seen = set()
    for raw in raw_stations:
        if isinstance(raw, dict):
            callsign = _text(raw.get("callsign")).upper()
            name = _text(raw.get("name")).upper()
            state = _text(raw.get("state")).upper()
            city = _text(raw.get("city")).upper()
            status = _text(raw.get("verification_status")).lower()
            if status not in VALID_VERIFICATION_STATUSES:
                status = "synthetic"
        else:
            callsign = _text(raw).upper()
            name = state = city = ""
            status = "synthetic"

        if not callsign or callsign == DEFAULT_THEIR_CALLSIGN[0] or callsign in seen:
            continue
        seen.add(callsign)
        stations.append({
            "callsign": callsign,
            "name": name,
            "state": state,
            "city": city,
            "verification_status": status,
        })
    return stations


def load_user_settings(config_module=_AUTO_CONFIG):
    """Load and normalize the optional local user_config module.

    A station's callsign and radio-station license number are stored together.
    Optional state/city values describe the operator's configured QTH, not
    proof of the station's licensed installation address. The application
    does not contact an authority or independently verify any value.
    Legacy flat personal settings are intentionally ignored.
    """
    if config_module is _AUTO_CONFIG:
        try:
            config_module = importlib.import_module(
                ".user_config", __package__
            )
        except ModuleNotFoundError as error:
            expected_name = "{}.user_config".format(__package__)
            if error.name != expected_name:
                raise
            config_module = None

    if config_module is None:
        station = dict(DEFAULT_STATION)
        their_stations = []
    else:
        station = _load_station(config_module)
        their_stations = _load_their_stations(config_module)

    return {
        "MY_STATION": station,
        "MY_CALLSIGN": station["callsign"],
        "MY_NAME": station["name"],
        "MY_STATE": station["state"],
        "MY_CITY": station["city"],
        "THEIR_STATIONS": their_stations,
        "THEIR_CALLSIGN": list(DEFAULT_THEIR_CALLSIGN) + [
            item["callsign"] for item in their_stations
        ],
    }


USER_SETTINGS = load_user_settings()
MY_STATION = USER_SETTINGS["MY_STATION"]
MY_CALLSIGN = USER_SETTINGS["MY_CALLSIGN"]
MY_NAME = USER_SETTINGS["MY_NAME"]
MY_STATE = USER_SETTINGS["MY_STATE"]
MY_CITY = USER_SETTINGS["MY_CITY"]
THEIR_STATIONS = USER_SETTINGS["THEIR_STATIONS"]
THEIR_CALLSIGN = USER_SETTINGS["THEIR_CALLSIGN"]
