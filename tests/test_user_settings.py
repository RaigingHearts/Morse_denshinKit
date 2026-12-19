"""Tests for local station settings and callsign/license pairing."""

import unittest
from types import SimpleNamespace

from morse_sound_generator.user_settings import load_user_settings


class UserSettingsTests(unittest.TestCase):
    def test_missing_local_config_uses_neutral_defaults(self):
        settings = load_user_settings(config_module=None)
        self.assertEqual(settings["MY_STATION"], {
            "callsign": "",
            "license_number": "",
            "verification_status": "unverified",
        })
        self.assertEqual(settings["MY_CALLSIGN"], "")
        self.assertEqual(settings["MY_STATE"], "")
        self.assertEqual(settings["MY_CITY"], "")
        self.assertEqual(settings["THEIR_CALLSIGN"], ["コールサインを選択"])

    def test_callsign_and_license_number_are_loaded_as_one_station_record(self):
        local = SimpleNamespace(
            MY_STATION={
                "callsign": " ja0abc ",
                "license_number": " 第A-12345号 ",
                "verification_status": "unverified",
            },
            THEIR_CALLSIGN=["ja0xyz", "JA0XYZ"],
        )
        settings = load_user_settings(local)
        self.assertEqual(settings["MY_STATION"], {
            "callsign": "JA0ABC",
            "license_number": "第A-12345号",
            "verification_status": "unverified",
        })
        self.assertEqual(settings["MY_CALLSIGN"], "JA0ABC")
        self.assertEqual(settings["THEIR_CALLSIGN"], ["コールサインを選択", "JA0XYZ"])

    def test_verified_status_requires_both_identifiers(self):
        settings = load_user_settings(SimpleNamespace(MY_STATION={
            "callsign": "JA0ABC",
            "license_number": "",
            "verification_status": "verified",
        }))
        self.assertEqual(settings["MY_STATION"]["verification_status"], "unverified")

    def test_synthetic_station_never_keeps_a_license_number(self):
        settings = load_user_settings(SimpleNamespace(MY_STATION={
            "callsign": "JA0TEST",
            "license_number": "not-a-real-number",
            "verification_status": "synthetic",
        }))
        self.assertEqual(settings["MY_STATION"], {
            "callsign": "JA0TEST",
            "license_number": "",
            "verification_status": "synthetic",
        })

    def test_legacy_flat_personal_values_are_not_migrated(self):
        local = SimpleNamespace(
            MY_CALLSIGN="N0RANDOM",
            MY_STATE="NIIGATA",
            MY_CITY="SADO",
            THEIR_CALLSIGN=[],
        )
        settings = load_user_settings(local)
        self.assertEqual(settings["MY_STATION"]["callsign"], "")
        self.assertEqual(settings["MY_CALLSIGN"], "")
        self.assertEqual(settings["MY_STATE"], "")
        self.assertEqual(settings["MY_CITY"], "")

    def test_invalid_counterpart_list_falls_back_to_prompt(self):
        settings = load_user_settings(SimpleNamespace(THEIR_CALLSIGN="not-a-list"))
        self.assertEqual(settings["THEIR_CALLSIGN"], ["コールサインを選択"])

    def test_shared_phrase_and_region_choices_remain_in_appconfig(self):
        from morse_sound_generator import appconfig

        self.assertTrue(appconfig.PHRASE_CATEGORIES)
        self.assertTrue(appconfig.STATE_VALUES)
        self.assertTrue(appconfig.CITY_VALUES)
        self.assertEqual(appconfig.MY_CALLSIGN, "")


if __name__ == "__main__":
    unittest.main()
