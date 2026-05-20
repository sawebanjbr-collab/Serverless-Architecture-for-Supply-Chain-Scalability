"""
utils.py — Shared helpers: DB connection, response builders, validation
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040
"""

import sqlite3
from flask import current_app, jsonify


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_db():
    """Open a new SQLite connection using the app's configured path.

    Returns a connection with row_factory set so rows behave like dicts.
    """
    db_path = current_app.config["DATABASE_PATH"]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row          # access columns by name
    conn.execute("PRAGMA foreign_keys = ON") # enforce FK constraints
    return conn


def init_db(app):
    """Create all tables if they do not exist yet."""
    with app.app_context():
        conn = get_db()
        cursor = conn.cursor()

        # ── Suppliers ──────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS suppliers (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT    NOT NULL,
                contact_email TEXT    NOT NULL UNIQUE,
                phone         TEXT,
                address       TEXT,
                rating        REAL    DEFAULT 0.0,
                created_at    TEXT    DEFAULT (datetime('now'))
            )
        """)

        # ── Inventory ──────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name  TEXT    NOT NULL,
                sku           TEXT    NOT NULL UNIQUE,
                category      TEXT,
                quantity      INTEGER NOT NULL DEFAULT 0,
                reorder_level INTEGER NOT NULL DEFAULT 10,
                unit_price    REAL    NOT NULL,
                supplier_id   INTEGER REFERENCES suppliers(id),
                last_updated  TEXT    DEFAULT (datetime('now'))
            )
        """)

        # ── Orders ─────────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                order_date    TEXT    DEFAULT (datetime('now')),
                product_id    INTEGER NOT NULL REFERENCES inventory(id),
                quantity      INTEGER NOT NULL,
                status        TEXT    NOT NULL DEFAULT 'pending',
                total_price   REAL    NOT NULL,
                customer_name TEXT    NOT NULL
            )
        """)

        conn.commit()
        conn.close()


# ---------------------------------------------------------------------------
# Response builders
# ---------------------------------------------------------------------------

def success(data, status_code=200):
    """Wrap *data* in a standard success envelope."""
    return jsonify({"success": True, "data": data}), status_code


def error(message, status_code=400):
    """Return a standard JSON error response."""
    return jsonify({"success": False, "error": message}), status_code


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

def require_fields(body: dict, fields: list[str]):
    """Return a list of field names that are missing from *body*."""
    return [f for f in fields if f not in body or body[f] is None or body[f] == ""]


def validate_positive_int(value, field_name="value"):
    """Raise ValueError if *value* cannot be cast to a positive integer."""
    try:
        v = int(value)
        if v <= 0:
            raise ValueError
        return v
    except (TypeError, ValueError):
        raise ValueError(f"'{field_name}' must be a positive integer.")


def validate_positive_float(value, field_name="value"):
    """Raise ValueError if *value* cannot be cast to a positive float."""
    try:
        v = float(value)
        if v <= 0:
            raise ValueError
        return v
    except (TypeError, ValueError):
        raise ValueError(f"'{field_name}' must be a positive number.")
