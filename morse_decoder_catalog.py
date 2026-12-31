"""Build the receive-side catalog from independently sourced operating mappings."""

from morse_catalog import (
    KIND_CHARACTER,
    KIND_CONTROL,
    NAMESPACE_APPLICATION_CONTROL,
    NAMESPACE_DISTRESS_SIGNAL,
    NAMESPACE_HISTORICAL_SIGNAL,
    NAMESPACE_AMATEUR_NUMERIC,
    NAMESPACE_INTERNATIONAL,
    NAMESPACE_PROSIGN,
    NAMESPACE_PROCEDURAL_SIGNAL,
    NAMESPACE_INTERNATIONAL_EXTENSION,
    NAMESPACE_WABUN,
    STANDARDIZATION_ITU_SIGNAL,
    STANDARDIZATION_UNSPECIFIED,
    TRANSMISSION_FORM_CONTINUOUS,
    TRANSMISSION_FORM_SINGLE_CHARACTER,
    NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
    MorseCatalog,
    MorseEntry,
)
from morse_common import MORSE_CODE
from morse_decoder_codes import (
    PROSIGN_ALIASES,
    PROSIGN_CODE_DICT,
    PROSIGN_DISPLAY_VALUES,
    PROSIGN_SOURCE_REFS,
    PROSIGN_STANDARDIZATION_STATUS,
    HISTORICAL_SIGNAL_CODE_DICT,
    HISTORICAL_SIGNAL_DISPLAY_VALUES,
    HISTORICAL_SIGNAL_SOURCE_REFS,
    DISTRESS_SIGNAL_CODE_DICT,
    DISTRESS_SIGNAL_DISPLAY_VALUES,
    DISTRESS_SIGNAL_SOURCE_REFS,
    INTERNATIONAL_ALIASES,
    INTERNATIONAL_SOURCE_REFS,
    INTERNATIONAL_RECEIVE_ONLY_MAPPINGS,
    INTERNATIONAL_RECEIVE_ONLY_SOURCE_REFS,
    PROCEDURAL_SIGNAL_ALIASES,
    PROCEDURAL_SIGNAL_CODE_DICT,
    PROCEDURAL_SIGNAL_DISPLAY_VALUES,
    PROCEDURAL_SIGNAL_SOURCE_REFS,
    PROCEDURAL_SIGNAL_STANDARDIZATION_STATUS,
    INTERNATIONAL_EXTENSION_ALIASES,
    INTERNATIONAL_EXTENSION_STANDARDIZATION_STATUS,
    INTERNATIONAL_EXTENSION_MAPPINGS,
    INTERNATIONAL_EXTENSION_SOURCE_REFS,
)
from morse_wabun_amateur_table import AMATEUR_WABUN_ENTRIES
from morse_wabun_extensions import WABUN_REFERENCE_EXTENSION_ENTRIES
from morse_wabun_amateur import AMATEUR_WABUN_CONTROL_ENTRIES
from morse_amateur_numbers import AMATEUR_NUMERIC_ENTRIES
from morse_wabun_abbreviated_numbers import WABUN_ABBREVIATED_NUMERIC_ENTRIES


# Backward-compatible names for callers using the former receiver-only label.
RECEIVER_ONLY_MAPPINGS = INTERNATIONAL_EXTENSION_MAPPINGS
RECEIVER_ONLY_ALIASES = INTERNATIONAL_EXTENSION_ALIASES


# Shared receive-mode namespace sets keep the GUI and catalog tests aligned.
INTERNATIONAL_RECEIVE_NAMESPACES = (
    NAMESPACE_INTERNATIONAL,
    NAMESPACE_AMATEUR_NUMERIC,
    NAMESPACE_PROSIGN,
    NAMESPACE_PROCEDURAL_SIGNAL,
    NAMESPACE_INTERNATIONAL_EXTENSION,
    NAMESPACE_DISTRESS_SIGNAL,
    NAMESPACE_HISTORICAL_SIGNAL,
)

AMATEUR_WABUN_RECEIVE_NAMESPACES = (
    NAMESPACE_WABUN,
    NAMESPACE_APPLICATION_CONTROL,
    NAMESPACE_PROCEDURAL_SIGNAL,
    NAMESPACE_AMATEUR_NUMERIC,
    NAMESPACE_PROSIGN,
    NAMESPACE_INTERNATIONAL_EXTENSION,
    NAMESPACE_DISTRESS_SIGNAL,
    NAMESPACE_HISTORICAL_SIGNAL,
)

AMATEUR_WABUN_ABBREVIATED_NUMERIC_RECEIVE_NAMESPACES = (
    NAMESPACE_WABUN,
    NAMESPACE_APPLICATION_CONTROL,
    NAMESPACE_PROCEDURAL_SIGNAL,
    NAMESPACE_WABUN_ABBREVIATED_NUMERIC,
    NAMESPACE_PROSIGN,
    NAMESPACE_INTERNATIONAL_EXTENSION,
    NAMESPACE_DISTRESS_SIGNAL,
    NAMESPACE_HISTORICAL_SIGNAL,
)


