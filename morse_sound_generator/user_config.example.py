"""Copy this file to user_config.py and enter your own station settings.

user_config.py is excluded by .gitignore and must not be committed.
The callsign and radio-station license number belong to the same station.
Set verification_status to "verified" only after checking official license
information yourself. The application does not verify it online.
Use "synthetic" only for test data; synthetic records discard license_number.
state/city are optional local QTH labels and are not verified license addresses.
Counterpart stations can include a first name and optional state/city values.
"""

MY_STATION = {
    "callsign": "",
    "name": "",  # First name used by {my_1stname} in template phrases.
    "license_number": "",
    "verification_status": "unverified",  # unverified / verified / synthetic
    "state": "",
    "city": "",
}

# Structured counterpart stations. Selecting a callsign in the GUI fills its
# name and, when provided, its state/city. These records are not verified.
THEIR_STATIONS = [
    {
        "callsign": "JA1ABC",
        "name": "TARO",
        "state": "TOKYO",
        "city": "TOKYO",
        "verification_status": "synthetic",
    },
]

# Legacy callsign-only form remains supported:
# THEIR_CALLSIGN = ["JA1ABC", "JA2XYZ"]
THEIR_CALLSIGN = []
