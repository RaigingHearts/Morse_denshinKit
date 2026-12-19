"""Copy this file to user_config.py and enter your own station settings.

user_config.py is excluded by .gitignore and must not be committed.
The callsign and radio-station license number belong to the same station.
Set verification_status to "verified" only after checking the official
license information yourself. The application does not verify it online.
Use "synthetic" only for test data; synthetic records discard license_number.
"""

MY_STATION = {
    "callsign": "",
    "license_number": "",
    "verification_status": "unverified",  # unverified / verified / synthetic
}

# Optional counterpart callsigns. These are labels only and are not verified.
THEIR_CALLSIGN = []
