"""Pure Morse playback timing shared by the CLI and Tkinter sender.

The timing contract is expressed in dot units:
- dot tone: 1 unit
- dah tone: 3 units
- intra-character element gap: 1 unit
- inter-character gap: 3 units
- inter-word gap: 7 units

The encoded input uses "." and "-" for marks, "\\001" between letters,
and a single space between words.
"""

DEFAULT_DOT_DURATION_MS = 60
LETTER_SEPARATOR = "\\001"


def build_playback_events(sequence, dot_duration_ms=DEFAULT_DOT_DURATION_MS):
    """Return a validated list of (kind, duration_ms) playback events.

    No trailing silence is emitted after the final mark. Separators select
    the complete standard gap from the end of the preceding tone.
    """
    if not isinstance(sequence, str):
        raise TypeError("sequence must be str")
    if isinstance(dot_duration_ms, bool) or not isinstance(dot_duration_ms, int):
        raise TypeError("dot_duration_ms must be an integer")
    if dot_duration_ms <= 0:
        raise ValueError("dot_duration_ms must be greater than zero")

    allowed = {".", "-", LETTER_SEPARATOR, " "}
    if any(character not in allowed for character in sequence):
        raise ValueError("sequence contains an unsupported playback symbol")

    if sequence and sequence[0] in (LETTER_SEPARATOR, " "):
        raise ValueError("sequence cannot start with a separator")
    if sequence and sequence[-1] in (LETTER_SEPARATOR, " "):
        raise ValueError("sequence cannot end with a separator")

    for index, character in enumerate(sequence):
        if character in (LETTER_SEPARATOR, " "):
            if index == 0 or index == len(sequence) - 1:
                raise ValueError("separator must be between Morse characters")
            if sequence[index - 1] in (LETTER_SEPARATOR, " ") or sequence[index + 1] in (LETTER_SEPARATOR, " "):
                raise ValueError("separators cannot be adjacent")

    events = []
    for index, character in enumerate(sequence):
        if character not in (".", "-"):
            continue

        tone_duration = dot_duration_ms if character == "." else 3 * dot_duration_ms
        events.append(("tone", tone_duration))

        if index + 1 < len(sequence):
            next_character = sequence[index + 1]
            if next_character in (".", "-"):
                gap_units = 1
            elif next_character == LETTER_SEPARATOR:
                gap_units = 3
            else:
                gap_units = 7
            events.append(("silence", gap_units * dot_duration_ms))

    return events


def play_sequence(sequence, player, dot_duration_ms=DEFAULT_DOT_DURATION_MS):
    """Play a validated sequence through an object with tone/silence methods."""
    events = build_playback_events(sequence, dot_duration_ms)
    for kind, duration_ms in events:
        if kind == "tone":
            player.play_sine(duration_ms)
        else:
            player.play_silence(duration_ms)
