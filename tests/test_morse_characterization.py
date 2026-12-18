"""Characterization tests for the Morse tables in the initial application."""

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_mapping(relative_path, variable_name):
    """Read a literal mapping from source without importing audio/GUI modules."""
    source_path = ROOT / relative_path
    module = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))

    for node in module.body:
        if isinstance(node, ast.Assign):
            if any(
                isinstance(target, ast.Name) and target.id == variable_name
                for target in node.targets
            ):
                value = ast.literal_eval(node.value)
                if not isinstance(value, dict):
                    raise AssertionError(
                        "{} in {} is not a dictionary".format(
                            variable_name, relative_path
                        )
                    )
                return value

    raise AssertionError(
        "{} was not found in {}".format(variable_name, relative_path)
    )


class ExistingMorseTablesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cli = load_mapping(
            "morse_sound_generator/main.py", "morsetab"
        )
        cls.gui = load_mapping(
            "morse_sound_generator/appconfig.py", "MORSE_TAB"
        )
        cls.decoder = load_mapping(
            "morse_decoader/main.py", "MORSE_CODE_DICT"
        )
        cls.legacy_sample = load_mapping(
            "morse_sound_generator/sample.py", "morsetab"
        )

    def test_letters_and_digits_match_across_current_applications(self):
        expected_characters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        for character in expected_characters:
            with self.subTest(character=character):
                self.assertEqual(self.cli[character], self.gui[character])
                self.assertEqual(self.cli[character], self.decoder[character])

    def test_sender_tables_are_identical_for_supported_keys(self):
        self.assertEqual(self.cli, self.gui)

    def test_sender_only_punctuation_is_recorded(self):
        sender_only = (
            set(self.cli)
            - set(self.decoder)
            - set("abcdefghijklmnopqrstuvwxyz")
            - {" "}
        )
        self.assertEqual(sender_only, set("';:_"))

    def test_sender_space_entry_is_a_word_separator_not_punctuation(self):
        self.assertEqual(self.cli[" "], " ")
        self.assertNotIn(" ", self.decoder)

    def test_decoder_only_punctuation_is_recorded(self):
        decoder_only = set(self.decoder) - set(self.cli)
        self.assertEqual(decoder_only, set("=+@"))

    def test_parenthesis_mapping_disagreement_is_recorded(self):
        self.assertEqual(self.cli["("], "-.--.-")
        self.assertEqual(self.cli[")"], "-.--.-")
        self.assertEqual(self.decoder["("], "-.--.")
        self.assertEqual(self.decoder[")"], "-.--.-")

    def test_legacy_sample_is_not_used_as_current_sender_spec(self):
        self.assertEqual(self.legacy_sample["("], "-.--.-")
        self.assertEqual(self.legacy_sample[")"], "-.--.-")
        self.assertIn(" ", self.legacy_sample)
        self.assertNotIn(" ", self.decoder)


class SharedMorseModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import importlib.util
        import sys

        cls.cli = load_mapping("morse_sound_generator/main.py", "morsetab")
        cls.decoder = load_mapping("morse_decoader/main.py", "MORSE_CODE_DICT")

        module_path = ROOT / "morse_common.py"
        spec = importlib.util.spec_from_file_location("morse_common", str(module_path))
        cls.model = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.model
        spec.loader.exec_module(cls.model)

    def test_letters_and_digits_use_sender_receiver_common_mapping(self):
        for character in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
            with self.subTest(character=character):
                self.assertEqual(
                    self.model.MORSE_CODE[character],
                    self.cli[character],
                )
                self.assertEqual(
                    self.model.MORSE_CODE[character],
                    self.decoder[character],
                )

    def test_only_unambiguous_shared_punctuation_is_enabled(self):
        expected = {",", ".", "?", "-", "/"}
        actual = set(self.model.MORSE_CODE) - set(
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        )
        self.assertEqual(actual, expected)
        for character in expected:
            self.assertEqual(
                self.model.MORSE_CODE[character],
                self.cli[character],
            )
            self.assertEqual(
                self.model.MORSE_CODE[character],
                self.decoder[character],
            )

    def test_encode_text_normalizes_case_and_word_boundaries(self):
        self.assertEqual(
            self.model.encode_text("  sos  help\r\nNOW "),
            ["...", "---", "...", " ", "....", ".", ".-..", ".--.", " ", "-.", "---", ".--"],
        )


    def test_encode_playback_sequence_preserves_letter_and_word_boundaries(self):
        self.assertEqual(
            self.model.encode_playback_sequence("SOS HELP"),
            "...\\001---\\001... ....\\001.\\001.-..\\001.--.",
        )

    def test_encode_playback_sequence_rejects_unsupported_text(self):
        with self.assertRaises(self.model.UnsupportedMorseCharacter):
            self.model.encode_playback_sequence("SOS @")

    def test_unsupported_character_reports_original_index(self):
        with self.assertRaises(self.model.UnsupportedMorseCharacter) as caught:
            self.model.encode_text("SOS 🙂")

        self.assertEqual(caught.exception.character, "🙂")
        self.assertEqual(caught.exception.index, 4)

    def test_parentheses_and_sender_receiver_only_symbols_remain_unsupported(self):
        for character in "();:_=+@":
            with self.subTest(character=character):
                with self.assertRaises(self.model.UnsupportedMorseCharacter):
                    self.model.encode_character(character)


    def test_non_ascii_lookalikes_are_not_uppercase_normalized(self):
        for character in ("ſ", "Ａ"):
            with self.subTest(character=character):
                with self.assertRaises(self.model.UnsupportedMorseCharacter):
                    self.model.encode_character(character)


if __name__ == "__main__":
    unittest.main()
