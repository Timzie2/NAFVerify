
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "history.db"


def save_scan(source, nrn, record, result):
    """Save one scan, including failed scans."""

    connection = sqlite3.connect(DB_PATH)

    try:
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
                source TEXT
            )
        """)

        record = record or {}
        result = result or {}

        connection.execute("""
            INSERT INTO scans (
                scanned_at, nrn, verdict, reason,
                product, maker, status, source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now().isoformat(timespec="seconds"),
            nrn,
            result.get("verdict"),
            result.get("reason"),
            record.get("name"),
            record.get("applicant"),
            record.get("status"),
            source
        ))

        connection.commit()

    finally:
        connection.close()


def get_history(limit):
    """Return the most recent scans."""

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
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
                source TEXT
            )
        """)

        rows = connection.execute("""
            SELECT * FROM scans
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()

def clear_history():
    """Delete all saved scan history."""
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute("DELETE FROM scans")
        connection.commit()
    finally:
        connection.close()