def build_receiver_catalog():
    """Combine source tables without collapsing duplicate physical codes."""
    entries = []

    entries.extend(
        MorseEntry(
            entry_id="international:{}".format(value),
            code=code,
            value=value,
            namespace=NAMESPACE_INTERNATIONAL,
            kind=KIND_CHARACTER,
            source_refs=INTERNATIONAL_SOURCE_REFS.get(value, ()),
            aliases=INTERNATIONAL_ALIASES.get(value, ()),
            transmission_form=(
                TRANSMISSION_FORM_CONTINUOUS if INTERNATIONAL_ALIASES.get(value)
                else TRANSMISSION_FORM_SINGLE_CHARACTER
            ),
        )
        for value, code in MORSE_CODE.items()
        if value not in "0123456789"
    )
    entries.extend(
        MorseEntry(
            entry_id="international-receiver-only:{}".format(value),
            code=code,
            value=value,
            namespace=NAMESPACE_INTERNATIONAL,
            kind=KIND_CHARACTER,
            source_refs=INTERNATIONAL_RECEIVE_ONLY_SOURCE_REFS.get(value, ()),
            standardization_status=STANDARDIZATION_ITU_SIGNAL,
            transmission_form=TRANSMISSION_FORM_SINGLE_CHARACTER,
        )
        for value, code in INTERNATIONAL_RECEIVE_ONLY_MAPPINGS.items()
    )
    entries.extend(
        MorseEntry(
            entry_id="international-extension:{}".format(value),
            code=code,
            value=value,
            namespace=NAMESPACE_INTERNATIONAL_EXTENSION,
            kind=KIND_CHARACTER,
            source_refs=INTERNATIONAL_EXTENSION_SOURCE_REFS.get(value, ()),
            aliases=INTERNATIONAL_EXTENSION_ALIASES.get(value, ()),
            standardization_status=INTERNATIONAL_EXTENSION_STANDARDIZATION_STATUS.get(value, STANDARDIZATION_UNSPECIFIED),
            transmission_form=(
                TRANSMISSION_FORM_CONTINUOUS if value == "="
                else TRANSMISSION_FORM_SINGLE_CHARACTER
            ),
        )
        for value, code in INTERNATIONAL_EXTENSION_MAPPINGS.items()
    )
    entries.extend(
        MorseEntry(
            entry_id="prosign:{}".format(value),
            code=code,
            value=PROSIGN_DISPLAY_VALUES.get(value, value),
            namespace=NAMESPACE_PROSIGN,
            kind=KIND_CONTROL,
            source_refs=PROSIGN_SOURCE_REFS.get(value, ()),
            aliases=PROSIGN_ALIASES.get(value, ()),
            standardization_status=PROSIGN_STANDARDIZATION_STATUS.get(value, STANDARDIZATION_UNSPECIFIED),
            transmission_form=TRANSMISSION_FORM_CONTINUOUS,
        )
        for value, code in PROSIGN_CODE_DICT.items()
    )
    entries.extend(
        MorseEntry(
            entry_id="procedural-signal:{}".format(value),
            code=code,
            value=PROCEDURAL_SIGNAL_DISPLAY_VALUES.get(value, value),
            namespace=NAMESPACE_PROCEDURAL_SIGNAL,
            kind=KIND_CONTROL,
            source_refs=PROCEDURAL_SIGNAL_SOURCE_REFS.get(value, ()),
            aliases=PROCEDURAL_SIGNAL_ALIASES.get(value, ()),
            standardization_status=PROCEDURAL_SIGNAL_STANDARDIZATION_STATUS.get(value, STANDARDIZATION_UNSPECIFIED),
            transmission_form=(
                TRANSMISSION_FORM_SINGLE_CHARACTER if value == "K"
                else TRANSMISSION_FORM_CONTINUOUS
            ),
        )
        for value, code in PROCEDURAL_SIGNAL_CODE_DICT.items()
    )
    entries.extend(
        MorseEntry(
            entry_id="historical-signal:{}".format(value),
            code=code,
            value=HISTORICAL_SIGNAL_DISPLAY_VALUES.get(value, value),
            namespace=NAMESPACE_HISTORICAL_SIGNAL,
            kind=KIND_CONTROL,
            source_refs=HISTORICAL_SIGNAL_SOURCE_REFS.get(value, ()),
            transmission_form=TRANSMISSION_FORM_CONTINUOUS,
        )
        for value, code in HISTORICAL_SIGNAL_CODE_DICT.items()
    )
    entries.extend(
        MorseEntry(
            entry_id="distress-signal:{}".format(value),
            code=code,
            value=DISTRESS_SIGNAL_DISPLAY_VALUES.get(value, value),
            namespace=NAMESPACE_DISTRESS_SIGNAL,
            kind=KIND_CONTROL,
            source_refs=DISTRESS_SIGNAL_SOURCE_REFS.get(value, ()),
            transmission_form=TRANSMISSION_FORM_CONTINUOUS,
        )
        for value, code in DISTRESS_SIGNAL_CODE_DICT.items()
    )
    entries.extend(AMATEUR_WABUN_ENTRIES)
    entries.extend(WABUN_REFERENCE_EXTENSION_ENTRIES)
    entries.extend(AMATEUR_WABUN_CONTROL_ENTRIES)
    entries.extend(AMATEUR_NUMERIC_ENTRIES)
    entries.extend(WABUN_ABBREVIATED_NUMERIC_ENTRIES)
    return MorseCatalog(entries)
