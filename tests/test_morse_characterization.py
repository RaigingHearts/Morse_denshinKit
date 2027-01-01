"""Characterization tests for the current shared Morse model and catalog."""

import ast
import importlib.util
import sys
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

def load_decoder_module():
    """Load the receiver's effective mapping without importing GUI/audio code."""
    module_path = ROOT / "morse_decoder_codes.py"
    spec = importlib.util.spec_from_file_location(
        "morse_decoder_codes_for_tests", str(module_path)
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_decoder_mapping():
    return load_decoder_module().MORSE_CODE_DICT


class ExistingMorseTablesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gui = load_mapping(
            "morse_sound_generator/appconfig.py", "MORSE_TAB"
        )
        from morse_common import encode_character
        cls.cli = {
            character: (
                " " if character == " " else encode_character(character)
            )
            for character in cls.gui
        }
        cls.decoder = load_decoder_mapping()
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
        self.assertEqual(sender_only, set("+\"“”’"))

    def test_sender_space_entry_is_a_word_separator_not_punctuation(self):
        self.assertEqual(self.cli[" "], " ")
        self.assertNotIn(" ", self.decoder)

    def test_receiver_only_extensions_are_recorded(self):
        decoder_only = set(self.decoder) - set(self.cli)
        self.assertEqual(
            decoder_only, {"=", "“”", "accented e（アクセント付きe）"}
        )

    def test_parenthesis_sender_tables_match_itu_receiver_assignments(self):
        for table in (self.cli, self.gui):
            self.assertEqual(table["("], "-.--.")
            self.assertEqual(table[")"], "-.--.-")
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

        MORSE_TAB = load_mapping(
            "morse_sound_generator/appconfig.py", "MORSE_TAB"
        )
        from morse_common import encode_character
        cls.cli = {
            character: (
                " " if character == " " else encode_character(character)
            )
            for character in MORSE_TAB
        }
        cls.decoder = load_decoder_mapping()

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

    def test_receiver_uses_shared_model_and_explicit_legacy_extensions(self):
        decoder_module = load_decoder_module()
        shared = self.model.MORSE_CODE
        extensions = decoder_module.RECEIVER_ONLY_MAPPINGS

        self.assertEqual(
            {character: self.decoder[character] for character in shared},
            shared,
        )
        self.assertEqual(
            extensions,
            {
                "(": "-.--.",
                ")": "-.--.-",
                ":": "---...",
                "'": ".----.",
                ";": "-.-.-.",
                "_": "..--.-",
                "=": "-...-",
                "@": ".--.-.",
                "“”": ".-..-.",
            },
        )
        self.assertEqual(
            set(self.decoder),
            set(shared) | set(extensions) | {"accented e（アクセント付きe）"},
        )

        # The receiver catalog is candidate-based: shared physical codes are
        # retained as multiple interpretations instead of being forced into
        # a one-to-one reverse dictionary.
        from morse_decoder_catalog import build_receiver_catalog
        catalog = build_receiver_catalog()
        duplicate_codes = {
            entry.code for entry in catalog.entries
            if len(catalog.candidates_for(entry.code)) > 1
        }
        self.assertTrue(duplicate_codes)
        for code in duplicate_codes:
            self.assertGreater(len(catalog.candidates_for(code)), 1)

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
            self.model.encode_text("  sos  help  \r\nNOW "),
            [
                "...", "---", "...", " ", "....", ".", ".-..", ".--.",
                self.model.LINE_END_MARKER, "-.", "---", ".--",
            ],
        )

    def test_lf_crlf_and_cr_are_each_preserved_as_one_aa_token(self):
        self.assertEqual(
            self.model.encode_text("A\nB\r\nC\rD"),
            [
                ".-", self.model.LINE_END_MARKER, "-...",
                self.model.LINE_END_MARKER, "-.-.",
                self.model.LINE_END_MARKER, "-..",
            ],
        )

    def test_line_end_marker_is_two_spaces_followed_by_aa_token(self):
        self.assertEqual(
            self.model.LINE_END_MARKER,
            "  " + self.model.AA_PROSIGN,
        )

    def test_leading_and_trailing_line_endings_are_preserved(self):
        self.assertEqual(
            self.model.encode_text("\nA\n"),
            [
                self.model.LINE_END_MARKER,
                ".-",
                self.model.LINE_END_MARKER,
            ],
        )

    def test_consecutive_line_endings_preserve_blank_lines(self):
        self.assertEqual(
            self.model.encode_text("A\n\nB"),
            [".-", self.model.LINE_END_MARKER, self.model.LINE_END_MARKER, "-..."],
        )

    def test_spaces_adjacent_to_line_endings_do_not_add_word_gaps(self):
        self.assertEqual(
            self.model.encode_text("A  \n  B"),
            [".-", self.model.LINE_END_MARKER, "-..."],
        )


    def test_encode_playback_sequence_maps_line_ending_to_one_aa_token(self):
        self.assertEqual(
            self.model.encode_playback_sequence("A\nB"),
            ".-" + "\001" + self.model.AA_PROSIGN + "\001" + "-...",
        )

    def test_encode_playback_sequence_keeps_consecutive_line_endings(self):
        self.assertEqual(
            self.model.encode_playback_sequence("A\n\nB"),
            ".-" + "\001" + self.model.AA_PROSIGN
            + "\001" + self.model.AA_PROSIGN + "\001" + "-...",
        )

    def test_encode_playback_sequence_preserves_letter_and_word_boundaries(self):
        self.assertEqual(
            self.model.encode_playback_sequence("SOS HELP"),
            "...\001---\001... ....\001.\001.-..\001.--.",
        )

    def test_equals_and_bt_token_share_one_physical_code(self):
        self.assertEqual(self.model.encode_character("="), "-...-")
        self.assertEqual(self.model.encode_text("[BT]"), ["-...-"])
        self.assertEqual(
            self.model.encode_playback_sequence("="),
            self.model.encode_playback_sequence("[BT]"),
        )
        self.assertEqual(self.model.encode_text("BT"), ["-...", "-"])
        self.assertNotEqual(
            self.model.encode_playback_sequence("[BT]"),
            self.model.encode_playback_sequence("BT"),
        )

    def test_explicit_control_tokens_encode_with_their_boundaries(self):
        self.assertEqual(self.model.encode_text("[K]"), ["-.-"])
        self.assertEqual(self.model.encode_text("[AR]"), [".-.-."])
        self.assertEqual(self.model.encode_text("[HH]"), ["........"])
        self.assertEqual(self.model.encode_text("[BK]"), ["-...-.-"])
        self.assertEqual(self.model.encode_text("[KN]"), ["-.--."])
        self.assertEqual(self.model.encode_text("[CL]"), ["-.-..-.."])
        self.assertEqual(self.model.encode_text("[SN]"), ["...-."])
        self.assertEqual(self.model.encode_text("[VE]"), ["...-."])
        self.assertEqual(self.model.encode_text("[INT]"), ["..-.-"])
        self.assertEqual(self.model.encode_text("[SOS]"), ["...---..."])
        self.assertEqual(self.model.encode_text("[AA_ALL_AFTER]"), [".-.-"])
        self.assertEqual(
            self.model.encode_playback_sequence("[AA_ALL_AFTER]"),
            ".-.-",
        )
        self.assertNotEqual(
            self.model.encode_playback_sequence("[AA_ALL_AFTER]"),
            self.model.encode_playback_sequence("[AA]"),
        )
        self.assertNotEqual(
            self.model.encode_playback_sequence("[SOS]"),
            self.model.encode_playback_sequence("SOS"),
        )
        self.assertEqual(self.model.encode_text("[VA]"), ["...-.-"])
        self.assertEqual(self.model.encode_text("[KA]"), ["-.-.-"])
        self.assertEqual(self.model.encode_character("+"), ".-.-.")
        self.assertEqual(
            self.model.encode_playback_sequence("+"),
            self.model.encode_playback_sequence("[AR]"),
        )
        self.assertEqual(
            self.model.encode_playback_sequence("[VA]"),
            self.model.encode_playback_sequence("[SK]"),
        )
        self.assertEqual(
            self.model.encode_playback_sequence("[KA]"),
            self.model.encode_playback_sequence("[CT]"),
        )
        self.assertEqual(
            self.model.encode_playback_sequence("[SN]"),
            self.model.encode_playback_sequence("[VE]"),
        )
        self.assertNotEqual(
            self.model.encode_playback_sequence("[KN]"),
            self.model.encode_playback_sequence("KN"),
        )
        self.assertNotEqual(
            self.model.encode_playback_sequence("[SN]"),
            self.model.encode_playback_sequence("SN"),
        )
        self.assertNotEqual(
            self.model.encode_playback_sequence("[VE]"),
            self.model.encode_playback_sequence("VE"),
        )
        self.assertNotEqual(
            self.model.encode_playback_sequence("[CL]"),
            self.model.encode_playback_sequence("CL"),
        )
        self.assertNotEqual(
            self.model.encode_playback_sequence("[BK]"),
            self.model.encode_playback_sequence("BK"),
        )

    def test_explicit_aa_token_matches_source_line_break(self):
        self.assertEqual(
            self.model.encode_text("A[AA]B"),
            [".-", self.model.LINE_END_MARKER, "-..."],
        )
        self.assertEqual(
            self.model.encode_playback_sequence("A[AA]B"),
            self.model.encode_playback_sequence("A\nB"),
        )

    def test_unknown_bracketed_control_token_is_rejected(self):
        with self.assertRaises(self.model.UnsupportedMorseCharacter):
            self.model.encode_playback_sequence("[UNKNOWN]")

    def test_encode_playback_sequence_rejects_unsupported_text(self):
        with self.assertRaises(self.model.UnsupportedMorseCharacter):
            self.model.encode_playback_sequence("SOS !")

    def test_unsupported_character_reports_original_index(self):
        with self.assertRaises(self.model.UnsupportedMorseCharacter) as caught:
            self.model.encode_text("SOS 🙂")

        self.assertEqual(caught.exception.character, "🙂")
        self.assertEqual(caught.exception.index, 4)

    def test_international_parentheses_use_distinct_itu_codes(self):
        self.assertEqual(self.model.encode_character("("), "-.--.")
        self.assertEqual(self.model.encode_character(")"), "-.--.-")
        self.assertEqual(
            self.model.encode_playback_sequence("(A)"),
            "-.--.\001.-\001-.--.-",
        )

    def test_itu_punctuation_and_legacy_extensions_are_sendable(self):
        expected = {
            ":": "---...",
            "'": ".----.",
            "’": ".----.",
            '"': ".-..-.",
            "“": ".-..-.",
            "”": ".-..-.",
            "@": ".--.-.",
            ";": "-.-.-.",
            "_": "..--.-",
        }
        for character, code in expected.items():
            with self.subTest(character=character):
                self.assertEqual(self.model.encode_character(character), code)

    def test_unimplemented_punctuation_is_not_silently_normalized(self):
        for character in ("!", "&", "$"):
            with self.subTest(character=character):
                with self.assertRaises(self.model.UnsupportedMorseCharacter):
                    self.model.encode_character(character)


    def test_non_ascii_lookalikes_are_not_uppercase_normalized(self):
        for character in ("ſ", "Ａ"):
            with self.subTest(character=character):
                with self.assertRaises(self.model.UnsupportedMorseCharacter):
                    self.model.encode_character(character)


    def test_legacy_sender_extension_table_matches_shared_encoder(self):
        characters = (
            "(", ")", "+", ":", "'", "’", '"', "“", "”", "@", ";", "_",
        )
        for character in characters:
            with self.subTest(character=character):
                self.assertEqual(
                    self.cli[character],
                    self.model.encode_character(character),
                )


class TkinterPlaybackThreadSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source_path = ROOT / "morse_sound_generator" / "tk_main.py"
        cls.module = ast.parse(
            source_path.read_text(encoding="utf-8"), filename=str(source_path)
        )
        app_class = next(
            node for node in cls.module.body
            if isinstance(node, ast.ClassDef) and node.name == "MorseTelegraphApp"
        )
        cls.methods = {
            node.name: node for node in app_class.body
            if isinstance(node, ast.FunctionDef)
        }

    def test_playback_worker_does_not_access_tk_widgets_or_schedule_callbacks(self):
        worker = self.methods["_play_morse_in_thread"]
        accessed_attributes = {
            node.attr for node in ast.walk(worker)
            if isinstance(node, ast.Attribute)
        }
        self.assertNotIn("text_area", accessed_attributes)
        self.assertNotIn("master", accessed_attributes)
        self.assertNotIn("after", accessed_attributes)
        self.assertNotIn("showerror", accessed_attributes)
        self.assertIn("_playback_results", accessed_attributes)

    def test_result_polling_and_window_close_are_main_thread_methods(self):
        poller = self.methods["_poll_playback_results"]
        closer = self.methods["_on_close"]
        poller_attributes = {
            node.attr for node in ast.walk(poller)
            if isinstance(node, ast.Attribute)
        }
        close_attributes = {
            node.attr for node in ast.walk(closer)
            if isinstance(node, ast.Attribute)
        }
        self.assertIn("get_nowait", poller_attributes)
        self.assertIn("text_area", poller_attributes)
        self.assertIn("destroy", poller_attributes)
        self.assertIn("is_alive", close_attributes)
        self.assertIn("destroy", close_attributes)

    def test_playback_disables_text_area_and_registers_close_handler(self):
        source = "\n".join(
            ast.get_source_segment(
                (ROOT / "morse_sound_generator" / "tk_main.py").read_text(encoding="utf-8"),
                node,
            ) or ""
            for node in self.module.body
        )
        self.assertIn("self.text_area.config(state=tk.DISABLED)", source)
        self.assertIn("self.master.protocol(\"WM_DELETE_WINDOW\", self._on_close)", source)


if __name__ == "__main__":
    unittest.main()
