"""Load per-user operator settings without committing them to the repository."""

DEFAULT_THEIR_CALLSIGN = ["コールサインを選択"]


def _text_value(module, name):
    value = getattr(module, name, "")
    if value is None:
        return ""
    return str(value).strip()


def load_user_settings(config_module=None):
    """Load and normalize settings from the optional local user_config module.

    Passing a module-like object is supported for tests. If the local file is
    absent, neutral defaults are returned and the application remains usable.
    """
    if config_module is None:
        try:
            from . import user_config as config_module
        except ImportError:
            config_module = None

    if config_module is None:
        return {
            "MY_CALLSIGN": "",
            "MY_STATE": "",
            "MY_CITY": "",
            "THEIR_CALLSIGN": list(DEFAULT_THEIR_CALLSIGN),
        }

    candidates = getattr(config_module, "THEIR_CALLSIGN", DEFAULT_THEIR_CALLSIGN)
    if not isinstance(candidates, (list, tuple)):
        candidates = DEFAULT_THEIR_CALLSIGN
    callsigns = []
    for value in candidates:
        if isinstance(value, str):
            value = value.strip()
            if value and value != DEFAULT_THEIR_CALLSIGN[0] and value not in callsigns:
                callsigns.append(value)

    return {
        "MY_CALLSIGN": _text_value(config_module, "MY_CALLSIGN"),
        "MY_STATE": _text_value(config_module, "MY_STATE"),
        "MY_CITY": _text_value(config_module, "MY_CITY"),
        "THEIR_CALLSIGN": list(DEFAULT_THEIR_CALLSIGN) + callsigns,
    }


USER_SETTINGS = load_user_settings()
MY_CALLSIGN = USER_SETTINGS["MY_CALLSIGN"]
MY_STATE = USER_SETTINGS["MY_STATE"]
MY_CITY = USER_SETTINGS["MY_CITY"]
THEIR_CALLSIGN = USER_SETTINGS["THEIR_CALLSIGN"]
