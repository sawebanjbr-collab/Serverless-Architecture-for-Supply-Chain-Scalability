"""
models.py — Row-to-dict serialisers for each table
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040

SQLite rows (sqlite3.Row) are converted to plain dicts here so Flask's
jsonify() can serialise them. A `low_stock` flag is computed on the fly
for inventory rows.
"""


def serialize_supplier(row) -> dict:
    """Convert a suppliers table row to a JSON-friendly dict."""
    return {
        "id":            row["id"],
        "name":          row["name"],
        "contact_email": row["contact_email"],
        "phone":         row["phone"],
        "address":       row["address"],
        "rating":        row["rating"],
        "created_at":    row["created_at"],
    }


def serialize_inventory(row) -> dict:
    """Convert an inventory table row to a JSON-friendly dict.

    Adds a computed ``low_stock`` boolean flag when
    ``quantity < reorder_level``.
    """
    return {
        "id":            row["id"],
        "product_name":  row["product_name"],
        "sku":           row["sku"],
        "category":      row["category"],
        "quantity":      row["quantity"],
        "reorder_level": row["reorder_level"],
        "unit_price":    row["unit_price"],
        "supplier_id":   row["supplier_id"],
        "last_updated":  row["last_updated"],
        # Computed flag — quantity below reorder threshold
        "low_stock":     row["quantity"] < row["reorder_level"],
    }


def serialize_order(row) -> dict:
    """Convert an orders table row to a JSON-friendly dict."""
    return {
        "id":            row["id"],
        "order_date":    row["order_date"],
        "product_id":    row["product_id"],
        "quantity":      row["quantity"],
        "status":        row["status"],
        "total_price":   row["total_price"],
        "customer_name": row["customer_name"],
    }
