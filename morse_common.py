"""Shared, deliberately conservative Morse character model.

The model contains only mappings that agree between the current sender and
receiver implementations. Prosigns and disputed punctuation are excluded
from the ordinary character table.
"""

MORSE_CODE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".",
    "F": "..-.", "G": "--.", "H": "....", "I": "..", "J": ".---",
    "K": "-.-", "L": ".-..", "M": "--", "N": "-.", "O": "---",
    "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-",
    "U": "..-", "V": "...-", "W": ".--", "X": "-..-", "Y": "-.--",
    "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--",
    "4": "....-", "5": ".....", "6": "-....", "7": "--...",
    "8": "---..", "9": "----.",
    ",": "--..--", ".": ".-.-.-", "?": "..--..",
    "-": "-....-", "/": "-..-.",
}

# Internal token used to preserve a source line boundary until timing
# generation. It is not a Morse mark and is never sent as a literal character.
AA_PROSIGN = "\002"
LINE_END_MARKER = "  " + AA_PROSIGN

# Explicit textual substitutes for CW overline prosigns and application controls.
# Bracket notation represents the conventional CW source notation; it is not
# an application-invented prosign system. Multiple spellings may intentionally
# map to the same physical continuous signal.
INTERNATIONAL_SENDER_EXTENSION_CODES = {
    "(": "-.--.",
    ")": "-.--.-",
    "+": ".-.-.",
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

CONTROL_TOKEN_PATTERNS = {
    "[K]": ("-.-",),
    "[BT]": ("-...-",),
    "[BK]": ("-...-.-",),
    "[AR]": (".-.-.",),
    "[SK]": ("...-.-",),
    "[VA]": ("...-.-",),
    "[AS]": (".-...",),
    "[CT]": ("-.-.-",),
    "[KA]": ("-.-.-",),
    "[HH]": ("........",),
    "[KN]": ("-.--.",),
    "[CL]": ("-.-..-..",),
    "[SN]": ("...-.",),
    "[VE]": ("...-.",),
    "[INT]": ("..-.-",),
    "[AA]": (LINE_END_MARKER,),
}

# SOS is a distress signal, not a conventional prosign. Keep its input
# namespace separate while still allowing an explicit continuous send form.
DISTRESS_TOKEN_PATTERNS = {
    "[SOS]": ("...---...",),
}

# AA "All after" is an operational procedural signal. Keep it separate from
# [AA], which is the application's line-boundary control, despite sharing
# the same physical Morse pattern.
PROCEDURAL_SIGNAL_TOKEN_PATTERNS = {
    "[AA_ALL_AFTER]": (".-.-",),
}

INPUT_TOKEN_PATTERNS = dict(CONTROL_TOKEN_PATTERNS)
INPUT_TOKEN_PATTERNS.update(DISTRESS_TOKEN_PATTERNS)
INPUT_TOKEN_PATTERNS.update(PROCEDURAL_SIGNAL_TOKEN_PATTERNS)


class UnsupportedMorseCharacter(ValueError):
    """Raised when text contains a character outside the shared Morse model."""

    def __init__(self, character, index):
        self.character = character
        self.index = index
        super().__init__(
            "Unsupported Morse character {!r} at index {}".format(
                character, index
            )
        )


def encode_character(character):
    """Return the Morse pattern for one supported ordinary character."""
    if not isinstance(character, str) or len(character) != 1:
        raise ValueError("encode_character expects exactly one character")

    # ITU-R M.1677-1 specifies that the multiplication sign is sent as X;
    # normalize it for transmission without creating a separate Morse entry.
    if character == "×":
        return MORSE_CODE["X"]

    if character in INTERNATIONAL_SENDER_EXTENSION_CODES:
        return INTERNATIONAL_SENDER_EXTENSION_CODES[character]
    if not character.isascii():
        raise UnsupportedMorseCharacter(character, 0)
    if character == "=":
        # The equals sign is the normalized textual form of the BT signal.
        return "-...-"

    normalized = character.upper()
    try:
        return MORSE_CODE[normalized]
    except KeyError:
        raise UnsupportedMorseCharacter(character, 0)


def encode_text(text):
    """Encode text while preserving line boundaries as AA prosign tokens.

    A single ordinary space (and non-line ASCII whitespace such as tabs)
    represents a word boundary. Repeated, leading, and trailing word
    whitespace is collapsed or omitted.

    Each LF, CRLF, or CR line ending becomes one LINE_END_MARKER token. Consecutive
    line endings remain consecutive tokens, so blank lines are not discarded.
    Spaces adjacent to a line ending do not create an additional word gap.
    The returned list contains Morse patterns, the literal string " " as a
    word-boundary marker, and LINE_END_MARKER as a line-end marker.
    """
    if not isinstance(text, str):
        raise TypeError("text must be str")

    result = []
    pending_word_boundary = False
    index = 0

    while index < len(text):
        matched_control = next(
            (token for token in INPUT_TOKEN_PATTERNS
             if text.startswith(token, index)),
            None,
        )
        if matched_control is not None:
            if matched_control == "[AA]":
                pending_word_boundary = False
                result.append(LINE_END_MARKER)
            else:
                if pending_word_boundary:
                    result.append(" ")
                    pending_word_boundary = False
                result.extend(INPUT_TOKEN_PATTERNS[matched_control])
            index += len(matched_control)
            continue

        character = text[index]

        if character in ("\r", "\n"):
            pending_word_boundary = False
            result.append(LINE_END_MARKER)
            if character == "\r" and index + 1 < len(text) and text[index + 1] == "\n":
                index += 1
            index += 1
            continue

        if character in (" ", "\t", "\v", "\f"):
            if result and result[-1] != LINE_END_MARKER:
                pending_word_boundary = True
            index += 1
            continue

        if pending_word_boundary:
            result.append(" ")
            pending_word_boundary = False

        try:
            result.append(encode_character(character))
        except UnsupportedMorseCharacter:
            raise UnsupportedMorseCharacter(character, index)
        index += 1

    return result


def encode_playback_sequence(text, letter_separator="\001"):
    """Encode text into the token sequence consumed by the shared timing layer.

    Ordinary letters are separated by letter_separator; a literal space
    separates words. A source line ending is represented by LINE_END_MARKER,
    separated from adjacent tokens as one complete prosign. It is not encoded
    as two ordinary A characters or as two word gaps.
    """
    patterns = encode_text(text)
    sequence = []
    previous_was_token = False

    for pattern in patterns:
        if pattern == " ":
            sequence.append(" ")
            previous_was_token = False
            continue

        if previous_was_token:
            sequence.append(letter_separator)
        if pattern == LINE_END_MARKER:
            sequence.append(AA_PROSIGN)
        else:
            sequence.append(pattern)
        previous_was_token = True

    return "".join(sequence)
