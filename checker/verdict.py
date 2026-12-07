"""verdict(record, text): turn a Greenbook record plus pack OCR text into a verdict.

Owner: Group B, Member 2.

RETURN SHAPE (agreed with Group C; do not change without telling the group)
---------------------------------------------------------------------------
verdict() always returns a dict with exactly these keys:

    {
        "verdict":     "Verified" | "Mismatch" | "Not found" | "Unverifiable",
        "reason":      str,          # one plain sentence a shopper can read
        "nrn":         str | None,   # the NAFDAC number the verdict is about
        "name_score":  float | None, # 0-100, product name vs pack text (None if not compared)
        "maker_score": float | None, # 0-100, maker vs pack text (None if not compared)
        "compared":    bool,         # False when the pack text was not compared
    }

Group C: show "reason" on the result screen. When "compared" is False and the
record was found (the user typed the number, so there is no pack text), show
the Greenbook record and say clearly that the pack text was not checked.

INPUT (accepted loosely, so other groups' output plugs in without changes)
--------------------------------------------------------------------------
record: what lookup() returns. Normally
    hit:      {"nrn", "found": True, "name", "applicant", "status", "expiry"}
    no hit:   {"nrn", "found": False, ...}
    failure:  {"nrn", "error": "message"}
  Also accepted: None, a list of records (first is used), other key names
  (product_name, applicant_name, maker, manufacturer, expiry_date, NAFDAC,
  nafdac_no, ...), any capitalisation, and "found" as text ("yes", "true", "1").
text: the OCR text. Also accepted: None, bytes, a list of lines, EasyOCR output
  [(box, text, confidence), ...], PaddleOCR nested lists, or a dict with "text".
  "" means the number was typed.

If anything unexpected still gets through, verdict() returns Unverifiable
instead of crashing. It never returns Verified by accident.

DECISION ORDER (first rule that fires wins)
-------------------------------------------
1. A known fake number (in the record or anywhere in the pack text)
                                        -> Mismatch (even if Greenbook was unreachable)
2. Record has "error" / no usable record -> Unverifiable
3. found is False                       -> Not found
4. Status is a bad one (expired, suspended, cancelled, ...) or the
   expiry date has passed               -> Mismatch
   Status missing or not recognised     -> Unverifiable (never guess Verified)
5. No pack text (typed number)          -> Unverifiable, compared=False
   Pack text too short to compare       -> Unverifiable
6. Name score >= NAME_VERIFIED          -> Verified
7. Name score <  NAME_MISMATCH          -> Mismatch
8. Anything in between                  -> Unverifiable
Safety rule: when in doubt, never return Verified.

THRESHOLDS
----------
Evidence so far (2026-12-07): the group's 8 real pack photos, read by RapidOCR
(read_text.py), checked against live Greenbook records. The number was read right on
all 8, but only 2 are on Greenbook (5 are food/drink, and Avrocof syrup A4-4552 is a
medicine that is missing too), so the sample is small:
  genuine Chemal pack        name 100.0  maker 100.0  -> Verified
  genuine Nasodyne pack      name  81.8  maker 100.0  -> Verified (via NAME_WITH_MAKER)
    (photo shows "NASODYNE" and the maker, but not the word "Expectorant")
  Fidson pack vs Chemal      name  48.5  maker  38.5  -> Mismatch
  same medicine, other brand name  84.4  maker  85.3  -> Unverifiable (brand word fails)
  Chemal pack, brand hidden  name  90.5  maker 100.0  -> Unverifiable (brand word fails)
The brand word check (BRAND_MATCH) is what stops a different brand of the same
medicine from passing; the whole-name score alone does not.

STILL PROVISIONAL. Confirm or adjust once Group A's
labelled photos are in: run tune_thresholds.py on genuine packs and on deliberately
wrong pairings, then pick cut-offs that keep Verified for bad packs at zero.
Write the chosen numbers and the reason here, for example:
    "NAME_VERIFIED = 88: highest wrong-pairing score was 81, lowest genuine 90 (n=50)."
"""

from __future__ import annotations

import html
import re
import string
import unicodedata
from datetime import date, datetime

from rapidfuzz import fuzz

