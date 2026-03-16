from __future__ import annotations

import re
from typing import Any

_EXCEL_ESCAPE_RE = re.compile(r"_x([0-9a-fA-F]{4})_")
_INLINE_SPACE_RE = re.compile(r"[^\S\n]+")
_PADDED_NEWLINE_RE = re.compile(r"[^\S\n]*\n[^\S\n]*")


def clean_excel_text(value: Any) -> str | None:
    if value is None:
        return None

    text = str(value)

    def replace_excel_escape(match: re.Match[str]) -> str:
        codepoint = int(match.group(1), 16)
        if codepoint in {0x000A, 0x000D}:
            return "\n"
        if codepoint == 0x0009:
            return "\t"
        if 32 <= codepoint <= 0x10FFFF:
            return chr(codepoint)
        return " "

    text = _EXCEL_ESCAPE_RE.sub(replace_excel_escape, text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _PADDED_NEWLINE_RE.sub("\n", text)
    text = _INLINE_SPACE_RE.sub(" ", text)
    text = text.strip()
    return text or None
