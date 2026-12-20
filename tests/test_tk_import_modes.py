"""Import-mode regression tests for the Tkinter sender entry point."""

import importlib
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "morse_sound_generator"


def audio_dependency_stubs():
    return {
        "numpy": types.ModuleType("numpy"),
        "sounddevice": types.ModuleType("sounddevice"),
    }


class TkMainImportModeTests(unittest.TestCase):
    def test_direct_script_import_resolves_package_and_shared_modules(self):
        module_name = "tk_main_direct_import_test"
        sys.modules.pop(module_name, None)
        search_path = [str(PACKAGE_DIR)] + [
            item for item in sys.path if item not in ("", str(ROOT))
        ]

        with mock.patch.object(sys, "path", search_path):
            with mock.patch.dict(sys.modules, audio_dependency_stubs()):
                spec = importlib.util.spec_from_file_location(
                    module_name, str(PACKAGE_DIR / "tk_main.py")
                )
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                self.assertEqual(
                    module.appconfig.__name__,
                    "morse_sound_generator.appconfig",
                )
                self.assertTrue(callable(module.encode_playback_sequence))
                self.assertIn(str(ROOT), sys.path)

        sys.modules.pop(module_name, None)

    def test_package_module_import_resolves_relative_package_config(self):
        module_name = "morse_sound_generator.tk_main"
        sys.modules.pop(module_name, None)

        with mock.patch.object(
            sys, "path", [str(ROOT)] + [
                item for item in sys.path if item != str(ROOT)
            ]
        ):
            with mock.patch.dict(sys.modules, audio_dependency_stubs()):
                module = importlib.import_module(module_name)

                self.assertEqual(
                    module.appconfig.__name__,
                    "morse_sound_generator.appconfig",
                )
                self.assertTrue(callable(module.encode_playback_sequence))

        sys.modules.pop(module_name, None)


if __name__ == "__main__":
    unittest.main()
