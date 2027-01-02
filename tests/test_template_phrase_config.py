"""Tests for configurable sender template phrase buttons and substitutions."""

import importlib.util
import string
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

from morse_sound_generator import appconfig
from morse_common import encode_text
from morse_mixed_mode import encode_mixed_mode_playback_sequence


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "morse_sound_generator"


def load_tk_module():
    numpy_stub = types.ModuleType("numpy")
    sounddevice_stub = types.ModuleType("sounddevice")
    with mock.patch.object(sys, "path", [str(ROOT), str(PACKAGE_DIR)] + sys.path):
        with mock.patch.dict(
            sys.modules,
            {"numpy": numpy_stub, "sounddevice": sounddevice_stub},
        ):
            spec = importlib.util.spec_from_file_location(
                "morse_tk_template_phrase_under_test", PACKAGE_DIR / "tk_main.py"
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
    return module


class FakeEntry:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def delete(self, start, end):
        self.value = ""

    def insert(self, index, value):
        self.value = value


class FakeStateWidget:
    def __init__(self):
        self.state = None

    def config(self, **kwargs):
        self.state = kwargs.get("state", self.state)


class FakeVariable:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class FakeCombobox:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


class TemplatePhraseConfigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_tk_module()

    def make_app(self):
        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        app.my_callsign_entry = FakeEntry(" JA1ABC ")
        app.their_callsign_entry = FakeEntry(" JA2XYZ ")
        app.my_state_entry = FakeEntry(" NIIGATA ")
        app.my_city_entry = FakeEntry(" SADO ")
        app.my_name_entry = FakeEntry(" TARO ")
        app.their_name_entry = FakeEntry(" HANAKO ")
        app.their_city_entry = FakeEntry(" NAGAOKA ")
        app.their_state_variable = FakeVariable("都道府県を選択")
        app.their_city_variable = FakeVariable("市区町村を選択")
        app.weather_variable = FakeVariable("晴れ")
        app.temperature_variable = FakeVariable("20°C")
        app.temperature_feel_variable = FakeVariable("快適")
        app.wind_feel_variable = FakeVariable("そよ風")
        return app

    def test_configured_templates_only_use_supported_placeholders(self):
        supported = {
            "my_callsign", "their_callsign", "my_state", "my_city",
            "my_1stname", "their_1stname", "their_city", "my_weather",
            "my_temperature", "my_temperaturefeel", "my_windfeel",
        }
        formatter = string.Formatter()
        for item in appconfig.TEMPLATE_PHRASE_BUTTONS:
            for _, field, _, _ in formatter.parse(item["template"]):
                if field is not None:
                    self.assertIn(field, supported, item["label"])

    def test_weather_placeholder_uses_correct_spelling(self):
        all_templates = " ".join(
            item["template"] for item in appconfig.TEMPLATE_PHRASE_BUTTONS
        )
        self.assertNotIn("{my_wether}", all_templates)
        self.assertIn("{my_weather}", all_templates)

    def test_dynamic_callsigns_are_resolved_at_invocation_time(self):
        app = self.make_app()
        result = app._resolve_template_phrase(
            "CQ CQ CQ DE {my_callsign} {my_callsign} {my_callsign}"
        )
        self.assertEqual(result, "CQ CQ CQ DE JA1ABC JA1ABC JA1ABC")

    def test_names_and_counterpart_city_are_resolved(self):
        app = self.make_app()
        result = app._resolve_template_phrase(
            "{their_1stname} DE {my_1stname} FM {their_city}"
        )
        self.assertEqual(result, "HANAKO DE TARO FM NAGAOKA")

    def test_gui_mode_selector_exposes_both_composite_profiles(self):
        from morse_encoding import (
            MODE_COMPOSITE_AMATEUR_JOINED,
            MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC,
        )

        app = self.make_app()
        app.morse_mode_variable = FakeVariable(
            "欧文・和文複合電信（アマチュア連接）"
        )
        self.assertEqual(app._get_selected_mode(), MODE_COMPOSITE_AMATEUR_JOINED)

        app.morse_mode_variable.set("欧文・和文複合電信（数字略体）")
        self.assertEqual(
            app._get_selected_mode(),
            MODE_COMPOSITE_WABUN_ABBREVIATED_NUMERIC,
        )

    def test_weather_and_temperature_choices_are_resolved(self):
        app = self.make_app()
        result = app._resolve_template_phrase(
            "WX {my_weather} TEMP {my_temperature} {my_temperaturefeel} {my_windfeel}"
        )
        self.assertEqual(result, "WX SUNNY TEMP 20 C MILD LIGHT BREEZE")

    def test_qth_values_are_resolved(self):
        app = self.make_app()
        result = app._resolve_template_phrase(
            "UR RST 599 ES QTH {my_state} {my_city}"
        )
        self.assertEqual(result, "UR RST 599 ES QTH NIIGATA SADO")

    def test_static_template_is_preserved(self):
        app = self.make_app()
        result = app._resolve_template_phrase("GM DR OM TNK FER UR CALL [BT]")
        self.assertEqual(result, "GM DR OM TNK FER UR CALL [BT]")

    def test_special_signal_presets_insert_explicit_tokens(self):
        special = appconfig.PHRASE_CATEGORIES["特殊符号"]
        self.assertEqual(
            [value for _, value in special.values()],
            ["[AR]", "[BT]", "[BK]", "[SK]", "[CT]", "[K]", "[AS]"],
        )
        expected_codes = {
            "[AR]": ".-.-.",
            "[BT]": "-...-",
            "[BK]": "-...-.-",
            "[SK]": "...-.-",
            "[CT]": "-.-.-",
            "[K]": "-.-",
            "[AS]": ".-...",
        }
        for _, value in special.values():
            self.assertEqual(encode_text(value), [expected_codes[value]])
        self.assertNotIn("VA", [value for _, value in special.values()])
        self.assertNotIn("KA", [value for _, value in special.values()])

        abbreviations = appconfig.PHRASE_CATEGORIES[
            "一般的な略語 (Common Abbreviations)"
        ]
        self.assertNotIn("AS", [value for _, value in abbreviations.values()])
        basic = appconfig.PHRASE_CATEGORIES["基本定型句 (Basic Phrases)"]
        self.assertEqual(basic[4][1], "PSE [K]")
        self.assertIn("指定局以外", basic[9][0])
        self.assertEqual(basic[9][1], "KN")

    def test_templates_use_explicit_signal_and_wabun_control_tokens(self):
        import re

        for item in appconfig.TEMPLATE_PHRASE_BUTTONS:
            with self.subTest(label=item["label"]):
                template = item["template"]
                self.assertIsNone(
                    re.search(r"(?<!\[)\b(?:AR|BT|BK|VA|KA|AS)\b", template)
                )
                self.assertNotRegex(template, r"(?<!\[)\bK\b")
                self.assertNotRegex(template, r"(?<!\[)(?:ホレ|ラタ)")

        for index in range(3):
            template = appconfig.TEMPLATE_PHRASE_BUTTONS[20 + index]["template"]
            self.assertIn("[ホレ]", template)
            self.assertIn("[ラタ]", template)

    def test_mixed_mode_templates_are_available_for_sending(self):
        mixed = [
            item for item in appconfig.TEMPLATE_PHRASE_BUTTONS
            if item["label"].startswith(("和文電信テスト4", "和文電信テスト5", "和文電信テスト6", "和文電信テスト7"))
        ]
        self.assertEqual(len(mixed), 4)
        self.assertEqual(len(appconfig.TEMPLATE_PHRASE_BUTTONS) - len(mixed), 23)
        self.assertTrue(all(item.get("sendable", True) for item in mixed))
        self.assertTrue(all(item["template"] for item in mixed))

    def test_mixed_mode_templates_keep_their_text_and_are_encodable(self):
        expected_templates = (
            "{their_callsign} DE {my_callsign} UR RST 599 599 [BT] [ホレ] コンニチハ テンキ ハ アメ デス [ラタ] [K]",
            "{their_callsign} DE {my_callsign} QTH IS [ホレ] ニイガタケン サドシ [ラタ] [BT] NAME IS [ホレ] ショウタ [ラタ] HW? [K]",
            "[ホレ] リグ ハ [ラタ] IC-7300 [ホレ] アンテナ ハ [ラタ] 7MHZ [ホレ] ダイポール デス [ラタ] [BK]",
            "TEST 123 [ホレ] テスト １２３ [ラタ] 456 [BT] [ホレ] ４５６ デス [ラタ] [AR]",
        )
        actual_templates = tuple(
            item["template"] for item in appconfig.TEMPLATE_PHRASE_BUTTONS[23:27]
        )
        self.assertEqual(actual_templates, expected_templates)

        app = self.make_app()
        for item in appconfig.TEMPLATE_PHRASE_BUTTONS[23:27]:
            with self.subTest(label=item["label"]):
                message = app._resolve_template_phrase(item["template"])
                sequence = encode_mixed_mode_playback_sequence(message)
                self.assertTrue(sequence)

    def test_template_phrase_visibility_button_hides_and_restores_templates(self):
        class FakeFrame:
            def __init__(self, manager="pack"):
                self.manager = manager
                self.pack_options = None

            def winfo_manager(self):
                return self.manager

            def pack_forget(self):
                self.manager = ""

            def pack(self, **kwargs):
                self.manager = "pack"
                self.pack_options = kwargs

        class FakeContainer:
            def __init__(self, children):
                self.children = children

            def winfo_children(self):
                return self.children

        class FakeButton:
            def __init__(self):
                self.text = None

            def config(self, **kwargs):
                self.text = kwargs.get("text", self.text)

        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        category_frame = object()
        app.template_phrase_frame = FakeFrame("pack")
        app.phrase_scroll_content = FakeContainer([category_frame])
        app.template_phrase_toggle_button = FakeButton()
        app._update_phrase_scroll_region = lambda: None

        app.toggle_template_phrase_visibility()
        self.assertEqual(app.template_phrase_frame.winfo_manager(), "")
        self.assertEqual(app.template_phrase_toggle_button.text, "電信定型文を表示")

        app.toggle_template_phrase_visibility()
        self.assertEqual(app.template_phrase_frame.winfo_manager(), "pack")
        self.assertEqual(
            app.template_phrase_frame.pack_options["before"], category_frame
        )
        self.assertEqual(
            app.template_phrase_toggle_button.text, "電信定型文を非表示"
        )

    def test_selecting_counterpart_callsign_autofills_name_and_location(self):
        app = self.make_app()
        app.their_callsign_entry = FakeEntry()
        app.their_name_entry = FakeEntry("OLD NAME")
        app.their_state_entry = FakeEntry("OLD STATE")
        app.their_city_entry = FakeEntry("OLD CITY")
        app.their_stations_by_callsign = {
            "JA2XYZ": {
                "callsign": "JA2XYZ",
                "name": "HANAKO",
                "state": "NIIGATA",
                "city": "SADO",
            }
        }

        app.selected_their_callsign("JA2XYZ")

        self.assertEqual(app.their_callsign_entry.get(), "JA2XYZ")
        self.assertEqual(app.their_name_entry.get(), "HANAKO")
        self.assertEqual(app.their_state_entry.get(), "NIIGATA")
        self.assertEqual(app.their_city_entry.get(), "SADO")
        self.assertEqual(app.their_state_variable.get(), "新潟県")
        # SADO is not in the predefined city list; keep the entry value and
        # reset the selector to its neutral prompt rather than showing stale data.
        self.assertEqual(app.their_city_variable.get(), "市区町村を選択")

    def test_selecting_counterpart_syncs_matching_location_choices(self):
        app = self.make_app()
        app.their_callsign_entry = FakeEntry()
        app.their_name_entry = FakeEntry()
        app.their_state_entry = FakeEntry()
        app.their_city_entry = FakeEntry()
        app.their_stations_by_callsign = {
            "JA2XYZ": {
                "callsign": "JA2XYZ",
                "name": "HANAKO",
                "state": "NIIGATA",
                "city": "NIIGATA",
            }
        }

        app.selected_their_callsign("JA2XYZ")

        self.assertEqual(app.their_state_variable.get(), "新潟県")
        self.assertEqual(app.their_city_variable.get(), "新潟市")

    def test_selecting_unregistered_callsign_clears_previous_station_details(self):
        app = self.make_app()
        app.their_callsign_entry = FakeEntry()
        app.their_name_entry = FakeEntry("OLD NAME")
        app.their_state_entry = FakeEntry("OLD STATE")
        app.their_city_entry = FakeEntry("OLD CITY")
        app.their_stations_by_callsign = {}
        app.their_state_variable = FakeVariable("新潟県")
        app.their_city_variable = FakeVariable("新潟市")

        app.selected_their_callsign("JA9UNKNOWN")

        self.assertEqual(app.their_callsign_entry.get(), "JA9UNKNOWN")
        self.assertEqual(app.their_name_entry.get(), "")
        self.assertEqual(app.their_state_entry.get(), "")
        self.assertEqual(app.their_city_entry.get(), "")
        self.assertEqual(app.their_state_variable.get(), "都道府県を選択")
        self.assertEqual(app.their_city_variable.get(), "市区町村を選択")

    def test_location_prompt_preserves_existing_custom_state(self):
        app = self.make_app()
        app.their_state_entry = FakeEntry("CUSTOM_STATE")
        app.select_their_state_combobox = FakeCombobox("都道府県を選択")

        app.selected_their_state()

        self.assertEqual(app.their_state_entry.get(), "CUSTOM_STATE")

    def test_location_prompt_preserves_existing_custom_city(self):
        app = self.make_app()
        app.their_city_entry = FakeEntry("SADO")
        app.select_their_city_combobox = FakeCombobox("市区町村を選択")

        app.selected_their_city()

        self.assertEqual(app.their_city_entry.get(), "SADO")

    def test_predefined_location_choices_replace_existing_values(self):
        app = self.make_app()
        app.their_state_entry = FakeEntry("CUSTOM_STATE")
        app.their_city_entry = FakeEntry("CUSTOM_CITY")
        app.select_their_state_combobox = FakeCombobox("新潟県")
        app.select_their_city_combobox = FakeCombobox("新潟市")

        app.selected_their_state()
        app.selected_their_city()

        self.assertEqual(app.their_state_entry.get(), "NIIGATA")
        self.assertEqual(app.their_city_entry.get(), "NIIGATA")


    def test_existing_and_new_entry_widgets_are_disabled_during_playback(self):
        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        entry_names = (
            "my_callsign_entry",
            "their_callsign_entry",
            "my_state_entry",
            "my_city_entry",
            "their_state_entry",
            "their_city_entry",
            "my_name_entry",
            "their_name_entry",
        )
        widgets = {}
        for name in entry_names:
            widgets[name] = FakeStateWidget()
            setattr(app, name, widgets[name])

        app._set_entry_widgets_state(self.module.tk.DISABLED)

        self.assertEqual(
            [widgets[name].state for name in entry_names],
            [self.module.tk.DISABLED] * len(entry_names),
        )

    def test_entry_widgets_are_reenabled_after_playback(self):
        app = self.module.MorseTelegraphApp.__new__(
            self.module.MorseTelegraphApp
        )
        entry_names = (
            "my_callsign_entry",
            "their_callsign_entry",
            "my_state_entry",
            "my_city_entry",
            "their_state_entry",
            "their_city_entry",
            "my_name_entry",
            "their_name_entry",
        )
        widgets = {}
        for name in entry_names:
            widgets[name] = FakeStateWidget()
            setattr(app, name, widgets[name])

        app._set_entry_widgets_state(self.module.tk.NORMAL)

        self.assertEqual(
            [widgets[name].state for name in entry_names],
            [self.module.tk.NORMAL] * len(entry_names),
        )


if __name__ == "__main__":
    unittest.main()