# ---------------------------------------------------------------- settings

FAKE_NRNS = {"04-6433", "A4-9566", "A11-100025"}

NAME_VERIFIED = 85   # name score at or above this: the name is clearly on the pack
NAME_MISMATCH = 60   # name score below this: the pack is clearly a different product
MAKER_MATCH = 80     # maker score at or above this counts as "maker matches"
BRAND_MATCH = 80     # the first word of the name (the brand) must score this for Verified
NAME_WITH_MAKER = 75 # name score enough for Verified when brand AND maker both match
MIN_TEXT_CHARS = 8   # fewer letters/digits than this: too little text to compare

# Status words, matched as parts of words in any capitalisation, so "Active",
# "ACTIVE", "Approved", "Registration expired" all work. Bad words are checked
# first, so "Inactive" and "Not approved" count as bad. Member 1 records the
# real values Greenbook returns (plan, point 7); add any new ones here.
BAD_STATUS_WORDS = (
    "inactive", "not active", "not approved", "unapproved", "unregistered",
    "deregistered", "not registered", "invalid", "expir", "suspend", "cancel",
    "revok", "withdraw", "laps", "banned", "recall", "reject", "terminat", "delist",
    "disapprov",
)
# Renewal in progress: Greenbook really uses "Ongoing Renewal" (seen 2026-12-07 on
# A11-1162, whose expiry date had passed). The product stays registered while NAFDAC
# processes the renewal, so a passed expiry date is NOT a Mismatch for these.
RENEWAL_STATUS_WORDS = ("renewal", "renewing")
# Words that mean "not decided yet": checked before the active words, so
# "Pending approval" is not read as approved. Result: Unverifiable.
UNSURE_STATUS_WORDS = (
    "pending", "review", "await", "applied", "application", "processing",
    "not listed", "unlisted", "unknown", "provisional", "in progress",
)
ACTIVE_STATUS_WORDS = (
    "active", "approv", "registered", "valid", "current", "renew", "granted",
)

# Company words removed from the maker before comparing.
COMPANY_WORDS = {
    "ltd", "limited", "plc", "nig", "nigeria", "inc", "incorporated",
    "co", "company", "corp", "corporation", "llc", "pvt", "private",
    "intl", "international", "the", "and",
}

# Other names the other groups might use for each field.
KEY_ALIASES = {
    "nrn": ("nrn", "nafdac", "nafdac_no", "nafdac_number", "nafdac_reg_no",
            "reg_no", "registration_number", "number"),
    "found": ("found", "exists", "is_found"),
    "name": ("name", "product_name", "product", "brand_name"),
    "applicant": ("applicant", "applicant_name", "maker", "manufacturer",
                  "company", "holder"),
    "status": ("status", "registration_status", "reg_status"),
    "expiry": ("expiry", "expiry_date", "expires", "expiration", "expiration_date"),
    "error": ("error", "err", "exception"),
}

ALLOWED_VERDICTS = ("Verified", "Mismatch", "Not found", "Unverifiable")

# --------------------------------------------------------------- helpers

_PUNCT = str.maketrans({c: " " for c in string.punctuation})
_DASHES = re.compile(r"[‐-―−﹘﹣－]")


