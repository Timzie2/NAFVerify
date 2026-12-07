"""=== PART B1 === extract_nrn.py

extract_nrn(text) -> NAFDAC number (str) or None

Takes the raw text an OCR engine read off a pack photo and returns the
NAFDAC registration number in clean form, e.g. "A4-9566".
Handles OCR slips: O/0, I/1, odd dashes, spaces around the dash.
"""
import re

# Every dash-like character OCR engines produce.
DASHES = "-\u2013\u2014\u2212\u2010\u2011_~"

# Letters OCR often confuses with digits.
TO_DIGIT = str.maketrans({"O": "0", "I": "1", "L": "1", "|": "1",
                          "S": "5", "B": "8", "Z": "2"})

# Two chunks joined by a dash: prefix (2-3 chars) and serial (4-6 chars).
# OCR sometimes drops the dash or reads it as a dot ("A4 9566", "A4.9566"), so a
# single space/tab or a dot is also accepted, but only as a weaker match: any
# candidate with a real dash wins over it. A line break never joins two chunks.
CANDIDATE = re.compile(
    rf"(?<![A-Z0-9])([A-Z0-9|]{{2,3}})"
    rf"(?:\s*([{re.escape(DASHES)}])\s*|[ \t]*\.[ \t]*|[ \t]+)"
    rf"([A-Z0-9|]{{4,6}})(?![A-Z0-9])"
)
LABELS = ("NAFDAC", "NRN", "REG")


def _fix(prefix: str, serial: str):
    """Repair one candidate. Return 'PREFIX-SERIAL' or None if it cannot be valid."""
    first, rest = prefix[0], prefix[1:]
    if first in "OI|":                 # NRN letters are never O or I, so this is a digit
        first = first.translate(TO_DIGIT)
    rest = rest.translate(TO_DIGIT)
    serial = serial.translate(TO_DIGIT)
    if not (rest.isdigit() and serial.isdigit()):
        return None
    if first.isdigit() and len(rest) != 1:   # all-digit prefix is exactly 2 digits (04)
        return None
    return f"{first}{rest}-{serial}"


def _looks_like_date(nrn: str) -> bool:
    """12-2025 is an expiry date, not a NAFDAC number."""
    prefix, serial = nrn.split("-")
    return (prefix.isdigit() and 1 <= int(prefix) <= 12
            and len(serial) == 4 and serial.startswith(("19", "20")))


# Units that follow a dose, e.g. "B12 1000 MCG" is a dose, not a NAFDAC number.
UNITS = re.compile(r"\s*(MG|MCG|ΜG|UG|G|ML|L|IU|KG|MMOL|%|TAB|CAP)\b")


def _plausible_without_dash(nrn: str, after: str) -> bool:
    """A space/dot-joined candidate with no NAFDAC label nearby is kept only if it
    starts with a letter (A4 9566) and is not a dose followed by a unit."""
    return nrn[0].isalpha() and not UNITS.match(after)


def extract_nrn(text):
    if not text:
        return None
    t = text.upper()
    found = []
    for m in CANDIDATE.finditer(t):
        nrn = _fix(m.group(1), m.group(3))
        if nrn is None:
            continue
        near_label = any(lab in t[max(0, m.start() - 25):m.start()] for lab in LABELS)
        if _looks_like_date(nrn) and not near_label:
            continue
        no_dash = m.group(2) is None
        if no_dash and not near_label and not _plausible_without_dash(nrn, t[m.end():]):
            continue
        # labelled first, then real dash before space/dot, then earliest
        found.append((not near_label, no_dash, m.start(), nrn))
    return min(found)[-1] if found else None


if __name__ == "__main__":
    print(extract_nrn("NAFDAC Reg. No: A4 - 9566  EXP 12-2025"))
