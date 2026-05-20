"""
tests/test_api.py — Automated test suite
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040

Run with:
    python -m pytest tests/ -v
"""

import json
import os
import tempfile
import pytest
from app import create_app
from app.config import Config


# ── Test config — uses a temporary file-based SQLite database ─────────────────
# We can't use ":memory:" because each get_db() call opens a new connection,
# and in-memory databases are not shared across connections.

@pytest.fixture
def client():
    """Create a fresh test client backed by a temporary SQLite file."""
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)

    class TestConfig(Config):
        TESTING       = True
        DATABASE_PATH = db_path
        DEBUG         = False

    app = create_app(TestConfig)
    with app.test_client() as client:
        yield client

    # Clean up temp DB after each test
    try:
        os.unlink(db_path)
    except OSError:
        pass


# ── Helper ────────────────────────────────────────────────────────────────────

def post_json(client, url, data):
    return client.post(url, data=json.dumps(data), content_type="application/json")

def patch_json(client, url, data):
    return client.patch(url, data=json.dumps(data), content_type="application/json")

def put_json(client, url, data):
    return client.put(url, data=json.dumps(data), content_type="application/json")


# ── Supplier tests ────────────────────────────────────────────────────────────

class TestSuppliers:

    def test_list_suppliers_empty(self, client):
        """GET /api/suppliers returns empty list on fresh DB."""
        resp = client.get("/api/suppliers")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["success"] is True
        assert data["data"] == []

    def test_create_supplier_success(self, client):
        """POST /api/suppliers creates a supplier and returns 201."""
        payload = {
            "name":          "Test Supplier",
            "contact_email": "test@supplier.in",
            "phone":         "+91-11-12345678",
            "address":       "123 Test Street, Delhi",
            "rating":        4.2
        }
        resp = post_json(client, "/api/suppliers", payload)
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["success"] is True
        assert data["data"]["name"] == "Test Supplier"
        assert data["data"]["rating"] == 4.2

    def test_create_supplier_missing_fields(self, client):
        """POST /api/suppliers with missing name returns 400."""
        resp = post_json(client, "/api/suppliers", {"contact_email": "x@y.in"})
        assert resp.status_code == 400
        assert resp.get_json()["success"] is False

    def test_create_supplier_duplicate_email(self, client):
        """Duplicate email returns 409."""
        payload = {"name": "S1", "contact_email": "dup@test.in"}
        post_json(client, "/api/suppliers", payload)
        resp = post_json(client, "/api/suppliers", payload)
        assert resp.status_code == 409

    def test_create_supplier_invalid_rating(self, client):
        """Rating > 5.0 returns 400."""
        resp = post_json(client, "/api/suppliers", {
            "name": "S2", "contact_email": "s2@test.in", "rating": 6.0
        })
        assert resp.status_code == 400

    def test_get_supplier_not_found(self, client):
        """GET /api/suppliers/999 returns 404."""
        resp = client.get("/api/suppliers/999")
        assert resp.status_code == 404


# ── Inventory tests ───────────────────────────────────────────────────────────

class TestInventory:

    def _create_supplier(self, client):
        resp = post_json(client, "/api/suppliers", {
            "name": "Sup", "contact_email": "sup@test.in"
        })
        return resp.get_json()["data"]["id"]

    def test_list_inventory_empty(self, client):
        resp = client.get("/api/inventory")
        assert resp.status_code == 200
        assert resp.get_json()["data"] == []

    def test_add_inventory_item(self, client):
        """POST /api/inventory creates item and returns 201."""
        sup_id = self._create_supplier(client)
        payload = {
            "product_name":  "Test Widget",
            "sku":           "TST-WGT-001",
            "category":      "Test",
            "quantity":      50,
            "reorder_level": 10,
            "unit_price":    99.99,
            "supplier_id":   sup_id,
        }
        resp = post_json(client, "/api/inventory", payload)
        assert resp.status_code == 201
        item = resp.get_json()["data"]
        assert item["sku"]         == "TST-WGT-001"
        assert item["unit_price"]  == 99.99
        assert item["low_stock"]   is False   # 50 >= 10

    def test_low_stock_flag(self, client):
        """low_stock is True when quantity < reorder_level."""
        post_json(client, "/api/inventory", {
            "product_name": "Low Stock Item",
            "sku":          "LOW-001",
            "unit_price":   10.0,
            "quantity":     3,
            "reorder_level": 10,
        })
        resp = client.get("/api/inventory?low_stock=true")
        items = resp.get_json()["data"]
        assert any(i["sku"] == "LOW-001" for i in items)

    def test_add_inventory_missing_required(self, client):
        resp = post_json(client, "/api/inventory", {"sku": "X"})
        assert resp.status_code == 400

    def test_add_inventory_duplicate_sku(self, client):
        payload = {"product_name": "P", "sku": "DUP-001", "unit_price": 5.0}
        post_json(client, "/api/inventory", payload)
        resp = post_json(client, "/api/inventory", payload)
        assert resp.status_code == 409

    def test_update_inventory_quantity(self, client):
        """PUT /api/inventory/<id> updates quantity."""
        r = post_json(client, "/api/inventory", {
            "product_name": "Updatable", "sku": "UPD-001", "unit_price": 50.0
        })
        item_id = r.get_json()["data"]["id"]
        resp = put_json(client, f"/api/inventory/{item_id}", {"quantity": 200})
        assert resp.status_code == 200
        assert resp.get_json()["data"]["quantity"] == 200

    def test_get_inventory_not_found(self, client):
        assert client.get("/api/inventory/9999").status_code == 404