def _clean(s) -> str:
    """Lowercase, strip accents and punctuation, collapse spaces."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().translate(_PUNCT)
    return " ".join(s.split())


def _clean_maker(s) -> str:
    return " ".join(w for w in _clean(s).split() if w not in COMPANY_WORDS)


def _to_text(x) -> str:
    """Whatever the OCR step hands over, return one plain string."""
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if isinstance(x, (bytes, bytearray)):
        return x.decode("utf-8", errors="ignore")
    if isinstance(x, dict):
        # rec_texts / res: PaddleOCR 3.x result format
        for k in ("text", "ocr_text", "full_text", "rec_texts", "rec_text", "res", "result"):
            if k in x:
                return _to_text(x[k])
        return " ".join(_to_text(v) for v in x.values())
    if isinstance(x, (list, tuple, set)):
        # Keep only the words: drops EasyOCR/PaddleOCR boxes and confidence numbers.
        return " ".join(t for t in (_to_text(v) for v in x) if t)
    return ""  # numbers, boxes, unknown objects carry no pack text


def _to_record(r) -> dict:
    """Whatever lookup hands over, return a dict with our standard keys."""
    if r is None:
        return {}
    if isinstance(r, (list, tuple)):
        dicts = [x for x in r if isinstance(x, dict)]
        return _to_record(dicts[0]) if dicts else {}
    if isinstance(r, str):           # someone passed just the number
        return {"nrn": r}
    if not isinstance(r, dict):
        r = getattr(r, "__dict__", {}) or {}
    raw = {str(k).strip().lower().replace(" ", "_").replace("-", "_"): v
           for k, v in r.items()}
    out = {}
    for std, names in KEY_ALIASES.items():
        for n in names:
            if n in raw:
                out[std] = raw[n]
                break
    return out


def _to_found(v, rec: dict):
    """True / False / None (unknown) from whatever 'found' looks like."""
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("true", "yes", "y", "1", "found"):
            return True
        if s in ("false", "no", "n", "0", "not found", "none", ""):
            return False
    if v is None and rec.get("name"):
        return True                  # no "found" key, but a product name came back
    return None


def _norm_nrn(s) -> str | None:
    """Same form as norm() in greenbook.py: uppercase, no spaces, hyphen kept."""
    if not s or not isinstance(s, (str, int)):
        return None
    s = _DASHES.sub("-", str(s))
    return re.sub(r"\s+", "", s).upper() or None


def _fake_in_text(text: str) -> str | None:
    """Look for a known fake number anywhere in the pack text, allowing OCR slips."""
    t = _DASHES.sub("-", text or "").upper()
    slip = {"0": "[0O]", "1": "[1IL|]", "5": "[5S]", "8": "[8B]", "2": "[2Z]"}
    for fake in FAKE_NRNS:
        prefix, digits = fake.split("-")
        p = "".join(slip.get(c, c) for c in prefix)
        d = "".join(slip.get(c, c) for c in digits)
        if re.search(rf"(?<![A-Z0-9]){p}\s*[-.\s_]?\s*{d}(?![0-9])", t):
            return fake
    return None


def _status_kind(status) -> str:
    """'bad', 'renewal', 'active' or 'unknown'."""
    s = _clean(status)
    if not s:
        return "unknown"
    if any(w in s for w in BAD_STATUS_WORDS):
        return "bad"
    if any(w in s for w in RENEWAL_STATUS_WORDS):
        return "renewal"
    if any(w in s for w in UNSURE_STATUS_WORDS):
        return "unknown"
    if any(w in s for w in ACTIVE_STATUS_WORDS):
        return "active"
    return "unknown"


def _score(needle: str, haystack: str) -> float:
    """How well needle (name or maker) appears in a noisy block of pack text.

    partial_ratio finds the best-matching substring, so a short name inside a long
    OCR block still scores high. token_set_ratio helps when words are reordered.
    """
    if not needle or not haystack:
        return 0.0
    return round(max(fuzz.partial_ratio(needle, haystack),
                     fuzz.token_set_ratio(needle, haystack)), 1)


# Words that say nothing about which product it is. Left out of the word check.
FILLER_WORDS = {
    "and", "with", "for", "the", "of", "in", "per", "each",
    "tablet", "tablets", "tabs", "tab", "caplet", "caplets", "capsule", "capsules",
    "caps", "syrup", "suspension", "injection", "infusion", "cream", "ointment",
    "gel", "drops", "oral", "solution", "powder", "sachet", "film", "coated",
    "uncoated", "dispersible", "mg", "mcg", "ml", "g", "iu", "usp", "bp", "ip", "ph",
}


def _key_words(s: str) -> list[str]:
    """Product-identifying words, in order: 'Chemal Artemether and Lumefantrine
    Tablets 80 mg/480 mg' -> ['chemal', 'artemether', 'lumefantrine']."""
    s = re.sub(r"(?<=\d)(?=[a-z])|(?<=[a-z])(?=\d)", " ", _clean(s))
    return [w for w in s.split()
            if len(w) >= 3 and not w.isdigit() and w not in FILLER_WORDS]


