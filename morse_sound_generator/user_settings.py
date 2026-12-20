"""Load per-user station settings without treating text as proof of a license."""

import importlib

DEFAULT_THEIR_CALLSIGN = ["コールサインを選択"]
DEFAULT_STATION = {
    "callsign": "",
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
        "license_number": license_number,
        "verification_status": status,
        "state": _text(raw.get("state")).upper(),
        "city": _text(raw.get("city")).upper(),
    }


def load_user_settings(config_module=_AUTO_CONFIG):
    """Load and normalize the optional local user_config module.

    A station's callsign and radio-station license number are stored together.
    Optional state/city values describe the operator's configured QTH, not
    proof of the station's licensed installation address. The application
    does not contact an authority or independently verify any value.
    Legacy flat callsign/location settings are intentionally ignored.
    """
    if config_module is _AUTO_CONFIG:
        try:
            config_module = importlib.import_module(
                ".user_config", __package__
            )
        except ModuleNotFoundError as error:
            # Ignore only the optional local file being absent. If that file
            # exists but one of its own imports is broken, surface the error.
            expected_name = "{}.user_config".format(__package__)
            if error.name != expected_name:
                raise
            config_module = None

    if config_module is None:
        station = dict(DEFAULT_STATION)
        candidates = DEFAULT_THEIR_CALLSIGN
    else:
        station = _load_station(config_module)
        candidates = getattr(config_module, "THEIR_CALLSIGN", DEFAULT_THEIR_CALLSIGN)

    if not isinstance(candidates, (list, tuple)):
        candidates = DEFAULT_THEIR_CALLSIGN
    callsigns = []
    for value in candidates:
        value = _text(value)
        if value and value != DEFAULT_THEIR_CALLSIGN[0] and value.upper() not in callsigns:
            callsigns.append(value.upper())

    return {
        "MY_STATION": station,
        "MY_CALLSIGN": station["callsign"],
        "MY_STATE": station["state"],
        "MY_CITY": station["city"],
        "THEIR_CALLSIGN": list(DEFAULT_THEIR_CALLSIGN) + callsigns,
    }


USER_SETTINGS = load_user_settings()
MY_STATION = USER_SETTINGS["MY_STATION"]
MY_CALLSIGN = USER_SETTINGS["MY_CALLSIGN"]
MY_STATE = USER_SETTINGS["MY_STATE"]
MY_CITY = USER_SETTINGS["MY_CITY"]
THEIR_CALLSIGN = USER_SETTINGS["THEIR_CALLSIGN"]
