"""Compact glyph templates for the build-book step numerals.

The scanned books print top-level step markers in a consistent heavy sans-serif.
OCR sometimes drops those isolated numerals from the layout result, so the image
fallback compares connected dark glyphs with these normalized 40x60 templates.
The templates were sampled once from clean numerals in the source books.
"""

from __future__ import annotations

import base64
from functools import lru_cache

import numpy as np

_TEMPLATE_WIDTH = 40
_TEMPLATE_HEIGHT = 60

# Row-major bitmaps, packed with numpy.packbits and base64-encoded.
_TEMPLATES: dict[str, str] = {
    "0": (
        "AAB/AAAAB//gAAA///wAAH///wAA////gAH////AA////+AH////8Af////4D/+Af/gf/AAf"
        "/B/4AA/8P/AAB/4/8AAH/n/gAAP+f+AAAf9/wAAB/3/AAAH/f4AAAf//gAAA//+AAAD//4AA"
        "AP//gAAA//+AAAD//4AAAP//gAAA//+AAAD//4AAAP//gAAA//+AAAD//4AAAP//gAAA//+A"
        "AAD//4AAAP//gAAA//+AAAD//4AAAP//gAAA//+AAAD//4AAAP//gAAA/3+AAAD/f4AAAf9/"
        "wAAB/3/AAAH/f+AAAf9/4AAD/z/wAAf+P/AAB/4f+AAP/h/8AD/8D/8Af/wP/+f/+Af////w"
        "A////+AB////4AD////AAH///wAAH//8AAAH//AA"
    ),
    "1": (
        "AAAA//8AAAP//wAAH///AAB///8AAP///wAD////AB////8Af////wD/////A/////8f////"
        "/3/////////8f/////B/////4H////8Af////AB////wAH///8AAf///gAB///gAAH//8AAA"
        "f//AAAB//wAAAH//AAAAf/8AAAB//wAAAH//AAAAf/8AAAB//wAAAH//AAAAf/8AAAB//wAA"
        "AH//AAAAf/8AAAB//wAAAH//AAAAf/8AAAB//wAAAH//AAAAf/8AAAB//wAAAH//AAAAf/8A"
        "AAB//wAAAH//AAAAf/8AAAB//wAAAH//AAAAf/8AAAB//wAAAH//AAAAf/8AAAB//wAAAH//"
        "AAAAf/8AAAB//wAAAH//AAAAf/8AAAB//wAAAH//"
    ),
    "2": (
        "AAA/gAAAA//4AAAf//+AAH///8AB////4AP////4B/////wP/////B/////+H/+Af/4//AAf"
        "/z/4AA//f/AAB/9/4AAD///AAAP/P8AAAf8PgAAB/weAAAH/AQAAAf8AAAAB/wAAAAH/AAAA"
        "Af8AAAAB/wAAAAP/AAAAA/8AAAAD/wAAAAf/AAAAB/8AAAAP/gAAAB/+AAAAf/wAAAD/+AAA"
        "Af/wAAAD/+AAAAf/wAAAD/+AAAA//wAAAH/+AAAA//wAAAH/+AAAA//wAAAH/+AAAA//wAAA"
        "H/+AAAA//wAAAH/+AAAA//wAAAH/+AAAA//wAAAH/+AAAA//gAAAH/8AAAA//////z//////"
        "P/////8//////z//////P/////8//////z//////"
    ),
    "3": (
        "P/////4//////j/////+P/////4//////j/////+P/////4//////gAAAA/+AAAAD/4AAAAf"
        "/AAAAD/4AAAAf/AAAAD/4AAAAf/AAAAB/8AAAAP/gAAAB/8AAAAP/gAAAB/8AAAAP/gAAAB/"
        "8AAAAP/wAAAB/+AAAAH/4AAAAf//gAAB///AAAH//+AAAf//+AAB///8AAH///4AAP///gAA"
        "AD//AAAAD/8AAAAH/wAAAAP/AAAAAf8AAAAB/wAAAAH/AAAAAf8AAAAB/wAAAAH/AQAAAf8H"
        "gAAB/w+AAAH/P8AAAf//wAAB///gAAP///AAB/9/+AAP/z/8AB//P/8Af/4f/////h/////8"
        "D/////gH////8AP////gAP///8AAP//+AAAP//gA"
    ),
    "4": (
        "AAAD/wAAAAf+AAAAD/4AAAAP/AAAAB/8AAAAH/gAAAA/+AAAAD/wAAAAf/AAAAB/4AAAAP/g"
        "AAAB/8AAAAH/wAAAAf+AAAAD/4AAAAf/AAAAB/8AAAAH/gAAAA/+AAAAD/wAAAAf+AAAAB/4"
        "AAAAP/AAAAA/8AAAAH/gAAAA/+AAAAD/wAAAAf/AAAAB/4AAAAP/gAAAA/8AAAAH/wB/gAf+"
        "AH+AD/4Af4AP/AB/gB/8AH+AH/gAf4A/+AB/gD/wAH+Af/AAf4B/4AB/gP/gAP+A////////"
        "////////////////////////////////////////////////////AAAA/4AAAAB/gAAAAH+A"
        "AAAAf4AAAAB/gAAAAH+AAAAAf4AAAAB/gAAAAH+A"
    ),
    "5": (
        "Af////wB/////AH////8Af////wB/////AP////8A/////wD/////AP/AAAAA/4AAAAD/gAA"
        "AAP+AAAAA/4AAAAH/gAAAAf+AAAAB/4AAAAH/AAAAAf8AAAAB/wAAAAH/AAAAAf8AAAAB/wA"
        "AAAH/AAAAAf//4AAB////AAH////wAf////gD/////AP////+A/////8D/////4P/////gAA"
        "AD//AAAAD/8AAAAD/wAAAAP/AAAAAf8AAAAB/wAAAAH/AAAAAP8AAAAA/wAAAAD/AAAAAP8B"
        "gAAA/weAAAD/H8AAAf9/4AAB///wAAP/f/AAA/9/+AAH/z/+AA/+P/+AP/4f/////A/////8"
        "B/////gD////8AH////gAP///8AAP///AAAP//gA"
    ),
    "6": (
        "AAAf+AAAAD/4AAAAf/gAAAB/8AAAAP/gAAAA/+AAAAH/wAAAAf/AAAAD/4AAAAf/AAAAB/8A"
        "AAAP/gAAAA/+AAAAH/wAAAA/+AAAAD/4AAAAf/AAAAB/4AAAAP/gAAAA/8AAAAH/34AAA///"
        "8AAD///+AAf///+AB////8AP////4A/////wH/////g//////D//AP/8P/4AP/x/+AAP/n/w"
        "AAf+f+AAB/5/wAAD/3/AAAP//8AAAf//wAAB///AAAH//8AAAf//wAAB///AAAH//8AAAf//"
        "wAAB///AAAH//8AAAf//wAAB///AAAH/f8AAAf9/wAAD/3/gAAP/P+AAB/5/8AAH/j/4AA/+"
        "P/4AH/wf/wD//A/////4D/////gH////8AP////g"
    ),
    "7": (
        "////////////////////////////////////////////////////////////AAAAA/8AAAAD"
        "/wAAAAf+AAAAB/4AAAAP/gAAAA/8AAAAD/wAAAAf/AAAAD/4AAAAP/gAAAA/8AAAAD/wAAAA"
        "f+AAAAB/4AAAAP/AAAAB/8AAAAH/wAAAAf+AAAAD/4AAAAP/gAAAA/8AAAAH/gAAAAf+AAAA"
        "D/4AAAAP/AAAAB/8AAAAH/wAAAA/+AAAAD/4AAAAP/AAAAB/8AAAAH/wAAAA/+AAAAD/wAAA"
        "Af/AAAAB/8AAAAP/wAAAA/+AAAAD/wAAAAf/AAAAB/8AAAAP/gAAAA/+AAAAH/wAAAAf/AAA"
        "AD/8AAAAP/gAAAA/+AAAAH/4AAAAf/AAAAB/4AAA"
    ),
    "8": (
        "AAB+AAAAB//wAAA///4AAP///4AB////wAP////gB/////AP////+A//wf/4H/4AP/wf+AAf"
        "/D/wAA/8P/AAB/4/4AAH/j/gAAP+P+AAA/4/4AAD/j/gAAP+P+AAA/4/4AAD/j/gAAP+P/AA"
        "B/wf8AAH/B/4AA/4D/wAP/gP/wB/8Af////wA////+AB////gAB///8AAP///4AD////4Af/"
        "///wD/////gf/AA//D/wAA/+P+AAB/5/4AAD/3/AAAP/f4AAAf//gAAB//+AAAH//4AAAf//"
        "gAAB//+AAAH//4AAAf//wAAB///AAAH/f+AAA/9/8AAH/3/4AB/+P/4Af/4//8H//h/////8"
        "D/////gH////8AP////gAf///8AAf///AAAf//gA"
    ),
    "9": (
        "AAA8AAAAA//gAAAf//wAAH///wAA////gAP////gB/////AP////8A/////4H/8A//wf/gA/"
        "/D/4AA/+P/AAB/5/4AAD/n/gAAP/f8AAA/9/wAAB/3/AAAH//8AAAf//wAAB///AAAH//8AA"
        "Af//wAAB///AAAH//8AAAf9/wAAB/3/AAAH/f8AAA/9/wAAD/3/gAAf/P/AAD/4/+AAf/j/8"
        "AD/+H//j//wP/////A/////4B/////gD////8AD////gAH///+AAD///wAAB/f+AAAAB/4AA"
        "AAP/AAAAB/8AAAAP/gAAAA/8AAAAH/wAAAA/+AAAAD/wAAAAf+AAAAD/4AAAAP/gAAAB/8AA"
        "AAH/gAAAA/+AAAAH/wAAAA//AAAAD/4AAAAP/AAA"
    ),
}


@lru_cache(maxsize=1)
def digit_templates() -> dict[str, np.ndarray]:
    """Return normalized binary glyph templates keyed by digit."""
    templates: dict[str, np.ndarray] = {}
    for digit, encoded in _TEMPLATES.items():
        packed = base64.b64decode(encoded)
        bits = np.unpackbits(np.frombuffer(packed, dtype=np.uint8))
        templates[digit] = bits.reshape(_TEMPLATE_HEIGHT, _TEMPLATE_WIDTH).astype(bool)
    return templates