def _word_scores(name: str, pack: str) -> list[float]:
    """For each key word of the name, how well it appears on the pack (0-100).

    Real packs print the name in pieces on different lines, so the whole-name
    score can be low on a genuine pack. Comparing word by word fixes that. Each
    word is compared with each pack word and with each pair of neighbouring pack
    words joined (OCR often glues words: 'coatedtablet').
    """
    words = _key_words(name)
    toks = re.sub(r"(?<=\d)(?=[a-z])|(?<=[a-z])(?=\d)", " ", pack).split()
    choices = toks + [a + b for a, b in zip(toks, toks[1:])]
    if not words or not choices:
        return []
    return [max(fuzz.ratio(w, c) for c in choices) for w in words]


def _name_score(name: str, pack: str) -> tuple[float, bool]:
    """(score 0-100, brand word found). The brand is the first key word."""
    whole = _score(name, pack)
    per_word = _word_scores(name, pack)
    if not per_word:
        return whole, whole >= NAME_VERIFIED
    words = round(sum(per_word) / len(per_word), 1)
    return max(whole, words), per_word[0] >= BRAND_MATCH


def _display(s) -> str:
    """Greenbook text tidied for the shopper: '&amp;' -> '&', no '#' or '**'."""
    return html.unescape(str(s or "")).strip().strip("#*").strip()


_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d.%m.%Y",
                 "%d %B %Y", "%d %b %Y", "%B %d, %Y", "%b %d, %Y", "%B %d %Y",
                 "%b %d %Y", "%m/%Y", "%b %Y", "%B %Y")


def _parse_expiry(value) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    s = " ".join(str(value).replace("T", " ").split())
    for candidate in (s, s[:10]):
        for fmt in _DATE_FORMATS:
            try:
                return datetime.strptime(candidate, fmt).date()
            except ValueError:
                pass
    return None  # unreadable expiry: do not act on it


def _result(verdict: str, reason: str, nrn=None, name_score=None,
            maker_score=None, compared=False) -> dict:
    assert verdict in ALLOWED_VERDICTS, verdict
    return {
        "verdict": verdict,
        "reason": reason,
        "nrn": nrn,
        "name_score": name_score,
        "maker_score": maker_score,
        "compared": compared,
    }


# ------------------------------------------------------------------ main

def verdict(record, text, today: date | None = None) -> dict:
    """Decide Verified / Mismatch / Not found / Unverifiable. See module docstring.

    `today` exists only so tests can fix the date; the app never passes it.
    """
    try:
        return _verdict(record, text, today)
    except Exception:  # noqa: BLE001  never crash the app, never guess Verified
        try:
            nrn = _norm_nrn(_to_record(record).get("nrn"))
            fake = nrn if nrn in FAKE_NRNS else _fake_in_text(_to_text(text))
        except Exception:  # noqa: BLE001
            nrn = fake = None
        if fake:
            return _result("Mismatch",
                           f"The number {fake} is on NAFDAC's known fake list. "
                           "Do not use this product.", nrn=fake)
        return _result("Unverifiable",
                       "Something went wrong while checking this pack, so it could "
                       "not be verified. Please try again.", nrn=nrn)


