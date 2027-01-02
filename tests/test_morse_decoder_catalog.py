import unittest

from morse_catalog import (
    NAMESPACE_INTERNATIONAL_EXTENSION,
    NAMESPACE_APPLICATION_CONTROL,
    NAMESPACE_DISTRESS_SIGNAL,
    NAMESPACE_HISTORICAL_SIGNAL,
    NAMESPACE_PROSIGN,
    NAMESPACE_PROCEDURAL_SIGNAL,
    NAMESPACE_INTERNATIONAL,
    NAMESPACE_AMATEUR_NUMERIC,
    NAMESPACE_WABUN,
    NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    PROFILE_AMATEUR_JOINED_EXTENDED,
    STATUS_AMBIGUOUS,
    STATUS_CONFIRMED,
    TRANSMISSION_FORM_CONTINUOUS,
    TRANSMISSION_FORM_SINGLE_CHARACTER,
)
from morse_common import encode_playback_sequence, encode_text
from morse_decoder_codes import (
    PROSIGN_ALIASES,
    PROSIGN_CODE_DICT,
    PROCEDURAL_SIGNAL_ALIASES,
    PROCEDURAL_SIGNAL_CODE_DICT,
    INTERNATIONAL_EXTENSION_ALIASES,
    INTERNATIONAL_RECEIVE_ONLY_MAPPINGS,
    HISTORICAL_SIGNAL_CODE_DICT,
    INTERNATIONAL_ALIASES,
)
from morse_decoder_catalog import (
    INTERNATIONAL_RECEIVE_NAMESPACES,
    AMATEUR_WABUN_RECEIVE_NAMESPACES,
    build_receiver_catalog,
    INTERNATIONAL_EXTENSION_MAPPINGS,
)


class ReceiverCatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = build_receiver_catalog()

    def test_ordinary_digits_are_single_semantic_candidates_in_both_text_spaces(self):
        digits = (
            ("0", "-----"), ("1", ".----"), ("2", "..---"),
            ("3", "...--"), ("4", "....-"), ("5", "....."),
            ("6", "-...."), ("7", "--..."), ("8", "---.."),
            ("9", "----."),
        )
        for value, code in digits:
            for profile in (None, PROFILE_AMATEUR_JOINED):
                with self.subTest(value=value, profile=profile):
                    result = self.catalog.resolve(
                        code,
                        active_namespaces=(NAMESPACE_AMATEUR_NUMERIC,),
                        active_profile=profile,
                    )
                    self.assertEqual(result.status, STATUS_CONFIRMED)
                    self.assertEqual(len(result.filtered_candidates), 1)
                    entry = result.filtered_candidates[0]
                    self.assertEqual(entry.value, value)
                    self.assertTrue(entry.source_refs)
                    self.assertFalse(any(
                        character in "０１２３４５６７８９"
                        for character in entry.value
                    ))

    def test_wabun_abbreviated_digits_are_single_ascii_catalog_entries(self):
        digits = (
            ("0", "-"), ("1", ".-"), ("2", "..-"), ("3", "...-"),
            ("4", "....-"), ("5", "....."), ("6", "-...."),
            ("7", "-..."), ("8", "-.."), ("9", "-."),
        )
        for value, code in digits:
            with self.subTest(value=value):
                result = self.catalog.resolve(
                    code,
                    active_namespaces=(NAMESPACE_WABUN_ABBREVIATED_NUMERIC,),
                    active_profile=PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
                )
                self.assertEqual(result.status, STATUS_CONFIRMED)
                self.assertEqual(len(result.filtered_candidates), 1)
                entry = result.filtered_candidates[0]
                self.assertEqual(entry.value, value)
                self.assertTrue(entry.source_refs)

    def test_international_extension_punctuation_has_source_provenance(self):
        for value, code in INTERNATIONAL_EXTENSION_MAPPINGS.items():
            with self.subTest(value=value):
                candidates = self.catalog.resolve(code).original_candidates
                entry = next(
                    item for item in candidates
                    if item.namespace == NAMESPACE_INTERNATIONAL_EXTENSION
                    and item.value == value
                )
                self.assertTrue(entry.source_refs)
                self.assertTrue(any(
                    ref.verification_status == "confirmed"
                    for ref in entry.source_refs
                ))
                if value in (";", "_"):
                    expected_sources = {"HARCMT_MORSE_CODE_CHART_REV4", "K3WWP_MORSE_CODE_PUNCTUATION"}
                    actual_sources = {ref.source_id for ref in entry.source_refs}
                    if value == ";":
                        self.assertTrue(expected_sources.issubset(actual_sources))
                    else:
                        self.assertIn("K3WWP_MORSE_CODE_PUNCTUATION", actual_sources)
                    self.assertEqual(
                        entry.standardization_status,
                        "UNSPECIFIED",
                    )
                else:
                    self.assertTrue(any(
                        ref.source_id == "ITU_R_M1677_1"
                        and ref.verification_status == "confirmed"
                        for ref in entry.source_refs
                    ))

    def test_itu_colon_and_apostrophe_are_decodable_with_source_provenance(self):
        for value, code in ((":", "---..."), ("'", ".----.")):
            with self.subTest(value=value):
                result = self.catalog.resolve(
                    code, active_namespaces=(NAMESPACE_INTERNATIONAL_EXTENSION,)
                )
                entry = next(
                    item for item in result.filtered_candidates
                    if item.value == value
                    and item.namespace == NAMESPACE_INTERNATIONAL_EXTENSION
                )
                self.assertEqual(entry.code, code)
                self.assertEqual(encode_playback_sequence(value), code)
                self.assertEqual(entry.standardization_status, "ITU_SIGNAL_LISTED")
                self.assertTrue(any(
                    ref.source_id == "ITU_R_M1677_1"
                    and ref.verification_status == "confirmed"
                    for ref in entry.source_refs
                ))
        apostrophe = next(
            item for item in self.catalog.resolve(
                ".----.", active_namespaces=(NAMESPACE_INTERNATIONAL_EXTENSION,)
            ).filtered_candidates
            if item.value == "'"
        )
        self.assertIn("’", apostrophe.aliases)

    def test_legacy_semicolon_and_underscore_are_decodable_as_nonstandard_extensions(self):
        for value, code in ((";", "-.-.-."), ("_", "..--.-")):
            with self.subTest(value=value):
                result = self.catalog.resolve(
                    code, active_namespaces=(NAMESPACE_INTERNATIONAL_EXTENSION,)
                )
                entry = next(
                    item for item in result.filtered_candidates
                    if item.value == value
                )
                self.assertEqual(entry.code, code)
                self.assertEqual(encode_playback_sequence(value), code)
                self.assertEqual(
                    entry.standardization_status,
                    "UNSPECIFIED",
                )
                self.assertTrue(entry.source_refs)

    def test_itu_accented_e_is_receive_only_and_collides_with_wabun_to(self):
        result = self.catalog.resolve("..-..")
        candidates = {
            (entry.value, entry.namespace): entry
            for entry in result.original_candidates
        }
        self.assertIn(
            ("accented e（アクセント付きe）", NAMESPACE_INTERNATIONAL),
            candidates,
        )
        self.assertIn(("ト", NAMESPACE_WABUN), candidates)
        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        wabun = self.catalog.resolve(
            "..-..",
            active_namespaces=AMATEUR_WABUN_RECEIVE_NAMESPACES,
            active_profile=PROFILE_AMATEUR_JOINED,
        )
        self.assertEqual(
            tuple(entry.value for entry in wabun.filtered_candidates),
            ("ト",),
        )
        self.assertEqual(
            {entry.value for entry in wabun.original_candidates},
            {"ト", "accented e（アクセント付きe）"},
        )
        accented_e = candidates[
            ("accented e（アクセント付きe）", NAMESPACE_INTERNATIONAL)
        ]
        self.assertEqual(accented_e.entry_id, "international-receiver-only:accented e（アクセント付きe）")
        self.assertEqual(accented_e.code, "..-..")
        self.assertEqual(accented_e.standardization_status, "ITU_SIGNAL_LISTED")
        self.assertEqual(
            tuple(ref.source_id for ref in accented_e.source_refs),
            ("ITU_R_M1677_1",),
        )
        international = self.catalog.resolve(
            "..-..", active_namespaces=(NAMESPACE_INTERNATIONAL,)
        )
        self.assertEqual(
            tuple(entry.value for entry in international.filtered_candidates),
            ("accented e（アクセント付きe）",),
        )
        self.assertNotIn("accented e（アクセント付きe）", __import__("morse_common").MORSE_CODE)

    def test_multiplication_sign_is_normalized_to_x_only_on_sender_input(self):
        self.assertEqual(encode_text("×"), ["-..-"])
        self.assertEqual(
            encode_playback_sequence("×X"),
            "-..-" + "\x01" + "-..-",
        )
        self.assertNotIn("×", __import__("morse_common").MORSE_CODE)
        self.assertNotIn("×", INTERNATIONAL_RECEIVE_ONLY_MAPPINGS)
        result = self.catalog.resolve("-..-")
        self.assertNotIn(
            "×", {entry.value for entry in result.original_candidates}
        )

    def test_wabun_ru_and_itu_left_parenthesis_collision_is_not_collapsed(self):
        result = self.catalog.resolve(
            "-.--.",
            active_namespaces=(
                NAMESPACE_WABUN,
                NAMESPACE_INTERNATIONAL_EXTENSION,
            ),
            active_profile=PROFILE_AMATEUR_JOINED,
        )

        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        self.assertEqual(
            {(entry.value, entry.namespace) for entry in result.filtered_candidates},
            {("ル", NAMESPACE_WABUN), ("(", NAMESPACE_INTERNATIONAL_EXTENSION)},
        )
        candidates = {entry.value: entry for entry in result.filtered_candidates}
        self.assertEqual(
            {ref.source_id for ref in candidates["ル"].source_refs},
            {"A1_CLUB_JAP_WABUN_TABLE"},
        )
        self.assertEqual(
            {ref.source_id for ref in candidates["("].source_refs},
            {"ITU_R_M1677_1"},
        )

    def test_wabun_opening_parenthesis_and_itu_right_parenthesis_collision_is_not_collapsed(self):
        result = self.catalog.resolve(
            "-.--.-",
            active_namespaces=(
                NAMESPACE_WABUN,
                NAMESPACE_INTERNATIONAL_EXTENSION,
            ),
            active_profile=PROFILE_AMATEUR_JOINED,
        )

        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        self.assertEqual(
            {(entry.value, entry.namespace) for entry in result.filtered_candidates},
            {("（", NAMESPACE_WABUN), (")", NAMESPACE_INTERNATIONAL_EXTENSION)},
        )
        candidates = {entry.value: entry for entry in result.filtered_candidates}
        self.assertEqual(
            {ref.source_id for ref in candidates["（"].source_refs},
            {"A1_CLUB_JAP_WABUN_TABLE"},
        )
        self.assertEqual(
            {ref.source_id for ref in candidates[")"].source_refs},
            {"ITU_R_M1677_1"},
        )

    def test_wabun_closing_parenthesis_and_itu_quotation_marks_collision_is_not_collapsed(self):
        result = self.catalog.resolve(
            ".-..-.",
            active_namespaces=(
                NAMESPACE_WABUN,
                NAMESPACE_INTERNATIONAL_EXTENSION,
            ),
            active_profile=PROFILE_AMATEUR_JOINED,
        )

        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        candidates = {
            entry.value: entry for entry in result.filtered_candidates
        }
        self.assertEqual(set(candidates), {"）", "“”"})
        self.assertEqual(
            {ref.source_id for ref in candidates["）"].source_refs},
            {"A1_CLUB_JAP_WABUN_TABLE"},
        )
        quote = candidates["“”"]
        self.assertEqual(quote.namespace, NAMESPACE_INTERNATIONAL_EXTENSION)
        self.assertEqual(len(quote.source_refs), 1)
        self.assertEqual(quote.source_refs[0].source_id, "ITU_R_M1677_1")
        self.assertIn("1.1.3", quote.source_refs[0].table)

    def test_international_mode_filters_wabun_but_keeps_original_candidates(self):
        result = self.catalog.resolve(
            "-.--.",
            active_namespaces=(NAMESPACE_INTERNATIONAL_EXTENSION,),
        )

        self.assertEqual(result.status, STATUS_CONFIRMED)
        self.assertEqual(
            {entry.value for entry in result.original_candidates},
            {"(", "ル", "KN（連続送信：指定局のみ応答）"},
        )
        self.assertEqual(
            tuple(entry.value for entry in result.filtered_candidates),
            ("(",),
        )

    def test_international_mode_keeps_itu_quotation_marks(self):
        result = self.catalog.resolve(
            ".-..-.",
            active_namespaces=(NAMESPACE_INTERNATIONAL_EXTENSION,),
        )

        self.assertEqual(result.status, STATUS_CONFIRMED)
        self.assertEqual(
            {entry.value for entry in result.original_candidates},
            {"）", "“”"},
        )
        self.assertEqual(
            {entry.value for entry in result.filtered_candidates},
            {"“”"},
        )
        quote = next(
            entry for entry in result.filtered_candidates if entry.value == "“”"
        )
        self.assertIn('"', quote.aliases)

    def test_k_is_one_character_with_contextual_invitation_to_transmit_use(self):
        self.assertIn(NAMESPACE_PROCEDURAL_SIGNAL, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertIn(NAMESPACE_PROCEDURAL_SIGNAL, AMATEUR_WABUN_RECEIVE_NAMESPACES)
        self.assertNotIn("K", PROCEDURAL_SIGNAL_CODE_DICT)
        result = self.catalog.resolve(
            "-.-",
            active_namespaces=(NAMESPACE_INTERNATIONAL, NAMESPACE_PROCEDURAL_SIGNAL),
        )
        self.assertEqual(result.status, STATUS_CONFIRMED)
        self.assertEqual(len(result.filtered_candidates), 1)
        entry = result.filtered_candidates[0]
        self.assertEqual(entry.entry_id, "international:K")
        self.assertEqual(entry.value, "K")
        self.assertEqual(entry.namespace, NAMESPACE_INTERNATIONAL)
        self.assertEqual(entry.transmission_form, TRANSMISSION_FORM_SINGLE_CHARACTER)
        self.assertEqual(len(entry.source_refs), 2)
        self.assertEqual(
            {ref.source_id for ref in entry.source_refs},
            {"IARU_R1_EOP_2026_4TH_EDITION", "ITU_R_M1677_1"},
        )

    def test_ar_plus_is_an_alias_not_a_competing_candidate(self):
        result = self.catalog.resolve(
            ".-.-.",
            active_namespaces=(NAMESPACE_INTERNATIONAL_EXTENSION, NAMESPACE_PROSIGN),
        )
        self.assertEqual(result.status, STATUS_CONFIRMED)
        self.assertEqual(len(result.filtered_candidates), 1)
        ar = result.filtered_candidates[0]
        self.assertEqual(ar.entry_id, "prosign:AR")
        self.assertEqual(ar.value, "[AR]（メッセージ終了）")
        self.assertEqual(ar.aliases, ("+",))
        self.assertEqual(PROSIGN_ALIASES["AR"], ("+",))
        self.assertNotIn("+", INTERNATIONAL_EXTENSION_MAPPINGS)
        self.assertEqual(len(ar.source_refs), 2)
        self.assertEqual(
            {ref.source_id for ref in ar.source_refs},
            {"IARU_R1_EOP_2026_4TH_EDITION", "ITU_R_M1677_1"},
        )

    def test_transmission_form_is_independent_of_signal_namespace(self):
        expected = {
            "K": (NAMESPACE_INTERNATIONAL, TRANSMISSION_FORM_SINGLE_CHARACTER),
            "AS": (NAMESPACE_PROCEDURAL_SIGNAL, TRANSMISSION_FORM_CONTINUOUS),
            "CT": (NAMESPACE_PROCEDURAL_SIGNAL, TRANSMISSION_FORM_CONTINUOUS),
            "BK": (NAMESPACE_PROSIGN, TRANSMISSION_FORM_CONTINUOUS),
            "KN": (NAMESPACE_PROSIGN, TRANSMISSION_FORM_CONTINUOUS),
            "CL": (NAMESPACE_PROSIGN, TRANSMISSION_FORM_CONTINUOUS),
            "UNDERSTOOD": (NAMESPACE_PROSIGN, TRANSMISSION_FORM_CONTINUOUS),
            "AA_ALL_AFTER": (NAMESPACE_PROSIGN, TRANSMISSION_FORM_CONTINUOUS),
            "INT": (NAMESPACE_PROSIGN, TRANSMISSION_FORM_CONTINUOUS),
        }
        for signal, (namespace, form) in expected.items():
            with self.subTest(signal=signal):
                entry_id = (
                    "international:" + signal
                    if namespace == NAMESPACE_INTERNATIONAL
                    else (
                        "procedural-signal:" + signal
                        if namespace == NAMESPACE_PROCEDURAL_SIGNAL
                        else "prosign:" + signal
                    )
                )
                entry = next(
                    entry for entry in self.catalog.entries
                    if entry.entry_id == entry_id
                )
                self.assertEqual(entry.namespace, namespace)
                self.assertEqual(entry.transmission_form, form)

        for value in ("[ホレ]", "[ラタ]"):
            entry = next(entry for entry in self.catalog.entries if entry.value == value)
            self.assertEqual(entry.transmission_form, TRANSMISSION_FORM_CONTINUOUS)

    def test_kn_is_a_continuous_prosign_with_separate_regulatory_status(self):
        result = self.catalog.resolve("-.--.")
        kn = next(entry for entry in result.original_candidates if entry.entry_id == "prosign:KN")
        self.assertEqual(kn.code, "-.--.")
        self.assertEqual(kn.standardization_status, "NOT_STANDARDIZED_BY_REGULATORS")
        self.assertEqual(
            {(entry.value, entry.namespace) for entry in result.original_candidates},
            {
                ("(", NAMESPACE_INTERNATIONAL_EXTENSION),
                ("ル", NAMESPACE_WABUN),
                ("KN（連続送信：指定局のみ応答）", NAMESPACE_PROSIGN),
            },
        )
        self.assertEqual(encode_playback_sequence("KN"), "-.-" + "\x01" + "-.")
        self.assertEqual(encode_playback_sequence("[KN]"), "-.--.")
        self.assertNotEqual(encode_playback_sequence("[KN]"), encode_playback_sequence("KN"))

    def test_cl_continuous_prosign_is_separate_from_spaced_abbreviation(self):
        result = self.catalog.resolve("-.-..-..", active_namespaces=(NAMESPACE_PROSIGN,))
        cl = next(entry for entry in result.filtered_candidates if entry.entry_id == "prosign:CL")
        self.assertEqual(cl.standardization_status, "SOURCE_DEPENDENT_OPERATING_PRACTICE")
        self.assertEqual(cl.code, "-.-..-..")
        self.assertEqual(encode_playback_sequence("CL"), "-.-." + "\x01" + ".-..")
        self.assertEqual(encode_playback_sequence("[CL]"), "-.-..-..")
        self.assertNotEqual(encode_playback_sequence("[CL]"), encode_playback_sequence("CL"))
        source_ids = {ref.source_id for ref in cl.source_refs}
        self.assertIn("IARU_R1_EOP_2010_3RD_EDITION", source_ids)
        self.assertIn("KB6NU_CW_GEEK_PROSIGNS", source_ids)
        self.assertIn("IRA_2014_VA14_C3_40", source_ids)
        self.assertIn("IARU_R1_EOP_2026_4TH_EDITION", source_ids)

    def test_understood_sn_ve_is_a_prosign_candidate_separate_from_wabun_rata(self):
        result = self.catalog.resolve("...-.")
        understood = next(entry for entry in result.original_candidates if entry.entry_id == "prosign:UNDERSTOOD")
        rata = next(entry for entry in result.original_candidates if entry.value == "[ラタ]")
        self.assertEqual(understood.aliases, ("SN", "VE"))
        self.assertEqual(understood.standardization_status, "ITU_SIGNAL_LISTED")
        self.assertNotEqual(understood.entry_id, rata.entry_id)
        self.assertEqual(result.status, STATUS_AMBIGUOUS)
        self.assertEqual(PROSIGN_ALIASES["UNDERSTOOD"], ("SN", "VE"))
        self.assertEqual(encode_playback_sequence("SN"), "..." + "\x01" + "-.")
        self.assertEqual(encode_playback_sequence("[SN]"), "...-.")
        self.assertEqual(encode_playback_sequence("[VE]"), "...-.")
        self.assertNotEqual(encode_playback_sequence("[SN]"), encode_playback_sequence("SN"))
        self.assertNotEqual(encode_playback_sequence("[VE]"), encode_playback_sequence("VE"))

    def test_va_and_ka_are_not_duplicate_candidates(self):
        sk = next(entry for entry in self.catalog.candidates_for("...-.-") if entry.entry_id == "prosign:SK")
        ct = next(entry for entry in self.catalog.candidates_for("-.-.-") if entry.entry_id == "procedural-signal:CT")
        self.assertEqual(sk.aliases, ("VA",))
        self.assertEqual(ct.aliases, ("KA",))
        self.assertEqual(PROSIGN_ALIASES["SK"], ("VA",))
        self.assertEqual(PROCEDURAL_SIGNAL_ALIASES["CT"], ("KA",))
        self.assertEqual(
            sum(1 for entry in self.catalog.candidates_for("...-.-") if entry.value == "VA"),
            0,
        )
        self.assertEqual(
            sum(1 for entry in self.catalog.candidates_for("-.-.-") if entry.value == "KA"),
            0,
        )

    def test_bk_standardization_status_does_not_remove_existing_prosign_candidate(self):
        bk = next(entry for entry in self.catalog.candidates_for("-...-.-") if entry.entry_id == "prosign:BK")
        self.assertEqual(bk.standardization_status, "ABBREVIATION_STANDARDIZED_NOT_PROSIGN")

    def test_hh_is_an_eight_dit_receiver_control_candidate(self):
        result = self.catalog.resolve(
            "........", active_namespaces=(NAMESPACE_PROSIGN,)
        )
        self.assertEqual(result.status, STATUS_CONFIRMED)
        self.assertEqual(
            tuple(entry.value for entry in result.filtered_candidates),
            ("[HH]（訂正）",),
        )
        self.assertEqual(len(result.filtered_candidates[0].source_refs), 2)

    def test_bt_is_received_as_equals_not_as_a_second_bt_candidate(self):
        result = self.catalog.resolve(
            "-...-", active_namespaces=(NAMESPACE_INTERNATIONAL_EXTENSION, NAMESPACE_PROSIGN)
        )
        self.assertEqual(
            {entry.value for entry in result.filtered_candidates}, {"="}
        )
        self.assertEqual(len(result.filtered_candidates[0].source_refs), 2)
        self.assertEqual(result.filtered_candidates[0].aliases, ("BT",))
        self.assertEqual(INTERNATIONAL_EXTENSION_ALIASES["="], ("BT",))
        self.assertEqual(result.filtered_candidates[0].standardization_status, "ITU_SIGNAL_LISTED")

    def test_new_explicit_signal_tokens_are_sent_as_single_units(self):
        expected = {
            "[SK]": "...-.-",
            "[AS]": ".-...",
            "[CT]": "-.-.-",
        }
        for token, code in expected.items():
            with self.subTest(token=token):
                self.assertEqual(encode_text(token), [code])
                self.assertEqual(encode_playback_sequence(token), code)

    def test_bare_signal_abbreviations_remain_separate_ordinary_letters(self):
        expected = {
            "SK": "..." + "\x01" + "-.-",
            "AS": ".-" + "\x01" + "...",
            "CT": "-.-." + "\x01" + "-",
        }
        for text, sequence in expected.items():
            with self.subTest(text=text):
                self.assertEqual(encode_playback_sequence(text), sequence)

    def test_new_signal_patterns_and_namespaces_are_registered(self):
        self.assertEqual(PROSIGN_CODE_DICT["SK"], "...-.-")
        self.assertEqual(PROCEDURAL_SIGNAL_CODE_DICT["AS"], ".-...")
        self.assertEqual(PROCEDURAL_SIGNAL_CODE_DICT["CT"], "-.-.-")
        self.assertIn(NAMESPACE_PROSIGN, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertIn(NAMESPACE_PROCEDURAL_SIGNAL, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertIn(NAMESPACE_PROCEDURAL_SIGNAL, AMATEUR_WABUN_RECEIVE_NAMESPACES)

    def test_sk_is_registered_as_a_prosign_candidate(self):
        result = self.catalog.resolve(
            "...-.-", active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES
        )
        self.assertEqual(result.status, STATUS_CONFIRMED)
        entry = result.filtered_candidates[0]
        self.assertEqual(entry.namespace, NAMESPACE_PROSIGN)
        self.assertEqual(entry.value, "[SK]（End of work：交信終了）")
        self.assertTrue(any(ref.source_id == "ITU_R_M1677_1" for ref in entry.source_refs))

    def test_as_and_ct_keep_their_wabun_collision_candidates(self):
        expected = {
            ".-...": ("[AS]（Wait：待て）", "オ"),
            "-.-.-": ("[CT]（Starting signal：開始信号）", "サ"),
        }
        for code, values in expected.items():
            with self.subTest(code=code):
                result = self.catalog.resolve(
                    code,
                    active_namespaces=(
                        NAMESPACE_PROCEDURAL_SIGNAL,
                        NAMESPACE_WABUN,
                    ),
                    active_profile=PROFILE_AMATEUR_JOINED,
                )
                self.assertEqual(result.status, STATUS_AMBIGUOUS)
                self.assertEqual(
                    {entry.value for entry in result.filtered_candidates},
                    set(values),
                )


    def test_all_registered_international_and_wabun_collisions_preserve_candidates(self):
        expected = {
            ".-": {("A", NAMESPACE_INTERNATIONAL), ("イ", NAMESPACE_WABUN)},
            "-...": {("B", NAMESPACE_INTERNATIONAL), ("ハ", NAMESPACE_WABUN)},
            "-.-.": {("C", NAMESPACE_INTERNATIONAL), ("ニ", NAMESPACE_WABUN)},
            "-..": {("D", NAMESPACE_INTERNATIONAL), ("ホ", NAMESPACE_WABUN)},
            ".": {("E", NAMESPACE_INTERNATIONAL), ("ヘ", NAMESPACE_WABUN)},
            "..-.": {("F", NAMESPACE_INTERNATIONAL), ("チ", NAMESPACE_WABUN)},
            "--.": {("G", NAMESPACE_INTERNATIONAL), ("リ", NAMESPACE_WABUN)},
            "....": {("H", NAMESPACE_INTERNATIONAL), ("ヌ", NAMESPACE_WABUN)},
            "..": {("I", NAMESPACE_INTERNATIONAL), ("゛", NAMESPACE_WABUN)},
            ".---": {("J", NAMESPACE_INTERNATIONAL), ("ヲ", NAMESPACE_WABUN)},
            "-.-": {
                ("K", NAMESPACE_INTERNATIONAL),
                ("ワ", NAMESPACE_WABUN),
            },
            ".-..": {("L", NAMESPACE_INTERNATIONAL), ("カ", NAMESPACE_WABUN)},
            "--": {("M", NAMESPACE_INTERNATIONAL), ("ヨ", NAMESPACE_WABUN)},
            "-.": {("N", NAMESPACE_INTERNATIONAL), ("タ", NAMESPACE_WABUN)},
            "---": {("O", NAMESPACE_INTERNATIONAL), ("レ", NAMESPACE_WABUN)},
            ".--.": {("P", NAMESPACE_INTERNATIONAL), ("ツ", NAMESPACE_WABUN)},
            "--.-": {("Q", NAMESPACE_INTERNATIONAL), ("ネ", NAMESPACE_WABUN)},
            ".-.": {("R", NAMESPACE_INTERNATIONAL), ("ナ", NAMESPACE_WABUN)},
            "...": {("S", NAMESPACE_INTERNATIONAL), ("ラ", NAMESPACE_WABUN)},
            "-": {("T", NAMESPACE_INTERNATIONAL), ("ム", NAMESPACE_WABUN)},
            "..-": {("U", NAMESPACE_INTERNATIONAL), ("ウ", NAMESPACE_WABUN)},
            "...-": {("V", NAMESPACE_INTERNATIONAL), ("ク", NAMESPACE_WABUN)},
            ".--": {("W", NAMESPACE_INTERNATIONAL), ("ヤ", NAMESPACE_WABUN)},
            "-..-": {("X", NAMESPACE_INTERNATIONAL), ("マ", NAMESPACE_WABUN)},
            "-.--": {("Y", NAMESPACE_INTERNATIONAL), ("ケ", NAMESPACE_WABUN)},
            "--..": {("Z", NAMESPACE_INTERNATIONAL), ("フ", NAMESPACE_WABUN)},
            "-...-": {("=", NAMESPACE_INTERNATIONAL_EXTENSION), ("メ", NAMESPACE_WABUN)},
            ".-.-.": {
                ("[AR]（メッセージ終了）", NAMESPACE_PROSIGN),
                ("ン", NAMESPACE_WABUN),
            },
            "-..-.": {("/", NAMESPACE_INTERNATIONAL), ("モ", NAMESPACE_WABUN)},
            "-.--.": {
                ("(", NAMESPACE_INTERNATIONAL_EXTENSION),
                ("ル", NAMESPACE_WABUN),
                ("KN（連続送信：指定局のみ応答）", NAMESPACE_PROSIGN),
            },
            "-.--.-": {(")", NAMESPACE_INTERNATIONAL_EXTENSION), ("（", NAMESPACE_WABUN)},
            ".-..-.": {("“”", NAMESPACE_INTERNATIONAL_EXTENSION), ("）", NAMESPACE_WABUN)},
            ".-.-": {
                ("AA（改行）", NAMESPACE_PROSIGN),
                ("[AA]（All after：以降の部分）", NAMESPACE_PROSIGN),
                ("ロ", NAMESPACE_WABUN),
            },
            ".-.-.-": {
                (".", NAMESPACE_INTERNATIONAL),
                ("、", NAMESPACE_WABUN),
                ("。", NAMESPACE_WABUN),
            },
            ".-...": {
                ("[AS]（Wait：待て）", NAMESPACE_PROCEDURAL_SIGNAL),
                ("オ", NAMESPACE_WABUN),
            },
            "-.-.-": {
                ("[CT]（Starting signal：開始信号）", NAMESPACE_PROCEDURAL_SIGNAL),
                ("サ", NAMESPACE_WABUN),
            },
            "..-.-": {("[INT]（Interrogatory：後続の信号を質問として示す）", NAMESPACE_PROSIGN), ("ミ", NAMESPACE_WABUN)},
        }

        for code, expected_candidates in expected.items():
            with self.subTest(code=code):
                result = self.catalog.resolve(
                    code, active_profile=PROFILE_AMATEUR_JOINED
                )
                self.assertEqual(result.status, STATUS_AMBIGUOUS)
                self.assertEqual(
                    {(entry.value, entry.namespace)
                     for entry in result.filtered_candidates},
                    expected_candidates,
                )

        ar = next(
            entry for entry in self.catalog.candidates_for(".-.-.")
            if entry.namespace == NAMESPACE_PROSIGN
        )
        self.assertEqual(ar.aliases, ("+",))

    def test_aa_all_after_is_a_distinct_meaning_candidate(self):
        result = self.catalog.resolve(".-.-")
        self.assertEqual(
            {(entry.value, entry.namespace) for entry in result.original_candidates},
            {
                ("AA（改行）", NAMESPACE_PROSIGN),
                ("[AA]（All after：以降の部分）", NAMESPACE_PROSIGN),
                ("ロ", NAMESPACE_WABUN),
            },
        )
        all_after = next(entry for entry in result.original_candidates
                         if entry.entry_id == "prosign:AA_ALL_AFTER")
        self.assertTrue(any(ref.source_id == "US_ARMY_SSTS_56004A_RADIOTELEGRAPH_PROCEDURES"
                            for ref in all_after.source_refs))

    def test_int_is_a_distinct_continuous_candidate_colliding_with_wabun_mi(self):
        result = self.catalog.resolve("..-.-")
        int_signal = next(entry for entry in result.original_candidates
                          if entry.entry_id == "prosign:INT")
        mi = next(entry for entry in result.original_candidates
                  if entry.value == "ミ")
        self.assertEqual(int_signal.code, "..-.-")
        self.assertEqual(int_signal.transmission_form, TRANSMISSION_FORM_CONTINUOUS)
        self.assertEqual(int_signal.standardization_status, "SOURCE_DEPENDENT_OPERATING_PRACTICE")
        self.assertNotEqual(int_signal.entry_id, mi.entry_id)
        self.assertEqual(result.status, STATUS_AMBIGUOUS)

    def test_mim_is_an_alias_of_the_international_comma(self):
        result = self.catalog.resolve("--..--", active_namespaces=(NAMESPACE_INTERNATIONAL,))
        self.assertEqual(len(result.filtered_candidates), 1)
        comma = result.filtered_candidates[0]
        self.assertEqual(comma.value, ",")
        self.assertEqual(comma.aliases, ("MIM",))
        self.assertEqual(INTERNATIONAL_ALIASES[","], ("MIM",))
        self.assertTrue(any(ref.source_id == "MFJ_451_MORSE_MODEM_MANUAL"
                            for ref in comma.source_refs))

    def test_do_and_nj_are_aliases_of_hore_not_duplicate_candidates(self):
        result = self.catalog.resolve("-..---")
        hore = next(entry for entry in result.original_candidates
                    if entry.entry_id == "amateur-wabun:control:hore")
        self.assertEqual(hore.aliases, ("DO", "NJ"))
        self.assertTrue(any(ref.source_id == "MORSE_CODE_WORLD_INTERNATIONAL_MORSE2"
                            for ref in hore.source_refs))
        self.assertTrue(any(ref.source_id == "WIKIPEDIA_PROSIGNS_FOR_MORSE_CODE"
                            for ref in hore.source_refs))
        self.assertEqual(sum(1 for entry in result.original_candidates
                             if entry.value == "NJ"), 0)
        wrong_code = self.catalog.resolve("-.---")
        self.assertTrue(any(entry.value == "エ" for entry in wrong_code.original_candidates))
        self.assertFalse(any("NJ" in entry.aliases for entry in wrong_code.original_candidates))

    def test_sos_is_a_distress_signal_not_a_prosign(self):
        entry = next(entry for entry in self.catalog.candidates_for("...---...")
                     if entry.entry_id == "distress-signal:SOS")
        self.assertEqual(entry.namespace, NAMESPACE_DISTRESS_SIGNAL)
        self.assertEqual(entry.transmission_form, TRANSMISSION_FORM_CONTINUOUS)
        self.assertNotEqual(entry.namespace, NAMESPACE_PROSIGN)
        self.assertIn(NAMESPACE_DISTRESS_SIGNAL, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertIn(NAMESPACE_DISTRESS_SIGNAL, AMATEUR_WABUN_RECEIVE_NAMESPACES)

    def test_nnnn_teleprinter_end_marker_is_not_a_cw_morse_candidate(self):
        self.assertFalse(any(entry.code == "-.-.-.-." for entry in self.catalog.entries))

    def test_rrrrr_is_retained_only_as_a_historical_signal(self):
        code = HISTORICAL_SIGNAL_CODE_DICT["RRRRR"]
        self.assertEqual(code, ".-..-..-..-..-.")
        entry = next(entry for entry in self.catalog.candidates_for(code)
                     if entry.entry_id == "historical-signal:RRRRR")
        self.assertEqual(entry.namespace, NAMESPACE_HISTORICAL_SIGNAL)
        self.assertEqual(entry.transmission_form, TRANSMISSION_FORM_CONTINUOUS)
        self.assertNotIn(NAMESPACE_HISTORICAL_SIGNAL, INTERNATIONAL_RECEIVE_NAMESPACES)
        self.assertNotIn(NAMESPACE_HISTORICAL_SIGNAL, AMATEUR_WABUN_RECEIVE_NAMESPACES)


    def test_international_receive_mode_can_recognize_hore_shift_control(self):
        self.assertIn(
            NAMESPACE_APPLICATION_CONTROL,
            INTERNATIONAL_RECEIVE_NAMESPACES,
        )
        result = self.catalog.resolve(
            "-..---",
            active_namespaces=INTERNATIONAL_RECEIVE_NAMESPACES,
        )
        self.assertEqual(len(result.filtered_candidates), 1)
        self.assertEqual(
            result.filtered_candidates[0].entry_id,
            "amateur-wabun:control:hore",
        )

    def test_wabun_period_extension_is_available_in_joined_profiles(self):
        default_result = self.catalog.resolve(
            ".-.-.-", active_profile=PROFILE_AMATEUR_JOINED
        )
        extended_result = self.catalog.resolve(
            ".-.-.-", active_profile=PROFILE_AMATEUR_JOINED_EXTENDED
        )
        self.assertTrue(any(entry.value == "。" for entry in default_result.filtered_candidates))
        self.assertTrue(any(entry.value == "。" for entry in extended_result.filtered_candidates))
        extension = next(entry for entry in default_result.filtered_candidates if entry.value == "。")
        source = next(ref for ref in extension.source_refs if ref.source_id == "MORSE_REFERENCE_CHECK_SHEET_20261226")
        self.assertEqual(source.verification_status, "unverified")
        base_result = self.catalog.resolve(".-", active_profile=PROFILE_AMATEUR_JOINED_EXTENDED)
        self.assertTrue(any(entry.value == "イ" for entry in base_result.filtered_candidates))


if __name__ == "__main__":
    unittest.main()
