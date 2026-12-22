"""Tokens for .rrl files. Money literals are integer cents (500_00)."""

from dataclasses import dataclass

from .errors import RrlError

PUNCT = set("{}[](),:=+-*/<>.")


@dataclass
class Token:
    kind: str  # IDENT, NUMBER, STRING, TEXT, PUNCT, EOF
    text: str
    line: int
    col: int
    offset: int

    @property
    def end(self) -> int:
        return self.offset + len(self.text)


def tokenize(source: str, path: str) -> list[Token]:
    tokens: list[Token] = []
    i, line, col = 0, 1, 1
    lines = source.splitlines()

    def fail(message: str, at_line: int, at_col: int, fix: str) -> RrlError:
        text = lines[at_line - 1] if at_line <= len(lines) else ""
        return RrlError(path, at_line, message, fix, text, at_col, 1)

    while i < len(source):
        ch = source[i]
        if ch in " \t\r":
            i, col = i + 1, col + 1
            continue
        if ch == "\n":
            i, line, col = i + 1, line + 1, 1
            continue
        if ch == "#":
            while i < len(source) and source[i] != "\n":
                i += 1
            continue
        start, start_col = i, col
        if source.startswith('"""', i):
            j = source.find('"""', i + 3)
            if j < 0:
                raise fail("unterminated explain block", line, col, 'close the block with """.')
            text = source[i : j + 3]
            tokens.append(Token("TEXT", text, line, start_col, start))
            line += text.count("\n")
            col = len(text.rsplit("\n", 1)[-1]) + 1 if "\n" in text else col + len(text)
            i = j + 3
            continue
        if ch == '"':
            j = source.find('"', i + 1)
            if j < 0 or "\n" in source[i:j]:
                raise fail("unterminated string", line, col, 'close the string with ".')
            text = source[i : j + 1]
            tokens.append(Token("STRING", text, line, start_col, start))
            i, col = j + 1, col + len(text)
            continue
        if ch.isdigit():
            j = i
            while j < len(source) and (source[j].isdigit() or source[j] == "_"):
                j += 1
            if j + 1 < len(source) and source[j] == "." and source[j + 1].isdigit():
                j += 1
                while j < len(source) and source[j].isdigit():
                    j += 1
            text = source[i:j]
            tokens.append(Token("NUMBER", text, line, start_col, start))
            i, col = j, col + len(text)
            continue
        if ch.isalpha() or ch == "_":
            j = i
            while j < len(source) and (source[j].isalnum() or source[j] == "_"):
                j += 1
            # A possessive rides on its word (the mark's window, in
            # a total block); a lone apostrophe is still an error.
            if (
                j + 1 < len(source)
                and source[j] == "'"
                and source[j + 1] == "s"
                and not (j + 2 < len(source) and (source[j + 2].isalnum() or source[j + 2] == "_"))
            ):
                j += 2
            text = source[i:j]
            tokens.append(Token("IDENT", text, line, start_col, start))
            i, col = j, col + len(text)
            continue
        two = source[i : i + 2]
        if two in ("=>", "==", "<=", ">=", "..", "->"):
            tokens.append(Token("PUNCT", two, line, start_col, start))
            i, col = i + 2, col + 2
            continue
        if ch in PUNCT:
            tokens.append(Token("PUNCT", ch, line, start_col, start))
            i, col = i + 1, col + 1
            continue
        raise fail(
            f"unexpected character {ch!r}", line, col, "remove it; .rrl has no character like that."
        )
    tokens.append(Token("EOF", "", line, col, len(source)))
    return tokens
