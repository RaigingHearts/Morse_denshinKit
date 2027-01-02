"""Conservative text normalization for the independently sourced amateur Wabun table.

Only explicitly defined kana normalization is applied. Arabic digits remain digits.
This module does not use NFKC and does not invent code assignments for
characters absent from the selected Wabun catalog.
"""

import unicodedata
from dataclasses import dataclass
from typing import Tuple

from morse_catalog import (
    KIND_DAKUTEN,
    KIND_NUMBER,
    KIND_HANDAKUTEN,
    NAMESPACE_APPLICATION_CONTROL,
    NAMESPACE_AMATEUR_NUMERIC,
    NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
    NAMESPACE_WABUN,
    PROFILE_INHERITS,
    PROFILE_AMATEUR_JOINED,
    PROFILE_AMATEUR_JOINED_EXTENDED,
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC,
    PROFILE_AMATEUR_NUMERIC,
    MorseCatalog,
)
from morse_wabun_amateur import AMATEUR_WABUN_CATALOG
from morse_common import AA_PROSIGN, LINE_END_MARKER
from morse_timing import LETTER_SEPARATOR


UNSUPPORTED_HIRAGANA = frozenset(("ゔ", "ゕ", "ゖ"))


SMALL_KANA_TO_LARGE = {
    "ァ": "ア",
    "ィ": "イ",
    "ゥ": "ウ",
    "ェ": "エ",
    "ォ": "オ",
    "ャ": "ヤ",
    "ュ": "ユ",
    "ョ": "ヨ",
    "ッ": "ツ",
    "ヮ": "ワ",
}

DAKUTEN_BASES = frozenset("カキクケコサシスセソタチツテトハヒフヘホ")
HANDAKUTEN_BASES = frozenset("ハヒフヘホ")

COMBINING_TO_SPACING_MARK = {
    "\u3099": "゛",
    "\u309a": "゜",
}

# DO and NJ are source-dependent alternate notations for the same Wabun
# transition signal represented canonically by [ホレ].
WABUN_CONTROL_TOKEN_ALIASES = {
    "[DO]": "[ホレ]",
    "[NJ]": "[ホレ]",
}


class UnsupportedWabunCharacter(ValueError):
    """An input character or combination not supported by the Wabun catalog."""

    def __init__(self, character, index, end_index, reason):
        self.character = character
        self.index = index
        self.end_index = end_index
        self.reason = reason
        super().__init__(
            "Unsupported Wabun input {!r} at index {}: {}".format(
                character, index, reason
            )
        )


@dataclass(frozen=True)
class NormalizedWabunText:
    """Original text, normalized display text, and physical send tokens."""

    original_text: str
    normalized_text: str
    send_tokens: Tuple[str, ...]
    source_spans: Tuple[Tuple[int, int], ...]


@dataclass(frozen=True)
class EncodedWabunText:
    """Table-backed Morse patterns with source positions."""

    original_text: str
    normalized_text: str
    code_sequence: Tuple[str, ...]
    source_spans: Tuple[Tuple[int, int], ...]


class AmbiguousWabunCharacter(ValueError):
    """A normalized text token has multiple applicable code assignments."""

    def __init__(self, character, index, end_index, candidates):
        self.character = character
        self.index = index
        self.end_index = end_index
        self.candidates = tuple(candidates)
        super().__init__(
            "Ambiguous Wabun character {!r} at index {} has {} applicable codes".format(
                character, index, len(self.candidates)
            )
        )


def _to_katakana(character):
    codepoint = ord(character)
    if 0x3041 <= codepoint <= 0x3096:
        return chr(codepoint + 0x60)
    return character


def _catalog_values(catalog):
    if not isinstance(catalog, MorseCatalog):
        raise TypeError("catalog must be a MorseCatalog")
    return set(entry.value for entry in catalog.entries)


def _normalize_voiced_kana(character, start, end, supported):
    decomposed = unicodedata.normalize("NFD", character)
    if len(decomposed) != 2 or decomposed[1] not in COMBINING_TO_SPACING_MARK:
        raise UnsupportedWabunCharacter(
            character, start, end, "unsupported voiced-kana decomposition"
        )

    base = decomposed[0]
    combining_mark = decomposed[1]
    if combining_mark == "\u3099":
        allowed_bases = DAKUTEN_BASES
        kind = KIND_DAKUTEN
    else:
        allowed_bases = HANDAKUTEN_BASES
        kind = KIND_HANDAKUTEN

    if base not in allowed_bases:
        raise UnsupportedWabunCharacter(
            character, start, end, "dakuten/handakuten combination is not supported"
        )

    spacing_mark = COMBINING_TO_SPACING_MARK[combining_mark]
    if base not in supported or spacing_mark not in supported:
        raise UnsupportedWabunCharacter(
            character, start, end, "normalized kana or diacritic is absent from the code table"
        )
    return (base, spacing_mark)


