"""Pure Morse playback timing shared by the CLI and Tkinter sender.

The timing contract is expressed in dot units:
- dot tone: 1 unit
- dah tone: 3 units
- intra-character element gap: 1 unit
- inter-character gap: 3 units
- inter-word gap: 7 units

The encoded input uses "." and "-" for marks, "\\001" between ordinary
characters/prosigns, a single space between words, and morse_common.AA_PROSIGN
for an indivisible AA prosign token.
"""

from morse_common import AA_PROSIGN

DEFAULT_DOT_DURATION_MS = 60
LETTER_SEPARATOR = "\\001"
AA_PROSIGN_PATTERN = ".-.-"


def _parse_sequence(sequence):
    """Split a playback sequence into Morse tokens and their separators."""
    if not sequence:
        return [], []

    tokens = []
    separators = []
    current = None

    for character in sequence:
        if character in (LETTER_SEPARATOR, " "):
            if current is None or current == "":
                raise ValueError("separators must occur between Morse tokens")
            tokens.append(current)
            separators.append(character)
            current = None
        elif character == AA_PROSIGN:
            if current is not None:
                raise ValueError("AA prosign must be a complete Morse token")
            current = AA_PROSIGN
        elif character in (".", "-"):
            if current == AA_PROSIGN:
                raise ValueError("AA prosign cannot contain external Morse marks")
            if current is None:
                current = ""
            current += character
        else:
            raise ValueError("sequence contains an unsupported playback symbol")

    if current is None or current == "":
        raise ValueError("sequence cannot end with a separator")
    tokens.append(current)

    return tokens, separators


def build_playback_events(sequence, dot_duration_ms=DEFAULT_DOT_DURATION_MS):
    """Return a validated list of (kind, duration_ms) playback events.

    AA_PROSIGN is expanded to its four Morse marks as one token: the normal
    one-unit element gaps remain inside AA, but no character gap is inserted
    between its A-like halves. Separators before and after AA use the normal
    character/word spacing rules. No trailing silence follows the last token.
    """
    if not isinstance(sequence, str):
        raise TypeError("sequence must be str")
    if isinstance(dot_duration_ms, bool) or not isinstance(dot_duration_ms, int):
        raise TypeError("dot_duration_ms must be an integer")
    if dot_duration_ms <= 0:
        raise ValueError("dot_duration_ms must be greater than zero")

    tokens, separators = _parse_sequence(sequence)
    events = []

    for token_index, token in enumerate(tokens):
        pattern = AA_PROSIGN_PATTERN if token == AA_PROSIGN else token

        for mark_index, mark in enumerate(pattern):
            tone_duration = (
                dot_duration_ms if mark == "." else 3 * dot_duration_ms
            )
            events.append(("tone", tone_duration))

            if mark_index + 1 < len(pattern):
                events.append(("silence", dot_duration_ms))

        if token_index + 1 < len(tokens):
            separator = separators[token_index]
            gap_units = 3 if separator == LETTER_SEPARATOR else 7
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
