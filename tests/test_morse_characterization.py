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


if __name__ == "__main__":
    unittest.main()
