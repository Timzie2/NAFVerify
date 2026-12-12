import json
import sqlite3

from datetime import datetime
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "history.db"


# =========================================
# INITIALIZE AND MIGRATE DATABASE
# =========================================

def initialize_database(connection):

    connection.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scanned_at TEXT,
            nrn TEXT,
            verdict TEXT,
            reason TEXT,
            product TEXT,
            maker TEXT,
            status TEXT,
            source TEXT,
            verification_data TEXT
        )
    """)

    columns = {
        row[1]
        for row in connection.execute(
            "PRAGMA table_info(scans)"
        ).fetchall()
    }

    # Preserve existing scan history records.
    if "verification_data" not in columns:

        connection.execute("""
            ALTER TABLE scans
            ADD COLUMN verification_data TEXT
        """)

    connection.commit()


# =========================================
# SAVE SCAN
# =========================================

def save_scan(source, nrn, record, result):
    """Save one scan, including verification evidence."""

    connection = sqlite3.connect(DB_PATH)

    try:

        initialize_database(connection)

        record = record or {}
        result = result or {}

        verification_data = json.dumps(
            result,
            ensure_ascii=False
        )

        connection.execute("""
            INSERT INTO scans (
                scanned_at,
                nrn,
                verdict,
                reason,
                product,
                maker,
                status,
                source,
                verification_data
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(
                timespec="seconds"
            ),
            nrn,
            result.get("verdict"),
            result.get("reason"),
            record.get("name"),
            record.get("applicant"),
            record.get("status"),
            source,
            verification_data
        ))

        connection.commit()

    finally:

        connection.close()


# =========================================
# GET SCAN HISTORY
# =========================================

def get_history(limit):
    """Return the most recent scan summaries."""

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    try:

        initialize_database(connection)

        rows = connection.execute("""
            SELECT
                id,
                scanned_at,
                nrn,
                verdict,
                reason,
                product,
                maker,
                status,
                source
            FROM scans
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]

    finally:

        connection.close()


# =========================================
# GET INDIVIDUAL SCAN DETAILS
# =========================================

def get_scan_details(scan_id):
    """Retrieve one complete verification result."""

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    try:

        initialize_database(connection)

        row = connection.execute("""
            SELECT *
            FROM scans
            WHERE id = ?
        """, (scan_id,)).fetchone()

        if row is None:
            return None

        scan = dict(row)

        raw_data = scan.get("verification_data")

        if raw_data:

            try:

                scan["verification_data"] = json.loads(
                    raw_data
                )

            except (json.JSONDecodeError, TypeError):

                scan["verification_data"] = None

        else:

            scan["verification_data"] = None

        return scan

    finally:

        connection.close()


# =========================================
# CLEAR SCAN HISTORY
# =========================================

def clear_history():
    """Delete all saved scan history."""

    connection = sqlite3.connect(DB_PATH)

    try:

        initialize_database(connection)

        connection.execute(
            "DELETE FROM scans"
        )

        connection.commit()

    finally:

        connection.close()