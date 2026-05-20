"""
routes/inventory.py — Inventory management endpoints
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040

Blueprint: inventory_bp
Prefix:    /api/inventory
"""

from datetime import datetime, UTC
from flask import Blueprint, request
from app.utils import (
    get_db, success, error,
    require_fields, validate_positive_int, validate_positive_float
)
from app.models import serialize_inventory

inventory_bp = Blueprint("inventory", __name__, url_prefix="/api/inventory")


# ---------------------------------------------------------------------------
# GET /api/inventory
# ---------------------------------------------------------------------------

@inventory_bp.route("", methods=["GET"])
def list_inventory():
    """Return all inventory items with optional filtering.

    Query params:
        ?category=<str>      — filter by category (case-insensitive)
        ?low_stock=true      — return only items where quantity < reorder_level
    """
    try:
        category  = request.args.get("category")
        low_stock = request.args.get("low_stock", "").lower() == "true"

        query  = "SELECT * FROM inventory WHERE 1=1"
        params = []

        if category:
            query  += " AND LOWER(category) = LOWER(?)"
            params.append(category)

        if low_stock:
            query += " AND quantity < reorder_level"

        query += " ORDER BY product_name"

        conn = get_db()
        rows = conn.execute(query, params).fetchall()
        conn.close()

        return success([serialize_inventory(r) for r in rows])

    except Exception as e:
        return error(f"Failed to fetch inventory: {str(e)}", 500)


# ---------------------------------------------------------------------------
# POST /api/inventory
# ---------------------------------------------------------------------------

@inventory_bp.route("", methods=["POST"])
def add_inventory_item():
    """Add a new product to the inventory.

    Required JSON fields: product_name, sku, unit_price
    Optional JSON fields: category, quantity, reorder_level, supplier_id
    """
    try:
        body = request.get_json(silent=True) or {}

        missing = require_fields(body, ["product_name", "sku", "unit_price"])
        if missing:
            return error(f"Missing required fields: {', '.join(missing)}")

        product_name  = str(body["product_name"]).strip()
        sku           = str(body["sku"]).strip().upper()
        category      = body.get("category", "General")
        supplier_id   = body.get("supplier_id")

        # ── Numeric validation ─────────────────────────────────────────────
        try:
            unit_price    = validate_positive_float(body["unit_price"], "unit_price")
            quantity      = validate_positive_int(body.get("quantity", 0) or 0, "quantity") \
                            if body.get("quantity") else 0
            reorder_level = validate_positive_int(body.get("reorder_level", 10) or 10, "reorder_level")
        except ValueError as ve:
            return error(str(ve))

        conn   = get_db()
        cursor = conn.cursor()

        # Check for duplicate SKU
        if cursor.execute("SELECT id FROM inventory WHERE sku = ?", (sku,)).fetchone():
            conn.close()
            return error(f"An item with SKU '{sku}' already exists.", 409)

        # Validate supplier_id if provided
        if supplier_id:
            if not cursor.execute(
                "SELECT id FROM suppliers WHERE id = ?", (supplier_id,)
            ).fetchone():
                conn.close()
                return error(f"Supplier with id={supplier_id} not found.", 404)

        cursor.execute(
            """
            INSERT INTO inventory
                (product_name, sku, category, quantity, reorder_level,
                 unit_price, supplier_id, last_updated)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                product_name, sku, category, quantity, reorder_level,
                unit_price, supplier_id, datetime.now(UTC).isoformat()
            )
        )
        conn.commit()
        new_id = cursor.lastrowid

        row = conn.execute(
            "SELECT * FROM inventory WHERE id = ?", (new_id,)
        ).fetchone()
        conn.close()

        return success(serialize_inventory(row), 201)

    except Exception as e:
        return error(f"Failed to add inventory item: {str(e)}", 500)


# ---------------------------------------------------------------------------
# GET /api/inventory/<id>
# ---------------------------------------------------------------------------

@inventory_bp.route("/<int:item_id>", methods=["GET"])
def get_inventory_item(item_id):
    """Fetch details for a single inventory item by ID."""
    try:
        conn = get_db()
        row  = conn.execute(
            "SELECT * FROM inventory WHERE id = ?", (item_id,)
        ).fetchone()
        conn.close()

        if not row:
            return error(f"Inventory item with id={item_id} not found.", 404)

        return success(serialize_inventory(row))

    except Exception as e:
        return error(f"Failed to fetch inventory item: {str(e)}", 500)


# ---------------------------------------------------------------------------
# PUT /api/inventory/<id>
# ---------------------------------------------------------------------------

@inventory_bp.route("/<int:item_id>", methods=["PUT"])
def update_inventory_item(item_id):
    """Update one or more fields of an existing inventory item.

    Accepts any subset of: quantity, reorder_level, unit_price, category, supplier_id
    """
    try:
        body = request.get_json(silent=True) or {}

        if not body:
            return error("Request body cannot be empty.")

        conn   = get_db()
        cursor = conn.cursor()

        existing = cursor.execute(
            "SELECT * FROM inventory WHERE id = ?", (item_id,)
        ).fetchone()
        if not existing:
            conn.close()
            return error(f"Inventory item with id={item_id} not found.", 404)

        # ── Build dynamic UPDATE statement ─────────────────────────────────
        allowed_fields = {
            "quantity", "reorder_level", "unit_price", "category", "supplier_id"
        }
        updates = {}

        if "quantity" in body:
            try:
                updates["quantity"] = int(body["quantity"])
                if updates["quantity"] < 0:
                    conn.close()
                    return error("'quantity' cannot be negative.")
            except (TypeError, ValueError):
                conn.close()
                return error("'quantity' must be an integer.")

        if "reorder_level" in body:
            try:
                updates["reorder_level"] = validate_positive_int(
                    body["reorder_level"], "reorder_level"
                )
            except ValueError as ve:
                conn.close()
                return error(str(ve))

        if "unit_price" in body:
            try:
                updates["unit_price"] = validate_positive_float(
                    body["unit_price"], "unit_price"
                )
            except ValueError as ve:
                conn.close()
                return error(str(ve))

        if "category" in body:
            updates["category"] = str(body["category"]).strip()

        if "supplier_id" in body:
            sid = body["supplier_id"]
            if sid and not cursor.execute(
                "SELECT id FROM suppliers WHERE id = ?", (sid,)
            ).fetchone():
                conn.close()
                return error(f"Supplier with id={sid} not found.", 404)
            updates["supplier_id"] = sid

        if not updates:
            conn.close()
            return error(
                f"No valid fields to update. Allowed: {', '.join(allowed_fields)}"
            )

        updates["last_updated"] = datetime.now(UTC).isoformat()

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values     = list(updates.values()) + [item_id]

        cursor.execute(
            f"UPDATE inventory SET {set_clause} WHERE id = ?", values
        )
        conn.commit()

        row = conn.execute(
            "SELECT * FROM inventory WHERE id = ?", (item_id,)
        ).fetchone()
        conn.close()

        return success(serialize_inventory(row))

    except Exception as e:
        return error(f"Failed to update inventory item: {str(e)}", 500)
