"""
app/__init__.py — Application factory
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040
"""

from flask import Flask, jsonify
from flask_cors import CORS

from app.config import Config
from app.utils import init_db, get_db, success, error
from app.routes.inventory import inventory_bp
from app.routes.orders    import orders_bp
from app.routes.suppliers import suppliers_bp


def create_app(config_class=Config):
    """Flask application factory.

    Creates and configures the Flask app instance, registers blueprints,
    initialises the SQLite database, and mounts the dashboard endpoint.
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    # ── CORS ───────────────────────────────────────────────────────────────
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})

    # ── Database initialisation ────────────────────────────────────────────
    init_db(app)

    # ── Blueprints ─────────────────────────────────────────────────────────
    app.register_blueprint(inventory_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(suppliers_bp)

    # ── Dashboard ──────────────────────────────────────────────────────────
    @app.route("/api/dashboard", methods=["GET"])
    def dashboard():
        """Return a high-level summary of the supply chain system.

        Response includes:
            - total_products:   number of distinct inventory items
            - total_orders:     total order count
            - low_stock_count:  items where quantity < reorder_level
            - orders_by_status: breakdown of pending / shipped / delivered
            - top_supplier:     supplier with highest average rating
            - total_inventory_value: sum(quantity * unit_price) across all items
        """
        try:
            conn = get_db()

            total_products = conn.execute(
                "SELECT COUNT(*) FROM inventory"
            ).fetchone()[0]

            total_orders = conn.execute(
                "SELECT COUNT(*) FROM orders"
            ).fetchone()[0]

            low_stock_count = conn.execute(
                "SELECT COUNT(*) FROM inventory WHERE quantity < reorder_level"
            ).fetchone()[0]

            # Orders breakdown by status
            status_rows = conn.execute(
                """
                SELECT status, COUNT(*) AS cnt
                  FROM orders
                 GROUP BY status
                """
            ).fetchall()
            orders_by_status = {r["status"]: r["cnt"] for r in status_rows}
            # Ensure all statuses are represented even if count is 0
            for s in ("pending", "shipped", "delivered"):
                orders_by_status.setdefault(s, 0)

            # Top supplier by rating
            top_sup_row = conn.execute(
                "SELECT name, rating FROM suppliers ORDER BY rating DESC LIMIT 1"
            ).fetchone()
            top_supplier = (
                {"name": top_sup_row["name"], "rating": top_sup_row["rating"]}
                if top_sup_row else None
            )

            # Total inventory value
            inv_value_row = conn.execute(
                "SELECT COALESCE(SUM(quantity * unit_price), 0) AS val FROM inventory"
            ).fetchone()
            total_inventory_value = round(inv_value_row["val"], 2)

            conn.close()

            return success({
                "total_products":        total_products,
                "total_orders":          total_orders,
                "low_stock_count":       low_stock_count,
                "orders_by_status":      orders_by_status,
                "top_supplier":          top_supplier,
                "total_inventory_value": total_inventory_value,
            })

        except Exception as e:
            return error(f"Failed to load dashboard: {str(e)}", 500)

    # ── Global 404 / 405 handlers ──────────────────────────────────────────
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"success": False, "error": "Endpoint not found."}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"success": False, "error": "Method not allowed."}), 405

    return app
