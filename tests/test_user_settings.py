"""Tests for local station settings and callsign/license pairing."""

import builtins
import unittest
from types import SimpleNamespace
from unittest import mock

from morse_sound_generator.user_settings import load_user_settings


class UserSettingsTests(unittest.TestCase):
    def test_missing_local_config_uses_neutral_defaults(self):
        settings = load_user_settings(config_module=None)
        self.assertEqual(settings["MY_STATION"], {
            "callsign": "",
            "license_number": "",
            "verification_status": "unverified",
            "state": "",
            "city": "",
        })
        self.assertEqual(settings["MY_CALLSIGN"], "")
        self.assertEqual(settings["MY_STATE"], "")
        self.assertEqual(settings["MY_CITY"], "")
        self.assertEqual(settings["THEIR_CALLSIGN"], ["コールサインを選択"])

    def test_callsign_license_and_qth_are_loaded_together(self):
        local = SimpleNamespace(
            MY_STATION={
                "callsign": " knfhtor ",
                "license_number": " synthetic ",
                "verification_status": "synthetic",
                "state": " niigata ",
                "city": " sado ",
            },
            THEIR_CALLSIGN=["jijjsnk", "KSMORST", "JIJJSNK"],
        )
        settings = load_user_settings(local)
        self.assertEqual(settings["MY_STATION"], {
            "callsign": "KNFHTOR",
            "license_number": "",
            "verification_status": "synthetic",
            "state": "NIIGATA",
            "city": "SADO",
        })
        self.assertEqual(settings["MY_CALLSIGN"], "KNFHTOR")
        self.assertEqual(settings["MY_STATE"], "NIIGATA")
        self.assertEqual(settings["MY_CITY"], "SADO")
        self.assertEqual(settings["THEIR_CALLSIGN"], [
            "コールサインを選択", "JIJJSNK", "KSMORST"
        ])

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
        self.assertEqual(settings["MY_STATION"]["license_number"], "")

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
        from morse_sound_generator import user_settings
        self.assertEqual(appconfig.MY_CALLSIGN, user_settings.MY_CALLSIGN)


    def test_absent_optional_local_module_uses_defaults(self):
        original_import = builtins.__import__

        def import_without_user_config(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "morse_sound_generator" and "user_config" in fromlist:
                raise ModuleNotFoundError(
                    "No module named 'morse_sound_generator.user_config'",
                    name="morse_sound_generator.user_config",
                )
            return original_import(name, globals, locals, fromlist, level)

        with mock.patch("builtins.__import__", side_effect=import_without_user_config):
            settings = load_user_settings()

        self.assertEqual(settings["MY_STATION"]["verification_status"], "unverified")
        self.assertEqual(settings["MY_CALLSIGN"], "")

    def test_import_error_inside_optional_local_config_is_not_hidden(self):
        original_import = builtins.__import__

        def import_with_broken_dependency(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "morse_sound_generator" and "user_config" in fromlist:
                raise ModuleNotFoundError(
                    "No module named 'broken_local_dependency'",
                    name="broken_local_dependency",
                )
            return original_import(name, globals, locals, fromlist, level)

        with mock.patch("builtins.__import__", side_effect=import_with_broken_dependency):
            with self.assertRaisesRegex(ModuleNotFoundError, "broken_local_dependency"):
                load_user_settings()


if __name__ == "__main__":
    unittest.main()
