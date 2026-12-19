"""Copy this file to user_config.py and enter your own station settings.

user_config.py is excluded by .gitignore and must not be committed.
The callsign and radio-station license number belong to the same station.
Set verification_status to "verified" only after checking official license
information yourself. The application does not verify it online.
Use "synthetic" only for test data; synthetic records discard license_number.
state/city are optional local QTH labels and are not verified license addresses.
"""

MY_STATION = {
    "callsign": "",
    "license_number": "",
    "verification_status": "unverified",  # unverified / verified / synthetic
    "state": "",
    "city": "",
}

# Optional counterpart callsigns. These are labels only and are not verified.
THEIR_CALLSIGN = []
