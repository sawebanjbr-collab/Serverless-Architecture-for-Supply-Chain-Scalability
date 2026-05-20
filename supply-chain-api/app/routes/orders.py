"""
routes/orders.py — Order management endpoints
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040

Blueprint: orders_bp
Prefix:    /api/orders

Business rules:
  - Creating an order auto-deducts stock from inventory.
  - Total price is auto-calculated: unit_price × quantity.
  - Status transitions: pending → shipped → delivered (only forward moves allowed).
"""

from datetime import datetime, UTC
from flask import Blueprint, request
from app.utils import get_db, success, error, require_fields, validate_positive_int
from app.models import serialize_order

orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")

# Valid status values and allowed transitions
VALID_STATUSES   = {"pending", "shipped", "delivered"}
STATUS_FLOW      = {"pending": "shipped", "shipped": "delivered"}


# ---------------------------------------------------------------------------
# GET /api/orders
# ---------------------------------------------------------------------------

@orders_bp.route("", methods=["GET"])
def list_orders():
    """Return all orders with optional status filter.

    Query params:
        ?status=pending|shipped|delivered
        ?customer=<str>   — partial match on customer_name
    """
    try:
        status   = request.args.get("status", "").lower()
        customer = request.args.get("customer", "")

        query  = "SELECT * FROM orders WHERE 1=1"
        params = []

        if status:
            if status not in VALID_STATUSES:
                return error(
                    f"Invalid status '{status}'. Must be one of: {', '.join(VALID_STATUSES)}"
                )
            query  += " AND status = ?"
            params.append(status)

        if customer:
            query  += " AND LOWER(customer_name) LIKE LOWER(?)"
            params.append(f"%{customer}%")

        query += " ORDER BY order_date DESC"

        conn = get_db()
        rows = conn.execute(query, params).fetchall()
        conn.close()

        return success([serialize_order(r) for r in rows])

    except Exception as e:
        return error(f"Failed to fetch orders: {str(e)}", 500)


# ---------------------------------------------------------------------------
# POST /api/orders
# ---------------------------------------------------------------------------

@orders_bp.route("", methods=["POST"])
def create_order():
    """Create a new order and auto-deduct stock from inventory.

    Required JSON fields: product_id, quantity, customer_name

    Business logic:
      - Checks that the requested quantity is available in inventory.
      - Deducts quantity from inventory on success.
      - Calculates total_price = unit_price × quantity.
    """
    try:
        body = request.get_json(silent=True) or {}

        missing = require_fields(body, ["product_id", "quantity", "customer_name"])
        if missing:
            return error(f"Missing required fields: {', '.join(missing)}")

        try:
            product_id = validate_positive_int(body["product_id"],  "product_id")
            quantity   = validate_positive_int(body["quantity"],     "quantity")
        except ValueError as ve:
            return error(str(ve))

        customer_name = str(body["customer_name"]).strip()
        if not customer_name:
            return error("'customer_name' cannot be blank.")

        conn   = get_db()
        cursor = conn.cursor()

        # ── Fetch product ──────────────────────────────────────────────────
        product = cursor.execute(
            "SELECT * FROM inventory WHERE id = ?", (product_id,)
        ).fetchone()

        if not product:
            conn.close()
            return error(f"Product with id={product_id} not found.", 404)

        # ── Stock check ────────────────────────────────────────────────────
        if product["quantity"] < quantity:
            conn.close()
            return error(
                f"Insufficient stock. Available: {product['quantity']}, "
                f"Requested: {quantity}.",
                400
            )

        # ── Auto-calculate total ───────────────────────────────────────────
        total_price = round(product["unit_price"] * quantity, 2)

        # ── Deduct from inventory ──────────────────────────────────────────
        cursor.execute(
            """
            UPDATE inventory
               SET quantity    = quantity - ?,
                   last_updated = ?
             WHERE id = ?
            """,
            (quantity, datetime.now(UTC).isoformat(), product_id)
        )

        # ── Insert order ───────────────────────────────────────────────────
        cursor.execute(
            """
            INSERT INTO orders
                (order_date, product_id, quantity, status, total_price, customer_name)
            VALUES (?, ?, ?, 'pending', ?, ?)
            """,
            (
                datetime.now(UTC).isoformat(),
                product_id, quantity, total_price, customer_name
            )
        )
        conn.commit()
        new_id = cursor.lastrowid

        row = conn.execute(
            "SELECT * FROM orders WHERE id = ?", (new_id,)
        ).fetchone()
        conn.close()

        return success(serialize_order(row), 201)

    except Exception as e:
        return error(f"Failed to create order: {str(e)}", 500)


# ---------------------------------------------------------------------------
# GET /api/orders/<id>
# ---------------------------------------------------------------------------

@orders_bp.route("/<int:order_id>", methods=["GET"])
def get_order(order_id):
    """Fetch details for a single order by ID."""
    try:
        conn = get_db()
        row  = conn.execute(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        conn.close()

        if not row:
            return error(f"Order with id={order_id} not found.", 404)

        return success(serialize_order(row))

    except Exception as e:
        return error(f"Failed to fetch order: {str(e)}", 500)


# ---------------------------------------------------------------------------
# PATCH /api/orders/<id>/status
# ---------------------------------------------------------------------------

@orders_bp.route("/<int:order_id>/status", methods=["PATCH"])
def update_order_status(order_id):
    """Advance the status of an order along the allowed flow.

    Allowed transitions:
        pending  → shipped
        shipped  → delivered

    Required JSON field: status
    """
    try:
        body = request.get_json(silent=True) or {}

        if "status" not in body:
            return error("Missing required field: 'status'.")

        new_status = str(body["status"]).lower().strip()

        if new_status not in VALID_STATUSES:
            return error(
                f"Invalid status '{new_status}'. "
                f"Must be one of: {', '.join(VALID_STATUSES)}."
            )

        conn   = get_db()
        cursor = conn.cursor()

        order = cursor.execute(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        ).fetchone()

        if not order:
            conn.close()
            return error(f"Order with id={order_id} not found.", 404)

        current_status = order["status"]

        # ── Enforce forward-only transitions ───────────────────────────────
        if current_status == "delivered":
            conn.close()
            return error("Order is already delivered. No further updates allowed.")

        allowed_next = STATUS_FLOW.get(current_status)
        if new_status != allowed_next:
            conn.close()
            return error(
                f"Invalid transition: '{current_status}' → '{new_status}'. "
                f"Expected next status: '{allowed_next}'."
            )

        cursor.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (new_status, order_id)
        )
        conn.commit()

        row = conn.execute(
            "SELECT * FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        conn.close()

        return success(serialize_order(row))

    except Exception as e:
        return error(f"Failed to update order status: {str(e)}", 500)
