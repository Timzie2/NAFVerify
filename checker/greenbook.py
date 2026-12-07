"""Look up a NAFDAC registration number (NRN) on Greenbook.

Greenbook's search table loads its rows from a JSON endpoint (Laravel
DataTables). We send the same request the website's search box sends.
Not an official API: one lookup per scan, cache results, never bulk-download.

Install: pip install requests

lookup(nrn) always returns a dict that includes "nrn":
    hit:      {"nrn", "found": True,  "name", "applicant", "status", "expiry"}
    no hit:   {"nrn", "found": False, "name": None, ...}
    failure:  {"nrn", "error": "message"}          -> verdict Unverifiable
    no number:{"nrn": None}                         -> verdict Unverifiable
Cached answers also carry "cached": True.

Checked on the live site (2026-12-07, A4-100811 and 03-6514):
  - "expiry_date" does come back (e.g. "2029-05-01"), so expiry is real.
  - "status" for a registered product is "Active".
  - names can contain HTML codes ("&amp;") and markers ("#", "**"): cleaned below.
"""
import html
import re
import sqlite3
import threading
import time
from pathlib import Path

import requests

URL = "https://greenbook.nafdac.gov.ng/"
HEADERS = {
    "X-Requested-With": "XMLHttpRequest",
    "Accept": "application/json",
    "User-Agent": "Group4-NAFDAC-Student-Project/1.0",
}
# Column order used by the Greenbook table; index 5 is the NAFDAC Reg. No.
COLUMNS = ["product_name", "category_name", "ingredient_name", "form_name",
           "strength", "NAFDAC", "applicant_name", "approval_date", "status"]
NRN_COL = COLUMNS.index("NAFDAC")  # 5

PAGE_SIZE = 50      # rows per request (was 10: the exact row could be missed)
MAX_PAGES = 3       # at most 150 "contains" matches are checked for the exact one
FOUND_MAX_AGE_DAYS = 7
NOT_FOUND_MAX_AGE_DAYS = 1   # short, so a newly registered product is not blocked for a week


def norm(nrn: str) -> str:
    return re.sub(r"\s+", "", nrn).upper()


def _clean(s):
    """'&amp;' -> '&', and drop Greenbook's '#' / '*' markers around names."""
    if s is None:
        return None
    return html.unescape(str(s)).strip().strip("#*").strip() or None


def _params(nrn: str, start: int = 0) -> dict:
    p = {"draw": 1, "start": start, "length": PAGE_SIZE}
    for i, name in enumerate(COLUMNS):
        p[f"columns[{i}][data]"] = name
        p[f"columns[{i}][name]"] = name
        p[f"columns[{i}][searchable]"] = "true"
        p[f"columns[{i}][orderable]"] = "false"
        p[f"columns[{i}][search][value]"] = nrn if i == NRN_COL else ""
        p[f"columns[{i}][search][regex]"] = "false"
    p["search[value]"] = ""
    p["search[regex]"] = "false"
    return p


# ---- SQLite cache -------------------------------------------------------
# One file next to this script, so the app and the tests share one cache no
# matter which folder they are started from. check_same_thread=False because
# Streamlit runs code in different threads; the lock keeps writes one at a time.
DB_PATH = Path(__file__).resolve().with_name("cache.db")
_db = None
_lock = threading.Lock()


def _conn():
    global _db
    if _db is None:
        _db = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        _db.execute("CREATE TABLE IF NOT EXISTS cache (nrn TEXT PRIMARY KEY, found INTEGER, "
                    "name TEXT, applicant TEXT, status TEXT, expiry TEXT, fetched REAL)")
    return _db


def _fetch_exact(nrn: str):
    """Return the exact Greenbook row for nrn, or None. Raises on network errors.

    Greenbook search is "contains" (04-64 also matches 04-6433), so we keep only
    the row whose NAFDAC number is exactly ours. If a full page comes back with
    no exact row, the next page is fetched, up to MAX_PAGES.
    """
    for page in range(MAX_PAGES):
        r = requests.get(URL, params=_params(nrn, start=page * PAGE_SIZE),
                         headers=HEADERS, timeout=15)
        r.raise_for_status()
        body = r.json()
        rows = body.get("data", []) or []
        for x in rows:
            if norm(str(x.get("NAFDAC") or "")) == nrn:
                return x
        total = body.get("recordsFiltered")
        seen = (page + 1) * PAGE_SIZE
        if len(rows) < PAGE_SIZE or (isinstance(total, int) and seen >= total):
            return None
    return None


def lookup(nrn: str, max_age_days: float = FOUND_MAX_AGE_DAYS) -> dict:
    """Return {'nrn', 'found': bool, ...} or {'nrn', 'error': msg}."""
    if not nrn or not str(nrn).strip():
        return {"nrn": None}                 # no number read -> verdict Unverifiable
    nrn = norm(str(nrn))
    db = _conn()
    with _lock:
        row = db.execute("SELECT found,name,applicant,status,expiry,fetched FROM cache "
                         "WHERE nrn=?", (nrn,)).fetchone()
    if row:
        age_limit = max_age_days if row[0] else min(max_age_days, NOT_FOUND_MAX_AGE_DAYS)
        if time.time() - row[5] < age_limit * 86400:
            return {"nrn": nrn, "found": bool(row[0]), "name": row[1], "applicant": row[2],
                    "status": row[3], "expiry": row[4], "cached": True}
    try:
        x = _fetch_exact(nrn)
    except (requests.RequestException, ValueError) as e:
        return {"nrn": nrn, "error": str(e)}          # -> verdict UNVERIFIABLE
    if x:
        out = {"nrn": nrn, "found": True, "name": _clean(x.get("product_name")),
               "applicant": _clean(x.get("applicant_name")), "status": _clean(x.get("status")),
               "expiry": _clean(x.get("expiry_date"))}
    else:
        out = {"nrn": nrn, "found": False, "name": None, "applicant": None,
               "status": None, "expiry": None}
    with _lock:
        db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?,?,?,?,?)",
                   (nrn, int(out["found"]), out["name"], out["applicant"],
                    out["status"], out["expiry"], time.time()))
        db.commit()
    return out


if __name__ == "__main__":
    for n in ["03-6514", "04-6433"]:
        print(n, lookup(n))
