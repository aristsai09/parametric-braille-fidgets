"""Uncontracted six-dot Latin letters and integer sequences, read from the front."""

ALPHABET = dict(zip("abcdefghijklmnopqrstuvwxyz", (
    (1,), (1,2), (1,4), (1,4,5), (1,5), (1,2,4), (1,2,4,5),
    (1,2,5), (2,4), (2,4,5), (1,3), (1,2,3), (1,3,4),
    (1,3,4,5), (1,3,5), (1,2,3,4), (1,2,3,4,5), (1,2,3,5),
    (2,3,4), (2,3,4,5), (1,3,6), (1,2,3,6), (2,4,5,6),
    (1,3,4,6), (1,3,4,5,6), (1,3,5,6))))
NUMBER = (3,4,5,6)
CAPITAL = (6,)
LETTER = (5,6)


def encode(text):
    """Encode letters, spaces, and integers; reject unsupported punctuation/scripts."""
    if not isinstance(text, str) or not text or not text.strip():
        raise ValueError("Text must contain a letter or integer")
    cells, numeric = [], False
    for char in text:
        if char in "0123456789":
            if not numeric:
                cells.append(NUMBER)
            cells.append(ALPHABET["jabcdefghi"[int(char)]])
            numeric = True
        elif char in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ":
            if numeric and char.lower() in "abcdefghij":
                cells.append(LETTER)
            if char.isupper():
                cells.append(CAPITAL)
            cells.append(ALPHABET[char.lower()])
            numeric = False
        elif char == " ":
            cells.append(())
            numeric = False
        else:
            raise ValueError(f"Unsupported character {char!r}; use Latin letters, digits and spaces")
    return [list(cell) for cell in cells]