def _catalog_for_profile(catalog, active_profile):
    if catalog is not None:
        if not isinstance(catalog, MorseCatalog):
            raise TypeError("catalog must be a MorseCatalog")
        return catalog
    # All runtime Wabun operation uses the independent amateur catalog.
    return AMATEUR_WABUN_CATALOG


def normalize_wabun_text(
    text, catalog=None, active_profile=PROFILE_AMATEUR_JOINED
):
    """Normalize Japanese text and produce table-backed physical send tokens.

    Hiragana is converted to katakana; supported small kana are expanded to
    their large forms. Voiced kana are represented for transmission as a base
    kana followed by the independent dakuten/handakuten token. The original
    string and original code-point spans are retained.
    """
    if not isinstance(text, str):
        raise TypeError("text must be str")
    catalog = _catalog_for_profile(catalog, active_profile)
    supported = _catalog_values(catalog)

    normalized_parts = []
    send_tokens = []
    source_spans = []
    index = 0

    while index < len(text):
        character = text[index]

        if character in ("\r", "\n"):
            end_index = index + 1
            if character == "\r" and end_index < len(text) and text[end_index] == "\n":
                end_index += 1
            normalized_parts.append(text[index:end_index])
            send_tokens.append(LINE_END_MARKER)
            source_spans.append((index, end_index))
            index = end_index
            continue

        if active_profile in (PROFILE_AMATEUR_JOINED, PROFILE_AMATEUR_JOINED_EXTENDED, PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC):
            alias = next(
                (value for value in WABUN_CONTROL_TOKEN_ALIASES
                 if text.startswith(value, index)),
                None,
            )
            if alias is not None:
                canonical = WABUN_CONTROL_TOKEN_ALIASES[alias]
                if canonical not in supported:
                    raise UnsupportedWabunCharacter(
                        alias, index, index + len(alias),
                        "canonical control token is absent from the selected profile",
                    )
                normalized_parts.append(canonical)
                send_tokens.append(canonical)
                source_spans.append((index, index + len(alias)))
                index += len(alias)
                continue

        if active_profile in (PROFILE_AMATEUR_JOINED, PROFILE_AMATEUR_JOINED_EXTENDED, PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC) and text.startswith("[ホレ]", index):
            token = "[ホレ]"
            if token not in supported:
                raise UnsupportedWabunCharacter(
                    token, index, index + len(token), "control token is absent from the selected profile"
                )
            normalized_parts.append(token)
            send_tokens.append(token)
            source_spans.append((index, index + len(token)))
            index += len(token)
            continue

        if active_profile in (PROFILE_AMATEUR_JOINED, PROFILE_AMATEUR_JOINED_EXTENDED, PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC) and text.startswith("[ラタ]", index):
            token = "[ラタ]"
            if token not in supported:
                raise UnsupportedWabunCharacter(
                    token, index, index + len(token), "control token is absent from the selected profile"
                )
            normalized_parts.append(token)
            send_tokens.append(token)
            source_spans.append((index, index + len(token)))
            index += len(token)
            continue

        if character in UNSUPPORTED_HIRAGANA:
            raise UnsupportedWabunCharacter(
                character, index, index + 1, "explicitly unsupported kana"
            )

        if character in ("\u3099", "\u309a"):
            raise UnsupportedWabunCharacter(
                character, index, index + 1, "combining mark has no preceding base kana"
            )

        if index + 1 < len(text) and text[index + 1] in ("\u3099", "\u309a"):
            end = index + 2
            combined = unicodedata.normalize("NFC", character + text[index + 1])
            if len(combined) != 1:
                raise UnsupportedWabunCharacter(
                    text[index:end], index, end, "combining mark cannot be normalized with this base"
                )
            if combined in UNSUPPORTED_HIRAGANA:
                raise UnsupportedWabunCharacter(
                    text[index:end], index, end, "explicitly unsupported kana"
                )
            normalized_character = _to_katakana(combined)
            tokens = _normalize_voiced_kana(
                normalized_character, index, end, supported
            )
            normalized_parts.append(normalized_character)
            send_tokens.extend(tokens)
            source_spans.extend(((index, end), (index, end)))
            index = end
            continue

        if text.startswith("“”", index):
            token = "“”"
            if token not in supported:
                raise UnsupportedWabunCharacter(
                    token, index, index + 2, "symbol is absent from the code table"
                )
            normalized_parts.append(token)
            send_tokens.append(token)
            source_spans.append((index, index + 2))
            index += 2
            continue

        normalized_character = _to_katakana(character)
        normalized_character = SMALL_KANA_TO_LARGE.get(
            normalized_character, normalized_character
        )

        if normalized_character in (" ", "\t"):
            # Treat horizontal tabs as word-boundary whitespace, just like spaces.
            tokens = (" ",)
        elif normalized_character in "0123456789０１２３４５６７８９":
            # Preserve the exact digit token. Its direct catalog entry is
            # supplied by the independent ordinary-numeral profile.
            tokens = (normalized_character,)
        else:
            decomposed = unicodedata.normalize("NFD", normalized_character)
            if len(decomposed) == 2 and decomposed[1] in COMBINING_TO_SPACING_MARK:
                tokens = _normalize_voiced_kana(
                    normalized_character, index, index + 1, supported
                )
            elif normalized_character in supported:
                tokens = (normalized_character,)
            else:
                raise UnsupportedWabunCharacter(
                    character, index, index + 1,
                    "normalized character is absent from the selected code table",
                )

        normalized_parts.append(normalized_character)
        send_tokens.extend(tokens)
        source_spans.extend(
            ((index, index + 1),) * len(tokens)
        )
        index += 1

    return NormalizedWabunText(
        original_text=text,
        normalized_text="".join(normalized_parts),
        send_tokens=tuple(send_tokens),
        source_spans=tuple(source_spans),
    )



