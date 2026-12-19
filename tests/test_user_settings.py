"""Tests for local personal-settings loading and migration."""

import importlib.util
import os
import unittest
from types import SimpleNamespace

from morse_sound_generator.user_settings import load_user_settings


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_migration_module():
    path = os.path.join(ROOT, "scripts", "migrate_user_settings.py")
    spec = importlib.util.spec_from_file_location("morse_user_settings_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class UserSettingsTests(unittest.TestCase):
    def test_missing_local_config_uses_neutral_defaults(self):
        settings = load_user_settings(config_module=None)
        self.assertEqual(settings["MY_CALLSIGN"], "")
        self.assertEqual(settings["MY_STATE"], "")
        self.assertEqual(settings["MY_CITY"], "")
        self.assertEqual(settings["THEIR_CALLSIGN"], ["コールサインを選択"])

    def test_local_settings_are_loaded_and_callsigns_normalized(self):
        local = SimpleNamespace(
            MY_CALLSIGN="  N0CALL  ",
            MY_STATE=" NIIGATA ",
            MY_CITY=" SADO ",
            THEIR_CALLSIGN=["", "JA0AAA", "JA0BBB", "JA0AAA", "コールサインを選択"],
        )
        settings = load_user_settings(local)
        self.assertEqual(settings["MY_CALLSIGN"], "N0CALL")
        self.assertEqual(settings["MY_STATE"], "NIIGATA")
        self.assertEqual(settings["MY_CITY"], "SADO")
        self.assertEqual(
            settings["THEIR_CALLSIGN"],
            ["コールサインを選択", "JA0AAA", "JA0BBB"],
        )

    def test_invalid_counterpart_list_falls_back_to_prompt(self):
        settings = load_user_settings(SimpleNamespace(THEIR_CALLSIGN="not-a-list"))
        self.assertEqual(settings["THEIR_CALLSIGN"], ["コールサインを選択"])

    def test_shared_phrase_data_remains_in_appconfig(self):
        from morse_sound_generator import appconfig

        self.assertTrue(appconfig.PHRASE_CATEGORIES)
        self.assertTrue(appconfig.STATE_VALUES)
        self.assertTrue(appconfig.CITY_VALUES)
        self.assertEqual(appconfig.MY_CALLSIGN, "")

    def test_migration_extracts_only_literal_personal_settings(self):
        migration = load_migration_module()
        source = '''
MY_CALLSIGN = "N0CALL"
MY_STATE = "NIIGATA"
MY_CITY = "SADO"
THEIR_CALLSIGN = ["コールサインを選択", "JA0AAA"]
PHRASE_CATEGORIES = {"example": {"text": "not copied"}}
'''
        self.assertEqual(
            migration.extract_settings(source),
            {
                "MY_CALLSIGN": "N0CALL",
                "MY_STATE": "NIIGATA",
                "MY_CITY": "SADO",
                "THEIR_CALLSIGN": ["コールサインを選択", "JA0AAA"],
            },
        )

    def test_migration_rejects_non_literal_settings(self):
        migration = load_migration_module()
        source = '''
MY_CALLSIGN = get_secret()
MY_STATE = "NIIGATA"
MY_CITY = "SADO"
THEIR_CALLSIGN = []
'''
        with self.assertRaises((ValueError, TypeError)):
            migration.extract_settings(source)


if __name__ == "__main__":
    unittest.main()
