"""Typed Morse code catalog and ambiguity-preserving candidate resolution.

This module is deliberately data-driven: it does not define or guess any
Japanese Wabun code assignments. Entries can be added only with separately
verified mapping data and provenance.
"""

from dataclasses import dataclass
from typing import Iterable, Optional, Tuple


NAMESPACE_INTERNATIONAL = "INTERNATIONAL"
NAMESPACE_AMATEUR_NUMERIC = "AMATEUR_NUMERIC"
NAMESPACE_WABUN_ABBREVIATED_NUMERIC = "WABUN_ABBREVIATED_NUMERIC"
NAMESPACE_WABUN = "WABUN"
NAMESPACE_PROSIGN = "PROSIGN"
NAMESPACE_PROCEDURAL_SIGNAL = "PROCEDURAL_SIGNAL"
# Legacy name retained for callers; these entries are International extensions, not receive-only features.
NAMESPACE_INTERNATIONAL_EXTENSION = "INTERNATIONAL_EXTENSION"
NAMESPACE_RECEIVER_ONLY = NAMESPACE_INTERNATIONAL_EXTENSION
NAMESPACE_APPLICATION_CONTROL = "APPLICATION_CONTROL"
NAMESPACE_DISTRESS_SIGNAL = "DISTRESS_SIGNAL"
NAMESPACE_HISTORICAL_SIGNAL = "HISTORICAL_SIGNAL"

KIND_CHARACTER = "CHARACTER"
KIND_NUMBER = "NUMBER"
KIND_SYMBOL = "SYMBOL"
KIND_DAKUTEN = "DAKUTEN"
KIND_HANDAKUTEN = "HANDAKUTEN"
KIND_CONTROL = "CONTROL"

PROFILE_JP_LEGAL = "JP_LEGAL"  # archival reference only; never an operating profile
PROFILE_AMATEUR_WABUN = "AMATEUR_WABUN"
PROFILE_AMATEUR_NUMERIC = "AMATEUR_NUMERIC"
PROFILE_WABUN_ABBREVIATED_NUMERIC = "WABUN_ABBREVIATED_NUMERIC"
PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC = "AMATEUR_WABUN_ABBREVIATED_NUMERIC"
PROFILE_AMATEUR_JOINED = "AMATEUR_JOINED"
PROFILE_AMATEUR_JOINED_EXTENDED = "AMATEUR_JOINED_EXTENDED"

# Operating data is independent of the statutory transcription.
PROFILE_INHERITS = {
    PROFILE_AMATEUR_WABUN: (),
    PROFILE_AMATEUR_NUMERIC: (),
    PROFILE_WABUN_ABBREVIATED_NUMERIC: (),
    PROFILE_AMATEUR_WABUN_ABBREVIATED_NUMERIC: (
        PROFILE_AMATEUR_WABUN,
        PROFILE_WABUN_ABBREVIATED_NUMERIC,
    ),
    PROFILE_AMATEUR_JOINED: (PROFILE_AMATEUR_WABUN, PROFILE_AMATEUR_NUMERIC),
    PROFILE_AMATEUR_JOINED_EXTENDED: (
        PROFILE_AMATEUR_JOINED,
        PROFILE_AMATEUR_WABUN,
        PROFILE_AMATEUR_NUMERIC,
    ),
}

STATUS_CONFIRMED = "CONFIRMED"
STATUS_AMBIGUOUS = "AMBIGUOUS"
STATUS_UNKNOWN = "UNKNOWN"

STANDARDIZATION_UNSPECIFIED = "UNSPECIFIED"
STANDARDIZATION_ITU_SIGNAL = "ITU_SIGNAL_LISTED"
STANDARDIZATION_ABBREVIATION_ONLY = "ABBREVIATION_STANDARDIZED_NOT_PROSIGN"
STANDARDIZATION_NOT_BY_REGULATORS = "NOT_STANDARDIZED_BY_REGULATORS"
STANDARDIZATION_SOURCE_DEPENDENT = "SOURCE_DEPENDENT_OPERATING_PRACTICE"

TRANSMISSION_FORM_UNSPECIFIED = "UNSPECIFIED"
TRANSMISSION_FORM_CONTINUOUS = "CONTINUOUS_SIGNAL"
TRANSMISSION_FORM_LETTER_SPACED = "LETTER_SPACED_SEQUENCE"
TRANSMISSION_FORM_SINGLE_CHARACTER = "SINGLE_CHARACTER"


def _require_nonempty_string(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} must be a non-empty string".format(field_name))
    return value


def _string_tuple(values, field_name):
    if isinstance(values, str):
        raise TypeError("{} must be an iterable of strings, not str".format(field_name))
    try:
        result = tuple(values)
    except TypeError:
        raise TypeError("{} must be iterable".format(field_name))
    for value in result:
        _require_nonempty_string(value, field_name)
    if len(set(result)) != len(result):
        raise ValueError("{} must not contain duplicates".format(field_name))
    return result


@dataclass(frozen=True)
class SourceRef:
    """A concrete provenance pointer into one source document."""

    source_id: str
    table: str
    locator: str
    verification_status: str = "unconfirmed"

    def __post_init__(self):
        _require_nonempty_string(self.source_id, "source_id")
        _require_nonempty_string(self.table, "table")
        _require_nonempty_string(self.locator, "locator")
        _require_nonempty_string(self.verification_status, "verification_status")


