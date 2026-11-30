import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS voice_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_note_id TEXT NOT NULL UNIQUE,
    transcript TEXT NOT NULL,
    language TEXT NOT NULL,
    intents TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS shelf_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name TEXT NOT NULL,
    product_key TEXT NOT NULL,
    reason TEXT NOT NULL,
    active_cycle INTEGER NOT NULL DEFAULT 1,
    restocked_at TEXT,
    UNIQUE (product_key, reason)
);
CREATE TABLE IF NOT EXISTS demand_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id INTEGER NOT NULL REFERENCES voice_notes(id) ON DELETE CASCADE,
    shelf_id INTEGER NOT NULL REFERENCES shelf_items(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    cycle INTEGER NOT NULL,
    occurred_on TEXT NOT NULL,
    customer_count INTEGER NOT NULL,
    requested_quantity REAL,
    requested_unit TEXT,
    substitute_accepted TEXT,
    missed_count INTEGER,
    UNIQUE (note_id, position)
);
CREATE INDEX IF NOT EXISTS demand_by_shelf ON demand_entries(shelf_id, cycle, occurred_on);
CREATE TABLE IF NOT EXISTS promises (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id INTEGER NOT NULL REFERENCES voice_notes(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    customer_name TEXT NOT NULL,
    product_name TEXT NOT NULL,
    product_key TEXT NOT NULL,
    quantity REAL,
    unit TEXT,
    due_date TEXT,
    due_time TEXT,
    suggested_reminder_time TEXT NOT NULL,
    reminder_time TEXT,
    status TEXT NOT NULL,
    UNIQUE (note_id, position)
);
CREATE INDEX IF NOT EXISTS promises_by_product ON promises(product_key, status, due_date);
CREATE TABLE IF NOT EXISTS restock (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shelf_id INTEGER NOT NULL UNIQUE REFERENCES shelf_items(id) ON DELETE CASCADE,
    order_quantity REAL,
    order_unit TEXT,
    selected INTEGER NOT NULL DEFAULT 1,
    order_status TEXT NOT NULL DEFAULT 'draft',
    sent_at TEXT
);
"""


@contextmanager
def connect(path: Path, *, write: bool = False):
    db = sqlite3.connect(path, timeout=8)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def initialize(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as db:
        db.executescript(SCHEMA)
