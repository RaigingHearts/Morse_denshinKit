"""Shared, deliberately conservative Morse character model.

The model contains only mappings that agree between the current sender and
receiver implementations. Prosigns and disputed punctuation are excluded.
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
    """Return the Morse pattern for one supported character."""
    if not isinstance(character, str) or len(character) != 1:
        raise ValueError("encode_character expects exactly one character")

    if not character.isascii():
        raise UnsupportedMorseCharacter(character, 0)

    normalized = character.upper()
    try:
        return MORSE_CODE[normalized]
    except KeyError:
        raise UnsupportedMorseCharacter(character, 0)


def encode_text(text):
    """Encode text into character patterns, using one space per word boundary.

    ASCII whitespace is treated as a word boundary. Repeated, leading, and
    trailing whitespace is collapsed or omitted. The returned list contains
    Morse patterns and the literal string " " as a word-boundary marker.
    """
    if not isinstance(text, str):
        raise TypeError("text must be str")

    result = []
    pending_word_boundary = False

    for index, character in enumerate(text):
        if character.isspace():
            if result:
                pending_word_boundary = True
            continue

        if pending_word_boundary:
            result.append(" ")
            pending_word_boundary = False

        try:
            result.append(encode_character(character))
        except UnsupportedMorseCharacter:
            raise UnsupportedMorseCharacter(character, index)

    return result



def encode_playback_sequence(text, letter_separator="\\001"):
    """Encode text into the legacy flat sequence consumed by the audio players.

    The sequence uses letter_separator between ordinary characters and a
    literal space for a word boundary. Timing and audio output remain the
    responsibility of the existing sender implementations.
    """
    patterns = encode_text(text)
    sequence = []
    previous_was_character = False

    for pattern in patterns:
        if pattern == " ":
            sequence.append(" ")
            previous_was_character = False
            continue

        if previous_was_character:
            sequence.append(letter_separator)
        sequence.append(pattern)
        previous_was_character = True

    return "".join(sequence)
