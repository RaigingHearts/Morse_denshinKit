import unittest

from morse_wabun_text import (
    UnsupportedWabunCharacter,
    normalize_wabun_text,
)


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

    def test_table_supported_punctuation_and_spacing_are_preserved(self):
        result = normalize_wabun_text("ー、」 （）")
        self.assertEqual(result.normalized_text, "ー、」 （）")
        self.assertEqual(result.send_tokens, ("ー", "、", "」", " ", "（", "）"))

    def test_legal_double_quote_symbol_is_one_token(self):
        result = normalize_wabun_text("“”")
        self.assertEqual(result.send_tokens, ("“”",))
        self.assertEqual(result.source_spans, ((0, 2),))

    def test_unsupported_symbols_and_fullwidth_space_are_not_nfkc_converted(self):
        for value in ("。", "Ａ", "　"):
            with self.subTest(value=value):
                with self.assertRaises(UnsupportedWabunCharacter):
                    normalize_wabun_text(value)

    def test_standalone_spacing_diacritics_are_table_entries(self):
        result = normalize_wabun_text("゛゜")
        self.assertEqual(result.send_tokens, ("゛", "゜"))

    def test_non_string_input_is_rejected(self):
        with self.assertRaises(TypeError):
            normalize_wabun_text(None)


if __name__ == "__main__":
    unittest.main()