def encode_wabun_text(
    text,
    catalog=None,
    active_profile=PROFILE_AMATEUR_JOINED,
    active_state=None,
):
    """Encode normalized Wabun tokens without guessing between assignments."""
    if active_profile is not None and (
        not isinstance(active_profile, str) or not active_profile.strip()
    ):
        raise ValueError("active_profile must be a non-empty string or None")
    if active_state is not None and (
        not isinstance(active_state, str) or not active_state.strip()
    ):
        raise ValueError("active_state must be a non-empty string or None")

    catalog = _catalog_for_profile(catalog, active_profile)
    normalized = normalize_wabun_text(text, catalog, active_profile)
    applicable_profiles = None
    if active_profile is not None:
        applicable_profiles = set(
            (active_profile,) + PROFILE_INHERITS.get(active_profile, ())
        )

    by_value = {}
    for entry in catalog.entries:
        if entry.namespace not in (
            NAMESPACE_WABUN,
            NAMESPACE_APPLICATION_CONTROL,
            NAMESPACE_AMATEUR_NUMERIC,
            NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
        ):
            continue
        if (
            applicable_profiles is not None
            and entry.profile_ids
            and not any(profile in applicable_profiles for profile in entry.profile_ids)
        ):
            continue
        if (
            active_state is not None
            and entry.state_constraints
            and active_state not in entry.state_constraints
        ):
            continue
        input_values = (entry.value,)
        if entry.kind == KIND_NUMBER:
            input_values += entry.aliases
        for input_value in input_values:
            by_value.setdefault(input_value, []).append(entry)

    code_sequence = []
    for token, span in zip(normalized.send_tokens, normalized.source_spans):
        if token == LINE_END_MARKER:
            code_sequence.append(LINE_END_MARKER)
            continue
        if token == " ":
            code_sequence.append(" ")
            continue
        candidates = by_value.get(token, ())
        if not candidates:
            raise UnsupportedWabunCharacter(
                token, span[0], span[1],
                "no applicable Wabun code in the selected profile/state",
            )
        if len(candidates) > 1:
            raise AmbiguousWabunCharacter(
                token, span[0], span[1], candidates
            )
        code_sequence.append(candidates[0].code)

    return EncodedWabunText(
        original_text=normalized.original_text,
        normalized_text=normalized.normalized_text,
        code_sequence=tuple(code_sequence),
        source_spans=normalized.source_spans,
    )



def encode_wabun_playback_sequence(
    text,
    catalog=None,
    active_profile=PROFILE_AMATEUR_JOINED,
    active_state=None,
):
    """Return the encoded sequence accepted by the shared playback timing layer.

    Each Wabun code token is separated by the standard character separator.
    A single space token becomes the standard word separator. LF, CRLF, and
    CR are preserved as indivisible AA prosign tokens. Spaces adjacent to a
    line ending do not create an additional word gap.
    """
    encoded = encode_wabun_text(
        text,
        catalog=catalog,
        active_profile=active_profile,
        active_state=active_state,
    )
    sequence = []
    previous_was_token = False
    pending_word_boundary = False

    for code in encoded.code_sequence:
        if code == LINE_END_MARKER:
            pending_word_boundary = False
            if previous_was_token:
                sequence.append(LETTER_SEPARATOR)
            sequence.append(AA_PROSIGN)
            previous_was_token = True
            continue

        if code == " ":
            if sequence and sequence[-1] != AA_PROSIGN:
                pending_word_boundary = True
            continue

        if pending_word_boundary:
            sequence.append(" ")
            pending_word_boundary = False
            previous_was_token = False
        elif previous_was_token:
            sequence.append(LETTER_SEPARATOR)

        sequence.append(code)
        previous_was_token = True

    return "".join(sequence)
