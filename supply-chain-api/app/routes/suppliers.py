"""
routes/suppliers.py — Supplier management endpoints
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040

Blueprint: suppliers_bp
Prefix:    /api/suppliers
"""

from flask import Blueprint, request
from app.utils import get_db, success, error, require_fields, validate_positive_float
from app.models import serialize_supplier

suppliers_bp = Blueprint("suppliers", __name__, url_prefix="/api/suppliers")


# ---------------------------------------------------------------------------
# GET /api/suppliers
# ---------------------------------------------------------------------------

@suppliers_bp.route("", methods=["GET"])
def list_suppliers():
    """Return a list of all registered suppliers.

    Optional query params:
        ?min_rating=<float>  — filter suppliers with rating >= value
    """
    try:
        min_rating = request.args.get("min_rating", type=float)

        conn = get_db()
        if min_rating is not None:
            rows = conn.execute(
                "SELECT * FROM suppliers WHERE rating >= ? ORDER BY rating DESC",
                (min_rating,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM suppliers ORDER BY name"
            ).fetchall()
        conn.close()

        return success([serialize_supplier(r) for r in rows])

    except Exception as e:
        return error(f"Failed to fetch suppliers: {str(e)}", 500)


# ---------------------------------------------------------------------------
# POST /api/suppliers
# ---------------------------------------------------------------------------

@suppliers_bp.route("", methods=["POST"])
def create_supplier():
    """Register a new supplier.

    Required JSON fields: name, contact_email
    Optional JSON fields: phone, address, rating
    """
    try:
        body = request.get_json(silent=True) or {}

        # ── Validate required fields ───────────────────────────────────────
        missing = require_fields(body, ["name", "contact_email"])
        if missing:
            return error(f"Missing required fields: {', '.join(missing)}")

        name          = str(body["name"]).strip()
        contact_email = str(body["contact_email"]).strip().lower()
        phone         = body.get("phone", "")
        address       = body.get("address", "")
        rating        = body.get("rating", 0.0)

        # ── Validate email format (basic) ──────────────────────────────────
        if "@" not in contact_email or "." not in contact_email:
            return error("'contact_email' must be a valid email address.")

        # ── Validate rating range ──────────────────────────────────────────
        try:
            rating = float(rating)
            if not (0.0 <= rating <= 5.0):
                return error("'rating' must be between 0.0 and 5.0.")
        except (TypeError, ValueError):
            return error("'rating' must be a numeric value.")

        conn   = get_db()
        cursor = conn.cursor()

        # Check for duplicate email
        existing = cursor.execute(
            "SELECT id FROM suppliers WHERE contact_email = ?", (contact_email,)
        ).fetchone()
        if existing:
            conn.close()
            return error("A supplier with this email already exists.", 409)

        cursor.execute(
            """
            INSERT INTO suppliers (name, contact_email, phone, address, rating)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name, contact_email, phone, address, rating)
        )
        conn.commit()
        new_id = cursor.lastrowid

        row = conn.execute(
            "SELECT * FROM suppliers WHERE id = ?", (new_id,)
        ).fetchone()
        conn.close()

        return success(serialize_supplier(row), 201)

    except Exception as e:
        return error(f"Failed to create supplier: {str(e)}", 500)


# ---------------------------------------------------------------------------
# GET /api/suppliers/<id>
# ---------------------------------------------------------------------------

@suppliers_bp.route("/<int:supplier_id>", methods=["GET"])
def get_supplier(supplier_id):
    """Fetch details for a single supplier by ID."""
    try:
        conn = get_db()
        row  = conn.execute(
            "SELECT * FROM suppliers WHERE id = ?", (supplier_id,)
        ).fetchone()
        conn.close()

        if not row:
            return error(f"Supplier with id={supplier_id} not found.", 404)

        return success(serialize_supplier(row))

    except Exception as e:
        return error(f"Failed to fetch supplier: {str(e)}", 500)