@dataclass(frozen=True)
class MorseEntry:
    """One semantic candidate for a physical Morse code sequence.

    Duplicate code values are intentional. entry_id is the unique identity;
    source references are provenance only and never establish candidate
    priority or confidence.
    """

    entry_id: str
    code: str
    value: str
    namespace: str
    kind: str
    profile_ids: Tuple[str, ...] = ()
    state_constraints: Tuple[str, ...] = ()
    source_refs: Tuple[SourceRef, ...] = ()
    aliases: Tuple[str, ...] = ()
    standardization_status: str = STANDARDIZATION_UNSPECIFIED
    transmission_form: str = TRANSMISSION_FORM_SINGLE_CHARACTER

    def __post_init__(self):
        _require_nonempty_string(self.entry_id, "entry_id")
        _require_nonempty_string(self.code, "code")
        if any(mark not in ".-" for mark in self.code):
            raise ValueError("code must contain only '.' and '-'")
        _require_nonempty_string(self.value, "value")
        _require_nonempty_string(self.namespace, "namespace")
        _require_nonempty_string(self.kind, "kind")
        object.__setattr__(self, "profile_ids", _string_tuple(self.profile_ids, "profile_ids"))
        object.__setattr__(self, "state_constraints", _string_tuple(self.state_constraints, "state_constraints"))
        refs = tuple(self.source_refs)
        if any(not isinstance(ref, SourceRef) for ref in refs):
            raise TypeError("source_refs must contain SourceRef instances")
        object.__setattr__(self, "source_refs", refs)
        object.__setattr__(self, "aliases", _string_tuple(self.aliases, "aliases"))
        _require_nonempty_string(self.standardization_status, "standardization_status")
        _require_nonempty_string(self.transmission_form, "transmission_form")


@dataclass(frozen=True)
class CandidateResolution:
    """Both the complete candidate set and the separately filtered view."""

    raw_code: str
    original_candidates: Tuple[MorseEntry, ...]
    filtered_candidates: Tuple[MorseEntry, ...]
    active_namespaces: Optional[Tuple[str, ...]]
    active_profile: Optional[str]
    active_state: Optional[str]
    status: str


@dataclass(frozen=True)
class PhysicalDecodeTrace:
    """Physical receive sequence kept separate from interpreted text.

    interpreted_text remains unset until an explicit interpretation or
    synthesis layer supplies it. No dakuten/handakuten composition occurs here.
    """

    physical_code_sequence: Tuple[str, ...]
    resolutions: Tuple[CandidateResolution, ...]
    interpreted_text: Optional[str] = None

    def __post_init__(self):
        codes = tuple(self.physical_code_sequence)
        resolutions = tuple(self.resolutions)
        if len(codes) != len(resolutions):
            raise ValueError("each physical code must have one resolution")
        if any(code != result.raw_code for code, result in zip(codes, resolutions)):
            raise ValueError("resolution raw_code must match physical sequence")
        object.__setattr__(self, "physical_code_sequence", codes)
        object.__setattr__(self, "resolutions", resolutions)
        if self.interpreted_text is not None and not isinstance(self.interpreted_text, str):
            raise TypeError("interpreted_text must be str or None")


class MorseCatalog:
    """Catalog with ambiguity-preserving lookup."""

    def __init__(self, entries: Iterable[MorseEntry] = ()):
        self.entries = tuple(entries)
        if any(not isinstance(entry, MorseEntry) for entry in self.entries):
            raise TypeError("entries must contain MorseEntry instances")
        entry_ids = [entry.entry_id for entry in self.entries]
        if len(set(entry_ids)) != len(entry_ids):
            raise ValueError("entry_id values must be unique")
        by_code = {}
        for entry in self.entries:
            by_code.setdefault(entry.code, []).append(entry)
        self._by_code = {code: tuple(items) for code, items in by_code.items()}

    def candidates_for(self, code):
        """Return every candidate for code without choosing a winner."""
        _require_nonempty_string(code, "code")
        if any(mark not in ".-" for mark in code):
            raise ValueError("code must contain only '.' and '-'")
        return self._by_code.get(code, ())

    def resolve(
        self,
        code,
        active_namespaces=None,
        active_profile=None,
        active_state=None,
    ):
        """Resolve a code while preserving pre-filter and post-filter candidates."""
        original = self.candidates_for(code)
        namespaces = None
        if active_namespaces is not None:
            namespaces = _string_tuple(active_namespaces, "active_namespaces")
        if active_profile is not None:
            _require_nonempty_string(active_profile, "active_profile")
        if active_state is not None:
            _require_nonempty_string(active_state, "active_state")

        applicable_profiles = None
        if active_profile is not None:
            applicable_profiles = set((active_profile,) + PROFILE_INHERITS.get(active_profile, ()))

        filtered = tuple(
            entry for entry in original
            if (namespaces is None or entry.namespace in namespaces)
            and (applicable_profiles is None or not entry.profile_ids
                 or any(profile in applicable_profiles for profile in entry.profile_ids))
            and (active_state is None or not entry.state_constraints or active_state in entry.state_constraints)
        )
        if not filtered:
            status = STATUS_UNKNOWN
        elif len(filtered) == 1:
            status = STATUS_CONFIRMED
        else:
            status = STATUS_AMBIGUOUS

        return CandidateResolution(
            raw_code=code,
            original_candidates=original,
            filtered_candidates=filtered,
            active_namespaces=namespaces,
            active_profile=active_profile,
            active_state=active_state,
            status=status,
        )

    def trace(self, physical_code_sequence, active_namespaces=None,
              active_profile=None, active_state=None):
        """Create a physical trace without composing marks or choosing text."""
        codes = tuple(physical_code_sequence)
        resolutions = tuple(
            self.resolve(code, active_namespaces, active_profile, active_state)
            for code in codes
        )
        return PhysicalDecodeTrace(codes, resolutions)