# ── Order tests ───────────────────────────────────────────────────────────────

class TestOrders:

    def _setup_product(self, client, quantity=100):
        """Helper: create a supplier + inventory item, return item dict."""
        post_json(client, "/api/suppliers", {
            "name": "OrderSup", "contact_email": "osup@test.in"
        })
        r = post_json(client, "/api/inventory", {
            "product_name": "Order Product",
            "sku":          "ORD-PROD-001",
            "unit_price":   500.0,
            "quantity":     quantity,
            "reorder_level": 10,
        })
        return r.get_json()["data"]

    def test_create_order_success(self, client):
        """POST /api/orders creates order, deducts stock, computes total."""
        product = self._setup_product(client)
        resp = post_json(client, "/api/orders", {
            "product_id":    product["id"],
            "quantity":      2,
            "customer_name": "Ravi Verma",
        })
        assert resp.status_code == 201
        order = resp.get_json()["data"]
        assert order["status"]      == "pending"
        assert order["total_price"] == 1000.0   # 500 × 2

        # Verify stock was deducted
        inv = client.get(f"/api/inventory/{product['id']}").get_json()["data"]
        assert inv["quantity"] == 98   # 100 − 2

    def test_create_order_insufficient_stock(self, client):
        """Ordering more than available stock returns 400."""
        product = self._setup_product(client, quantity=5)
        resp = post_json(client, "/api/orders", {
            "product_id":    product["id"],
            "quantity":      100,
            "customer_name": "Ghost Buyer",
        })
        assert resp.status_code == 400

    def test_create_order_missing_fields(self, client):
        resp = post_json(client, "/api/orders", {"quantity": 1})
        assert resp.status_code == 400

    def test_order_status_transition(self, client):
        """pending → shipped → delivered follows the allowed flow."""
        product = self._setup_product(client)
        r = post_json(client, "/api/orders", {
            "product_id": product["id"], "quantity": 1, "customer_name": "Transit Test"
        })
        oid = r.get_json()["data"]["id"]

        # pending → shipped
        r2 = patch_json(client, f"/api/orders/{oid}/status", {"status": "shipped"})
        assert r2.status_code == 200
        assert r2.get_json()["data"]["status"] == "shipped"

        # shipped → delivered
        r3 = patch_json(client, f"/api/orders/{oid}/status", {"status": "delivered"})
        assert r3.status_code == 200
        assert r3.get_json()["data"]["status"] == "delivered"

    def test_order_invalid_status_skip(self, client):
        """Skipping a status step (pending → delivered) returns 400."""
        product = self._setup_product(client)
        r = post_json(client, "/api/orders", {
            "product_id": product["id"], "quantity": 1, "customer_name": "Skip Test"
        })
        oid = r.get_json()["data"]["id"]
        resp = patch_json(client, f"/api/orders/{oid}/status", {"status": "delivered"})
        assert resp.status_code == 400

    def test_order_not_found(self, client):
        assert client.get("/api/orders/9999").status_code == 404

    def test_filter_orders_by_status(self, client):
        product = self._setup_product(client)
        post_json(client, "/api/orders", {
            "product_id": product["id"], "quantity": 1, "customer_name": "A"
        })
        resp = client.get("/api/orders?status=pending")
        assert resp.status_code == 200
        orders = resp.get_json()["data"]
        assert all(o["status"] == "pending" for o in orders)


# ── Dashboard tests ───────────────────────────────────────────────────────────

class TestDashboard:

    def test_dashboard_empty(self, client):
        resp = client.get("/api/dashboard")
        assert resp.status_code == 200
        data = resp.get_json()["data"]
        assert data["total_products"] == 0
        assert data["total_orders"]   == 0
        assert data["low_stock_count"] == 0
        assert "orders_by_status" in data

    def test_dashboard_after_seed(self, client):
        """Dashboard counts update correctly after inserting data."""
        post_json(client, "/api/suppliers", {
            "name": "DashSup", "contact_email": "dash@test.in", "rating": 4.0
        })
        post_json(client, "/api/inventory", {
            "product_name": "DashItem", "sku": "DASH-001",
            "unit_price": 100.0, "quantity": 5, "reorder_level": 10
        })
        data = client.get("/api/dashboard").get_json()["data"]
        assert data["total_products"]  == 1
        assert data["low_stock_count"] == 1   # 5 < 10
        assert data["top_supplier"]["name"] == "DashSup"
