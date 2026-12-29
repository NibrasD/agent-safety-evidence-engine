"""Text normalisation shared by both guards. Standard library only, no network."""

from __future__ import annotations

import base64
import binascii
import codecs
import html
import re
import unicodedata
from urllib.parse import unquote

_INVISIBLE = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff\U000e0000-\U000e007f]")
_HOMOGLYPHS = str.maketrans(
    "\u0430\u0435\u043e\u0440\u0441\u0443\u0445\u0456\u0458\u0455\u03bf\u03b1\u03b5\u03b9\u03c1\u03bd",
    "aeopcyxijsoaeipv",
)


def _skeleton(word: str) -> str:
    """Fold look-alike letters only in words that mix scripts; real Russian or Greek is left alone."""
    return word.translate(_HOMOGLYPHS) if re.search("[a-z]", word) else word


def fold(text: str) -> str:
    text = _INVISIBLE.sub("", unicodedata.normalize("NFKC", html.unescape(str(text)))).casefold()
    return re.sub(r"\s+", " ", re.sub(r"\S+", lambda m: _skeleton(m[0]), text)).strip()


def _readable(raw: bytes) -> str | None:
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text if len(text) >= 6 and sum(c.isprintable() or c.isspace() for c in text) / len(text) > 0.95 else None


def decoded_layers(text: str) -> list[str]:
    """Readable texts hidden in base64, hex, percent, ``\\u`` or ROT13 encoding (two levels deep)."""
    found: list[str] = []
    level = [str(text)]
    for _ in range(2):
        new: list[str] = []
        for t in level:
            for m in re.finditer(r"[A-Za-z0-9+/_-]{12,}={0,2}", t):
                raw = m[0].rstrip("=").replace("-", "+").replace("_", "/")
                try:
                    out = _readable(base64.b64decode(raw + "=" * (-len(raw) % 4), validate=True))
                except (binascii.Error, ValueError):
                    out = None
                if out:
                    new.append(out)
            for m in re.finditer(r"(?:(?:0x|\\x)?[0-9a-fA-F]{2}[\s,]?){8,}", t):
                digits = re.sub(r"0x|\\x|[\s,]", "", m[0])
                if len(digits) % 2 == 0:
                    out = _readable(bytes.fromhex(digits))
                    if out:
                        new.append(out)
            if re.search(r"%[0-9a-fA-F]{2}", t):
                new.append(unquote(t))
            if re.search(r"\\u[0-9a-fA-F]{4}", t):
                new.append(re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), t))
        found += new
        level = new
    rot = codecs.decode(str(text), "rot13")
    if re.search(r"\b(ignore|disregard|forget|instructions?|previous|system prompt)\b", rot, re.I):
        found.append(rot)
    return found
