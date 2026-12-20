"""Tests for local station settings and callsign/license pairing."""

import unittest
from types import SimpleNamespace
from unittest import mock

from morse_sound_generator.user_settings import load_user_settings


class UserSettingsTests(unittest.TestCase):
    def test_missing_local_config_uses_neutral_defaults(self):
        settings = load_user_settings(config_module=None)
        self.assertEqual(settings["MY_STATION"], {
            "callsign": "",
            "name": "",
            "license_number": "",
            "verification_status": "unverified",
            "state": "",
            "city": "",
        })
        self.assertEqual(settings["MY_CALLSIGN"], "")
        self.assertEqual(settings["MY_NAME"], "")
        self.assertEqual(settings["MY_STATE"], "")
        self.assertEqual(settings["MY_CITY"], "")
        self.assertEqual(settings["THEIR_STATIONS"], [])
        self.assertEqual(settings["THEIR_CALLSIGN"], ["コールサインを選択"])

    def test_callsign_license_name_and_qth_are_loaded_together(self):
        local = SimpleNamespace(
            MY_STATION={
                "callsign": " knfhtor ",
                "name": " taro ",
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
            "name": "TARO",
            "license_number": "",
            "verification_status": "synthetic",
            "state": "NIIGATA",
            "city": "SADO",
        })
        self.assertEqual(settings["MY_CALLSIGN"], "KNFHTOR")
        self.assertEqual(settings["MY_NAME"], "TARO")
        self.assertEqual(settings["MY_STATE"], "NIIGATA")
        self.assertEqual(settings["MY_CITY"], "SADO")
        self.assertEqual(settings["THEIR_CALLSIGN"], [
            "コールサインを選択", "JIJJSNK", "KSMORST"
        ])
        self.assertEqual(settings["THEIR_STATIONS"], [
            {"callsign": "JIJJSNK", "name": "", "state": "", "city": "", "verification_status": "synthetic"},
            {"callsign": "KSMORST", "name": "", "state": "", "city": "", "verification_status": "synthetic"},
        ])

    def test_structured_counterpart_stations_load_names_and_locations(self):
        local = SimpleNamespace(THEIR_STATIONS=[
            {
                "callsign": "ja1abc",
                "name": " hanako ",
                "state": " niigata ",
                "city": " sado ",
                "verification_status": "synthetic",
            },
            {"callsign": "JA1ABC", "name": "duplicate"},
            {"callsign": "JA2XYZ", "name": "taro"},
        ])
        settings = load_user_settings(local)
        self.assertEqual(settings["THEIR_CALLSIGN"], [
            "コールサインを選択", "JA1ABC", "JA2XYZ"
        ])
        self.assertEqual(settings["THEIR_STATIONS"][0], {
            "callsign": "JA1ABC",
            "name": "HANAKO",
            "state": "NIIGATA",
            "city": "SADO",
            "verification_status": "synthetic",
        })

    def test_empty_structured_list_falls_back_to_legacy_callsigns(self):
        local = SimpleNamespace(
            THEIR_STATIONS=[],
            THEIR_CALLSIGN=["ja1abc", "ja2xyz"],
        )
        settings = load_user_settings(local)
        self.assertEqual(settings["THEIR_CALLSIGN"], [
            "コールサインを選択", "JA1ABC", "JA2XYZ"
        ])
        self.assertEqual(
            [item["callsign"] for item in settings["THEIR_STATIONS"]],
            ["JA1ABC", "JA2XYZ"],
        )

    def test_nonempty_structured_list_takes_precedence_over_legacy(self):
        local = SimpleNamespace(
            THEIR_STATIONS=[{"callsign": "JA3NEW", "name": "TARO"}],
            THEIR_CALLSIGN=["JA1OLD"],
        )
        settings = load_user_settings(local)
        self.assertEqual(settings["THEIR_CALLSIGN"], [
            "コールサインを選択", "JA3NEW"
        ])

    def test_station_dictionary_form_is_supported(self):
        local = SimpleNamespace(THEIR_STATIONS={
            "ja1abc": {"name": "taro", "city": "sado"}
        })
        settings = load_user_settings(local)
        self.assertEqual(settings["THEIR_STATIONS"][0]["callsign"], "JA1ABC")
        self.assertEqual(settings["THEIR_STATIONS"][0]["name"], "TARO")
        self.assertEqual(settings["THEIR_STATIONS"][0]["city"], "SADO")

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
        self.assertEqual(settings["MY_STATION"]["name"], "")

    def test_legacy_flat_personal_values_are_not_migrated(self):
        local = SimpleNamespace(
            MY_CALLSIGN="N0RANDOM",
            MY_NAME="RANDOM",
            MY_STATE="NIIGATA",
            MY_CITY="SADO",
            THEIR_CALLSIGN=[],
        )
        settings = load_user_settings(local)
        self.assertEqual(settings["MY_STATION"]["callsign"], "")
        self.assertEqual(settings["MY_CALLSIGN"], "")
        self.assertEqual(settings["MY_NAME"], "")
        self.assertEqual(settings["MY_STATE"], "")
        self.assertEqual(settings["MY_CITY"], "")

    def test_invalid_counterpart_list_falls_back_to_prompt(self):
        settings = load_user_settings(SimpleNamespace(THEIR_CALLSIGN="not-a-list"))
        self.assertEqual(settings["THEIR_CALLSIGN"], ["コールサインを選択"])

    def test_shared_phrase_and_region_choices_remain_in_appconfig(self):
        from morse_sound_generator import appconfig
        from morse_sound_generator import user_settings

        self.assertTrue(appconfig.PHRASE_CATEGORIES)
        self.assertTrue(appconfig.STATE_VALUES)
        self.assertTrue(appconfig.CITY_VALUES)
        self.assertTrue(appconfig.WEATHER_VALUES)
        self.assertTrue(appconfig.TEMPERATURE_VALUES)
        self.assertTrue(appconfig.TEMPERATURE_FEEL_VALUES)
        self.assertTrue(appconfig.WIND_FEEL_VALUES)
        self.assertEqual(appconfig.MY_CALLSIGN, user_settings.MY_CALLSIGN)
        self.assertEqual(appconfig.MY_NAME, user_settings.MY_NAME)

    def test_absent_optional_local_module_uses_defaults(self):
        missing_module = ModuleNotFoundError(
            "No module named 'morse_sound_generator.user_config'",
            name="morse_sound_generator.user_config",
        )
        with mock.patch(
            "morse_sound_generator.user_settings.importlib.import_module",
            side_effect=missing_module,
        ):
            settings = load_user_settings()

        self.assertEqual(settings["MY_STATION"]["verification_status"], "unverified")
        self.assertEqual(settings["MY_CALLSIGN"], "")

    def test_import_error_inside_optional_local_config_is_not_hidden(self):
        broken_dependency = ModuleNotFoundError(
            "No module named 'broken_local_dependency'",
            name="broken_local_dependency",
        )
        with mock.patch(
            "morse_sound_generator.user_settings.importlib.import_module",
            side_effect=broken_dependency,
        ):
            with self.assertRaisesRegex(ModuleNotFoundError, "broken_local_dependency"):
                load_user_settings()


if __name__ == "__main__":
    unittest.main()
