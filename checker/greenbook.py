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
DB_PATH = Path(__file__).resolve().with_name("cache_v2.db")
_db = None
_lock = threading.Lock()


def _conn():
    global _db

    if _db is None:
        _db = sqlite3.connect(
            str(DB_PATH),
            check_same_thread=False
        )

        _db.execute("""
            CREATE TABLE IF NOT EXISTS cache (
                nrn TEXT PRIMARY KEY,
                found INTEGER,
                name TEXT,
                applicant TEXT,
                status TEXT,
                expiry TEXT,
                category TEXT,
                ingredients TEXT,
                strength TEXT,
                dosage_form TEXT,
                composition TEXT,
                pack_size TEXT,
                route TEXT,
                description TEXT,
                approval_date TEXT,
                manufacturer_id TEXT,
                smpc_url TEXT,
                fetched REAL
            )
        """)

        _db.commit()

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
    """Retrieve and cache detailed Greenbook registration information."""

    if not nrn or not str(nrn).strip():
        return {"nrn": None}

    nrn = norm(str(nrn))

    # Map internal field names to Greenbook response fields
    field_mapping = {
        "name": "product_name",
        "applicant": "applicant_name",
        "status": "status",
        "expiry": "expiry_date",
        "category": "category_name",
        "ingredients": "ingredient_name",
        "strength": "strength",
        "dosage_form": "form_name",
        "composition": "composition",
        "pack_size": "pack_size",
        "route": "route_name",
        "description": "product_description",
        "approval_date": "approval_date",
        "manufacturer_id": "manufacturer_id",
        "smpc_url": "smpc"
    }

    fields = list(field_mapping.keys())

    # Retrieve existing cached record
    with _lock:
        db = _conn()

        row = db.execute(
            f"SELECT found, {', '.join(fields)}, fetched "
            "FROM cache WHERE nrn = ?",
            (nrn,)
        ).fetchone()

    # Return cached record if it is still valid
    if row:
        age_limit = (
            max_age_days
            if row[0]
            else min(max_age_days, NOT_FOUND_MAX_AGE_DAYS)
        )

        if time.time() - row[-1] < age_limit * 86400:
            return {
                "nrn": nrn,
                "found": bool(row[0]),
                **dict(zip(fields, row[1:-1])),
                "cached": True
            }

    # Retrieve fresh Greenbook information
    try:
        x = _fetch_exact(nrn)

    except (requests.RequestException, ValueError) as e:
        return {
            "nrn": nrn,
            "error": str(e)
        }

    # Build detailed registration record
    out = {
        "nrn": nrn,
        "found": x is not None
    }

    for field, source_field in field_mapping.items():
        out[field] = (
            _clean(x.get(source_field))
            if x is not None
            else None
        )

    # Prepare database columns and values
    columns = [
        "nrn",
        "found",
        *fields,
        "fetched"
    ]

    values = [
        nrn,
        int(out["found"]),
        *[out[field] for field in fields],
        time.time()
    ]

    placeholders = ", ".join(["?"] * len(columns))

    # Save detailed record to cache
    with _lock:
        db.execute(
            f"INSERT OR REPLACE INTO cache "
            f"({', '.join(columns)}) "
            f"VALUES ({placeholders})",
            values
        )

        db.commit()

    return out


if __name__ == "__main__":
    for n in ["03-6514", "04-6433"]:
        print(n, lookup(n))