def _verdict(record, text, today) -> dict:
    record = _to_record(record)
    text = _to_text(text)
    nrn = _norm_nrn(record.get("nrn"))

    # 1. Known fake list, before anything else: the looked-up number, or any
    #    fake number printed anywhere on the pack.
    fake = nrn if nrn in FAKE_NRNS else _fake_in_text(text)
    if fake:
        return _result("Mismatch",
                       f"The number {fake} is on NAFDAC's known fake list. Do not use this product.",
                       nrn=fake)

    # 2. No number at all, Greenbook unreachable, or no usable record.
    if not record or set(record) <= {"nrn"} and not nrn:
        return _result("Unverifiable",
                       "No NAFDAC number could be read from the pack. Take a clearer photo "
                       "of the number, or type it in.", nrn=None)
    found = _to_found(record.get("found"), record)
    if record.get("error"):
        return _result("Unverifiable",
                       "The NAFDAC Greenbook registry could not be reached, so this pack "
                       "could not be checked. Try again later.", nrn=nrn)
    if found is None:
        return _result("Unverifiable",
                       "The Greenbook result for this number could not be read, so this "
                       "pack could not be checked. Try again.", nrn=nrn)

    # 3. Not on Greenbook.
    this_number = nrn or "this number"
    if not found:
        # Greenbook is incomplete (about 9,200 products in Dec 2026). From the group's
        # 8 genuine shop photos only 2 were on it: missing were food/drinks (Quaker
        # A8-110199, Aquafina A1-3121, Viju A8-0682, Golden Penny 01-5796) and even
        # medicines (Avrocof syrup A4-4552). So "Not found" must not say "fake".
        return _result("Not found",
                       f"{'The number ' + nrn if nrn else 'This number'} is not on the "
                       "NAFDAC Greenbook. Greenbook does not list every product (food and "
                       "drinks are often missing), so this does not prove it is fake. If it "
                       "is a medicine, ask a pharmacist or check with NAFDAC before using it.",
                       nrn=nrn)

    # 4. Registration status and expiry.
    raw_status = record.get("status")
    kind = _status_kind(raw_status)
    if kind == "bad":
        return _result("Mismatch",
                       f'Greenbook lists this product\'s registration as "{raw_status}", '
                       "so it should not be on sale.", nrn=nrn)
    expiry = _parse_expiry(record.get("expiry"))
    if kind != "renewal" and expiry and expiry < (today or date.today()):
        return _result("Mismatch",
                       f"This product's NAFDAC registration expired on {expiry:%d %B %Y}.",
                       nrn=nrn)
    note = (" Its registration renewal is in progress at NAFDAC."
            if kind == "renewal" else "")
    if kind not in ("active", "renewal"):
        shown = f'"{raw_status}"' if _clean(raw_status) else "not listed"
        return _result("Unverifiable",
                       f"Greenbook lists this product's registration status as {shown}, "
                       "so it could not be confirmed as active.", nrn=nrn)

    name = _clean(_display(record.get("name")))
    maker = _clean_maker(_display(record.get("applicant")))
    reg = _display(record.get("name")) or "this product"
    if _display(record.get("applicant")):
        reg += f" by {_display(record['applicant'])}"

    # 5. Is there pack text to compare?
    pack = _clean(text)
    if not pack:
        return _result("Unverifiable",
                       f"Greenbook lists {this_number} as {reg}. The pack text was not compared, "
                       "so check that the pack says the same.", nrn=nrn)
    if not name:
        return _result("Unverifiable",
                       "Greenbook has no product name for this number, so the pack could "
                       "not be compared.", nrn=nrn)
    if len(pack.replace(" ", "")) < MIN_TEXT_CHARS:
        return _result("Unverifiable",
                       "Too little text could be read from the pack. Take a clearer, "
                       "closer photo of the label.", nrn=nrn)

    name_score, brand_found = _name_score(name, pack)
    maker_score = _score(maker, pack) if maker else None
    scored = dict(nrn=nrn, name_score=name_score, maker_score=maker_score, compared=True)

    # 6. Name clearly on the pack, including the brand word. A slightly lower name
    #    score is enough when the maker also clearly matches.
    maker_ok = maker_score is not None and maker_score >= MAKER_MATCH
    if brand_found and (name_score >= NAME_VERIFIED
                        or (maker_ok and name_score >= NAME_WITH_MAKER)):
        if maker_score is not None and maker_score >= MAKER_MATCH:
            return _result("Verified",
                           f"This pack matches the Greenbook record: {reg}.{note}", **scored)
        return _result("Verified",
                       f"The product name matches the Greenbook record ({reg}). "
                       f"The maker's name could not be read on the pack.{note}", **scored)

    # 7. Name clearly absent.
    if name_score < NAME_MISMATCH:
        return _result("Mismatch",
                       f"The pack text does not match the registered product. "
                       f"Greenbook says {this_number} is {reg}.", **scored)

    # 8. Middle band: not sure, so not Verified.
    return _result("Unverifiable",
                   f"The pack text only partly matches {reg}. Take a clearer photo of "
                   "the product name and try again.", **scored)
