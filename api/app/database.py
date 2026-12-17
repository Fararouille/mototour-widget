"""
Database access layer for the IONOS Mototour Widget API.

SQLite implementation with a MongoDB-compatible interface
so routes can use find, distinct, count_documents, etc.
"""
from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, List, Optional, Tuple

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS admins (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS programs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    slug            TEXT NOT NULL UNIQUE,
    package_code    TEXT UNIQUE,
    description     TEXT,
    duration_days   INTEGER DEFAULT 0,
    duration_nights INTEGER DEFAULT 0,
    base_price      REAL DEFAULT 0,
    insurance_price REAL DEFAULT 0,
    passenger_price REAL DEFAULT 0,
    image           TEXT,
    active          INTEGER DEFAULT 1,
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS motorcycles (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      INTEGER NOT NULL,
    brand           TEXT NOT NULL,
    model           TEXT NOT NULL,
    year            INTEGER,
    cc              INTEGER,
    storage_capacity REAL DEFAULT 0,
    image           TEXT,
    price_per_day   REAL DEFAULT 0,
    available       INTEGER DEFAULT 1,
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS hotels (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      INTEGER NOT NULL,
    stop_id         INTEGER,
    name            TEXT NOT NULL,
    stars           INTEGER DEFAULT 3,
    location        TEXT,
    image           TEXT,
    price_per_night REAL DEFAULT 0,
    available       INTEGER DEFAULT 1,
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS stops (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      INTEGER NOT NULL,
    location        TEXT NOT NULL,
    day_from        INTEGER DEFAULT 1,
    day_to          INTEGER DEFAULT 1,
    sort_order      INTEGER DEFAULT 0,
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS activities (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      INTEGER NOT NULL,
    name            TEXT NOT NULL,
    description     TEXT,
    included        INTEGER DEFAULT 1,
    extra_price     REAL DEFAULT 0,
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS dates (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      INTEGER NOT NULL,
    start_date      TEXT NOT NULL,
    end_date        TEXT NOT NULL,
    available_spots INTEGER DEFAULT 20,
    price_override  REAL,
    active          INTEGER DEFAULT 1,
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS top_cases (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      INTEGER NOT NULL,
    liters          REAL DEFAULT 0,
    price           REAL DEFAULT 0,
    active          INTEGER DEFAULT 1,
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS valises (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      INTEGER NOT NULL,
    liters          REAL DEFAULT 0,
    price           REAL DEFAULT 0,
    active          INTEGER DEFAULT 1,
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS helmets (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      INTEGER NOT NULL,
    size            TEXT NOT NULL,
    price           REAL DEFAULT 0,
    active          INTEGER DEFAULT 1,
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS bookings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      INTEGER NOT NULL,
    date_id         INTEGER,
    motorcycle_id   INTEGER,
    top_case_id     INTEGER,
    valise_id       INTEGER,
    helmet_id       INTEGER,
    passenger_count INTEGER DEFAULT 0,
    insurance_accepted INTEGER DEFAULT 0,
    hotel_id        INTEGER,
    customer_name   TEXT NOT NULL,
    customer_email  TEXT NOT NULL,
    customer_phone  TEXT,
    notes           TEXT,
    participants    INTEGER DEFAULT 1,
    total_price     REAL DEFAULT 0,
    status          TEXT DEFAULT 'pending',
    created_at      TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (program_id) REFERENCES programs(id),
    FOREIGN KEY (date_id) REFERENCES dates(id),
    FOREIGN KEY (motorcycle_id) REFERENCES motorcycles(id),
    FOREIGN KEY (top_case_id) REFERENCES top_cases(id),
    FOREIGN KEY (valise_id) REFERENCES valises(id),
    FOREIGN KEY (helmet_id) REFERENCES helmets(id),
    FOREIGN KEY (hotel_id) REFERENCES hotels(id)
);

CREATE TABLE IF NOT EXISTS booking_stops (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id      INTEGER NOT NULL,
    stop_id         INTEGER NOT NULL,
    hotel_id        INTEGER,
    nights          INTEGER DEFAULT 1,
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS booking_activities (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id      INTEGER NOT NULL,
    activity_id     INTEGER NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_programs_slug ON programs(slug);
CREATE INDEX IF NOT EXISTS idx_programs_active ON programs(active);
CREATE INDEX IF NOT EXISTS idx_motorcycles_program ON motorcycles(program_id);
CREATE INDEX IF NOT EXISTS idx_top_cases_program ON top_cases(program_id);
CREATE INDEX IF NOT EXISTS idx_valises_program ON valises(program_id);
CREATE INDEX IF NOT EXISTS idx_helmets_program ON helmets(program_id);
CREATE INDEX IF NOT EXISTS idx_hotels_program ON hotels(program_id);
CREATE INDEX IF NOT EXISTS idx_hotels_stop ON hotels(stop_id);
CREATE INDEX IF NOT EXISTS idx_stops_program ON stops(program_id);
CREATE INDEX IF NOT EXISTS idx_bookings_stops_booking ON booking_stops(booking_id);
CREATE INDEX IF NOT EXISTS idx_bookings_activities_booking ON booking_activities(booking_id);
CREATE INDEX IF NOT EXISTS idx_activities_program ON activities(program_id);
CREATE INDEX IF NOT EXISTS idx_dates_program ON dates(program_id);
CREATE INDEX IF NOT EXISTS idx_dates_start ON dates(start_date);
CREATE INDEX IF NOT EXISTS idx_dates_active ON dates(active);
CREATE INDEX IF NOT EXISTS idx_bookings_program ON bookings(program_id);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings(status);
"""

# ---------------------------------------------------------------------------
# Connection manager
# ---------------------------------------------------------------------------


class SQLiteDatabase:
    """Connection manager - thread-safe singleton."""

    _local = threading.local()
    _db_path: Optional[str] = None
    _lock = threading.Lock()

    @classmethod
    def configure(cls, db_path: str) -> None:
        with cls._lock:
            cls._db_path = db_path

    @classmethod
    def connect(cls) -> bool:
        db_path = cls._db_path or settings.sqlite_path
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)

        try:
            conn = sqlite3.connect(
                db_path,
                check_same_thread=False,
                timeout=30,
            )
            conn.row_factory = sqlite3.Row

            # Performance pragmas
            conn.executescript("""
                PRAGMA journal_mode = WAL;
                PRAGMA synchronous = NORMAL;
                PRAGMA busy_timeout = 30000;
                PRAGMA cache_size = -8000;
                PRAGMA temp_store = MEMORY;
                PRAGMA mmap_size = 268435456;
                PRAGMA foreign_keys = ON;
            """)
            conn.executescript(SCHEMA_SQL)
            conn.commit()

            cls._migrate(conn)

            cls._local.connection = conn
            cls._local.db_path = db_path
            logger.info("Connected to SQLite (WAL): %s", db_path)
            return True
        except sqlite3.Error as exc:
            logger.error("SQLite connection error: %s", exc)
            return False

    @classmethod
    def _migrate(cls, conn) -> None:
        prog_cols = {r["name"] for r in conn.execute("PRAGMA table_info(programs)").fetchall()}
        if "package_code" not in prog_cols:
            conn.execute("ALTER TABLE programs ADD COLUMN package_code TEXT")
        if "insurance_price" not in prog_cols:
            conn.execute("ALTER TABLE programs ADD COLUMN insurance_price REAL DEFAULT 0")
        if "passenger_price" not in prog_cols:
            conn.execute("ALTER TABLE programs ADD COLUMN passenger_price REAL DEFAULT 0")
        moto_cols = {r["name"] for r in conn.execute("PRAGMA table_info(motorcycles)").fetchall()}
        if "storage_capacity" not in moto_cols:
            conn.execute("ALTER TABLE motorcycles ADD COLUMN storage_capacity REAL DEFAULT 0")
        hotel_cols = {r["name"] for r in conn.execute("PRAGMA table_info(hotels)").fetchall()}
        if "stop_id" not in hotel_cols:
            conn.execute("ALTER TABLE hotels ADD COLUMN stop_id INTEGER")
        book_cols = {r["name"] for r in conn.execute("PRAGMA table_info(bookings)").fetchall()}
        if "participants" not in book_cols:
            conn.execute("ALTER TABLE bookings ADD COLUMN participants INTEGER DEFAULT 1")
        if "top_case_id" not in book_cols:
            conn.execute("ALTER TABLE bookings ADD COLUMN top_case_id INTEGER")
        if "valise_id" not in book_cols:
            conn.execute("ALTER TABLE bookings ADD COLUMN valise_id INTEGER")
        if "helmet_id" not in book_cols:
            conn.execute("ALTER TABLE bookings ADD COLUMN helmet_id INTEGER")
        if "passenger_count" not in book_cols:
            conn.execute("ALTER TABLE bookings ADD COLUMN passenger_count INTEGER DEFAULT 0")
        if "insurance_accepted" not in book_cols:
            conn.execute("ALTER TABLE bookings ADD COLUMN insurance_accepted INTEGER DEFAULT 0")
        conn.commit()

    @classmethod
    def disconnect(cls) -> None:
        conn = getattr(cls._local, "connection", None)
        if conn:
            try:
                conn.executescript("PRAGMA wal_checkpoint(TRUNCATE);")
            except sqlite3.Error:
                pass
            conn.close()
            cls._local.connection = None
            logger.info("Disconnected from SQLite")

    @classmethod
    def get_connection(cls) -> Optional[sqlite3.Connection]:
        conn = getattr(cls._local, "connection", None)
        if conn is None:
            if cls.connect():
                conn = cls._local.connection
            return conn
        try:
            conn.execute("SELECT 1")
        except sqlite3.Error:
            logger.warning("SQLite connection lost - reconnecting")
            try:
                conn.close()
            except sqlite3.Error:
                pass
            cls._local.connection = None
            if cls.connect():
                conn = cls._local.connection
        return conn

    @classmethod
    def get_cursor(cls) -> Optional[sqlite3.Cursor]:
        conn = cls.get_connection()
        return conn.cursor() if conn else None

    @classmethod
    def execute(cls, sql: str, params: tuple = ()) -> Optional[sqlite3.Cursor]:
        conn = cls.get_connection()
        if conn is None:
            return None
        try:
            cursor = conn.execute(sql, params)
            conn.commit()
            return cursor
        except sqlite3.Error as exc:
            logger.error("SQL execute error: %s", exc)
            conn.rollback()
            return None

    @classmethod
    def executemany(cls, sql: str, params_list: list) -> bool:
        conn = cls.get_connection()
        if conn is None:
            return False
        try:
            conn.executemany(sql, params_list)
            conn.commit()
            return True
        except sqlite3.Error as exc:
            logger.error("SQL executemany error: %s", exc)
            conn.rollback()
            return False


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------

def row_to_dict(row: sqlite3.Row) -> dict:
    """Convert a sqlite3.Row to a plain dict."""
    return dict(row)


def rows_to_dicts(rows: list) -> list:
    """Convert a list of sqlite3.Row objects to a list of dicts."""
    return [dict(row) for row in rows]


def query_one(sql: str, params: tuple = ()) -> Optional[dict]:
    """Execute a query and return a single row as dict, or None."""
    cursor = SQLiteDatabase.execute(sql, params)
    if cursor is None:
        return None
    row = cursor.fetchone()
    return row_to_dict(row) if row else None


def query_all(sql: str, params: tuple = ()) -> List[dict]:
    """Execute a query and return all rows as list of dicts."""
    cursor = SQLiteDatabase.execute(sql, params)
    if cursor is None:
        return []
    return rows_to_dicts(cursor.fetchall())


def query_insert(sql: str, params: tuple = ()) -> Optional[int]:
    """Execute an INSERT and return the lastrowid."""
    cursor = SQLiteDatabase.execute(sql, params)
    if cursor is None:
        return None
    return cursor.lastrowid


# FastAPI dependency
def get_database():
    """FastAPI dependency for database access."""
    return SQLiteDatabase.get_connection()
