"""Existing receiver-side Morse character mappings.

This module is deliberately independent of Tkinter and audio dependencies so
that the receiver's actual character table can be tested without hardware.
"""

MORSE_CODE_DICT = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
    'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
    'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
    'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
    'Y': '-.--', 'Z': '--..',
    '1': '.----', '2': '..---', '3': '...--', '4': '....-', '5': '.....',
    '6': '-....', '7': '--...', '8': '---..', '9': '----.', '0': '-----',
    ',': '--..--', '.': '.-.-.-', '?': '..--..', '/': '-..-.', '-': '-....-',
    '(': '-.--.', ')': '-.--.-', '=': '-...-', '+': '.-.-.', '@': '.--.-.',
}

# Retained as a compatibility mapping for code that imports the old name.
REVERSE_MORSE_CODE_DICT = {
    pattern: character for character, pattern in MORSE_CODE_DICT.items()
}


# Prosign patterns are decoded separately from ordinary characters.
# AA is rendered as a line break, not as the two letters A and A.
PROSIGN_CODE_DICT = {"AA": ".-.-"}
PROSIGN_DECODE_DICT = {pattern: "\n" for pattern in PROSIGN_CODE_DICT.values()}
