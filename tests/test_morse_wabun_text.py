import unittest

from morse_catalog import (
    KIND_CHARACTER, NAMESPACE_WABUN, PROFILE_AMATEUR_WABUN,
    PROFILE_AMATEUR_JOINED, PROFILE_AMATEUR_JOINED_EXTENDED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    MorseCatalog, MorseEntry,
)
from morse_wabun_amateur_table import AMATEUR_WABUN_ENTRIES
from morse_wabun_text import (
    AmbiguousWabunCharacter,
    UnsupportedWabunCharacter,
    encode_wabun_playback_sequence,
    encode_wabun_text,
    normalize_wabun_text,
)
from morse_common import AA_PROSIGN, LINE_END_MARKER
from morse_timing import LETTER_SEPARATOR, build_playback_events


class WabunTextNormalizationTests(unittest.TestCase):
    def test_hiragana_is_converted_to_katakana(self):
        result = normalize_wabun_text("あいうえお")
        self.assertEqual(result.original_text, "あいうえお")
        self.assertEqual(result.normalized_text, "アイウエオ")
        self.assertEqual(result.send_tokens, tuple("アイウエオ"))

    def test_small_kana_are_expanded_to_large_kana(self):
        result = normalize_wabun_text("ゃっゎ")
        self.assertEqual(result.normalized_text, "ヤツワ")
        self.assertEqual(result.send_tokens, ("ヤ", "ツ", "ワ"))

    def test_historical_kana_are_preserved_in_katakana_form(self):
        result = normalize_wabun_text("ゐゑ")
        self.assertEqual(result.normalized_text, "ヰヱ")
        self.assertEqual(result.send_tokens, ("ヰ", "ヱ"))

    def test_precomposed_voiced_and_semi_voiced_kana_become_base_plus_mark(self):
        result = normalize_wabun_text("がぱ")
        self.assertEqual(result.normalized_text, "ガパ")
        self.assertEqual(result.send_tokens, ("カ", "゛", "ハ", "゜"))
        self.assertEqual(result.source_spans, ((0, 1), (0, 1), (1, 2), (1, 2)))

    def test_combining_dakuten_is_normalized_and_original_span_is_retained(self):
        result = normalize_wabun_text("か\u3099")
        self.assertEqual(result.normalized_text, "ガ")
        self.assertEqual(result.send_tokens, ("カ", "゛"))
        self.assertEqual(result.source_spans, ((0, 2), (0, 2)))
        self.assertEqual(result.original_text, "か\u3099")

    def test_combining_handakuten_is_normalized(self):
        result = normalize_wabun_text("は\u309a")
        self.assertEqual(result.normalized_text, "パ")
        self.assertEqual(result.send_tokens, ("ハ", "゜"))

    def test_unsupported_precomposed_kana_are_rejected_at_original_position(self):
        for value in ("ゔ", "ゕ", "ゖ"):
            with self.subTest(value=value):
                with self.assertRaises(UnsupportedWabunCharacter) as caught:
                    normalize_wabun_text("カ" + value)
                self.assertEqual(caught.exception.index, 1)

    def test_unsupported_decomposed_vu_is_rejected_with_original_span(self):
        with self.assertRaises(UnsupportedWabunCharacter) as caught:
            normalize_wabun_text("う\u3099")
        self.assertEqual(caught.exception.index, 0)
        self.assertEqual(caught.exception.end_index, 2)

    def test_invalid_combining_mark_combinations_are_not_autocorrected(self):
        for value in ("あ\u3099", "か\u309a", "\u3099あ", "ヷ"):
            with self.subTest(value=value):
                with self.assertRaises(UnsupportedWabunCharacter):
                    normalize_wabun_text(value)

    def test_fullwidth_digits_remain_digits_and_encode_through_number_entries(self):
        result = normalize_wabun_text("０１２３４５６７８９")
        self.assertEqual(result.normalized_text, "０１２３４５６７８９")
        self.assertEqual(result.send_tokens, tuple("０１２３４５６７８９"))
        encoded = encode_wabun_text("０１２３４５６７８９", active_profile="AMATEUR_JOINED")
        self.assertEqual(
            encoded.code_sequence,
            ("-----", ".----", "..---", "...--", "....-", ".....",
             "-....", "--...", "---..", "----."),
        )

    def test_ascii_digits_remain_digits_and_use_the_same_number_codes(self):
        result = normalize_wabun_text("0123456789")
        self.assertEqual(result.normalized_text, "0123456789")
        self.assertEqual(result.send_tokens, tuple("0123456789"))
        encoded = encode_wabun_text("0123456789", active_profile="AMATEUR_JOINED")
        self.assertEqual(encoded.code_sequence, encode_wabun_text("０１２３４５６７８９", active_profile="AMATEUR_JOINED").code_sequence)

    def test_fullwidth_digits_inside_amateur_wabun_parentheses_are_encodable(self):
        encoded = encode_wabun_text("（１２３４５）６７８９０", active_profile="AMATEUR_JOINED")
        self.assertEqual(
            encoded.code_sequence,
            ("-.--.-", ".----", "..---", "...--", "....-", ".....",
             ".-..-.", "-....", "--...", "---..", "----.", "-----"),
        )

    def test_do_and_nj_are_explicit_input_aliases_for_hore(self):
        for alias in ("[DO]", "[NJ]"):
            with self.subTest(alias=alias):
                normalized = normalize_wabun_text(alias)
                self.assertEqual(normalized.original_text, alias)
                self.assertEqual(normalized.normalized_text, "[ホレ]")
                self.assertEqual(normalized.send_tokens, ("[ホレ]",))
                self.assertEqual(
                    encode_wabun_text(alias).code_sequence,
                    ("-..---",),
                )
                self.assertEqual(
                    encode_wabun_playback_sequence(alias),
                    encode_wabun_playback_sequence("[ホレ]"),
                )

    def test_amateur_joined_message_encodes_controls_and_fullwidth_digits_together(self):
        from morse_catalog import PROFILE_AMATEUR_JOINED

        result = encode_wabun_text(
            "[ホレ] （１２３４５）６７８９０ [ラタ]",
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            result.normalized_text,
            "[ホレ] （１２３４５）６７８９０ [ラタ]",
        )
        self.assertEqual(
            result.code_sequence,
            ("-..---", " ", "-.--.-", ".----", "..---", "...--",
             "....-", ".....", ".-..-.", "-....", "--...", "---..",
             "----.", "-----", " ", "...-."),
        )

    def test_fullwidth_digits_do_not_change_unsupported_symbol_handling(self):
        with self.assertRaises(UnsupportedWabunCharacter) as caught:
            normalize_wabun_text("１２３＠")
        self.assertEqual(caught.exception.character, "＠")
        self.assertEqual(caught.exception.index, 3)

    def test_table_supported_punctuation_and_spacing_are_preserved(self):
        result = normalize_wabun_text("ー、」 （）")
        self.assertEqual(result.normalized_text, "ー、」 （）")
        self.assertEqual(result.send_tokens, ("ー", "、", "」", " ", "（", "）"))

    def test_double_quote_pair_is_not_in_the_amateur_wabun_table(self):
        with self.assertRaises(UnsupportedWabunCharacter):
            normalize_wabun_text("“”")

    def test_unsupported_symbols_and_fullwidth_space_are_not_nfkc_converted(self):
        for value in ("＠", "Ａ", "　", "“”"):
            with self.subTest(value=value):
                with self.assertRaises(UnsupportedWabunCharacter):
                    normalize_wabun_text(value)

    def test_standalone_spacing_diacritics_are_table_entries(self):
        result = normalize_wabun_text("゛゜")
        self.assertEqual(result.send_tokens, ("゛", "゜"))

    def test_voiced_kana_encode_as_base_code_then_independent_mark_code(self):
        result = encode_wabun_text("ガパ")
        self.assertEqual(result.normalized_text, "ガパ")
        self.assertEqual(result.code_sequence, (".-..", "..", "-...", "..--."))
        self.assertEqual(result.source_spans, ((0, 1), (0, 1), (1, 2), (1, 2)))

    def test_word_space_is_preserved_as_a_boundary_not_a_character_code(self):
        result = encode_wabun_text("カ ハ")
        self.assertEqual(result.code_sequence, (".-..", " ", "-..."))

    def test_japanese_full_stop_is_supported_in_amateur_wabun_profiles(self):
        profiles = (
            PROFILE_AMATEUR_JOINED,
            PROFILE_AMATEUR_JOINED_EXTENDED,
            PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
        for profile in profiles:
            with self.subTest(profile=profile):
                normalized = normalize_wabun_text("。", active_profile=profile)
                self.assertEqual(normalized.normalized_text, "。")
                self.assertEqual(normalized.send_tokens, ("。",))
                encoded = encode_wabun_text("。", active_profile=profile)
                self.assertEqual(encoded.code_sequence, (".-.-.-",))
                self.assertEqual(
                    encode_wabun_playback_sequence("。", active_profile=profile),
                    ".-.-.-",
                )

        result = encode_wabun_text(
            "[ホレ]カ。[ラタ]", active_profile=PROFILE_AMATEUR_JOINED
        )
        self.assertEqual(
            result.code_sequence, ("-..---", ".-..", ".-.-.-", "...-.")
        )

    def test_amateur_joined_profile_uses_independent_wabun_baseline(self):
        result = encode_wabun_text("ヰヱ", active_profile="AMATEUR_JOINED")
        self.assertEqual(result.code_sequence, (".-..-", ".--.."))

    def test_ambiguous_text_mapping_is_not_resolved_by_candidate_order(self):
        duplicate = MorseEntry(
            "wabun:duplicate:ka", "...", "カ", NAMESPACE_WABUN,
            KIND_CHARACTER, (PROFILE_AMATEUR_WABUN,),
        )
        catalog = MorseCatalog(AMATEUR_WABUN_ENTRIES + (duplicate,))
        with self.assertRaises(AmbiguousWabunCharacter) as caught:
            encode_wabun_text("カ", catalog=catalog)
        self.assertEqual(caught.exception.index, 0)
        self.assertEqual(len(caught.exception.candidates), 2)

    def test_playback_sequence_uses_shared_character_and_word_separators(self):
        result = encode_wabun_playback_sequence("ガ パ")
        self.assertEqual(
            result,
            ".-.." + LETTER_SEPARATOR + ".. -..." + LETTER_SEPARATOR + "..--.",
        )
        events = build_playback_events(result, dot_duration_ms=60)
        self.assertTrue(events)
        self.assertIn(("silence", 180), events)

    def test_playback_sequence_omits_leading_trailing_and_collapses_repeated_spaces(self):
        self.assertEqual(
            encode_wabun_playback_sequence("  カ  ハ  "),
            ".-.. -...",
        )

    def test_line_endings_become_indivisible_aa_tokens_in_both_wabun_profiles(self):
        profiles = (
            PROFILE_AMATEUR_JOINED,
            PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
        )
        expected_sequence = (
            ".-.." + LETTER_SEPARATOR + AA_PROSIGN
            + LETTER_SEPARATOR + "-..."
        )

        for profile in profiles:
            for ending in ("\n", "\r\n", "\r"):
                with self.subTest(profile=profile, ending=repr(ending)):
                    text = "カ" + ending + "ハ"
                    normalized = normalize_wabun_text(text, active_profile=profile)
                    self.assertEqual(normalized.normalized_text, text)
                    self.assertEqual(
                        normalized.send_tokens,
                        ("カ", LINE_END_MARKER, "ハ"),
                    )
                    self.assertEqual(
                        normalized.source_spans,
                        ((0, 1), (1, 1 + len(ending)), (1 + len(ending), 2 + len(ending))),
                    )
                    encoded = encode_wabun_text(text, active_profile=profile)
                    self.assertEqual(
                        encoded.code_sequence,
                        (".-..", LINE_END_MARKER, "-..."),
                    )
                    sequence = encode_wabun_playback_sequence(
                        text, active_profile=profile
                    )
                    self.assertEqual(sequence, expected_sequence)
                    self.assertEqual(
                        build_playback_events(sequence),
                        build_playback_events(expected_sequence),
                    )

    def test_consecutive_line_endings_preserve_blank_lines(self):
        expected = (
            ".-.." + LETTER_SEPARATOR + AA_PROSIGN
            + LETTER_SEPARATOR + AA_PROSIGN
            + LETTER_SEPARATOR + "-..."
        )
        self.assertEqual(
            encode_wabun_playback_sequence("カ\n\nハ"),
            expected,
        )
        self.assertEqual(
            encode_wabun_playback_sequence("カ\r\n\rハ"),
            expected,
        )

    def test_spaces_adjacent_to_line_endings_do_not_add_word_gaps(self):
        expected = (
            ".-.." + LETTER_SEPARATOR + AA_PROSIGN
            + LETTER_SEPARATOR + "-..."
        )
        self.assertEqual(
            encode_wabun_playback_sequence("  カ \n \t ハ  "),
            expected,
        )

    def test_empty_and_trailing_line_endings_keep_their_boundary_semantics(self):
        self.assertEqual(encode_wabun_playback_sequence(""), "")
        self.assertEqual(encode_wabun_playback_sequence("\n"), AA_PROSIGN)
        self.assertEqual(
            encode_wabun_playback_sequence("カ\n"),
            ".-.." + LETTER_SEPARATOR + AA_PROSIGN,
        )

    def test_non_string_input_is_rejected(self):
        with self.assertRaises(TypeError):
            normalize_wabun_text(None)


if __name__ == "__main__":
    unittest.main()
