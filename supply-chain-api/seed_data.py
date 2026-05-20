"""
seed_data.py — Populate the database with realistic sample data
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040

Run once after setup:
    python seed_data.py
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "supply_chain.db"


# ── Sample data ──────────────────────────────────────────────────────────────

SUPPLIERS = [
    {
        "name":          "Tata Electronics Pvt. Ltd.",
        "contact_email": "procurement@tataelectronics.in",
        "phone":         "+91-22-66658000",
        "address":       "Bombay House, 24 Homi Mody St, Fort, Mumbai - 400001",
        "rating":        4.8,
    },
    {
        "name":          "Reliance Industries Supply Co.",
        "contact_email": "supply@relianceindustries.in",
        "phone":         "+91-22-44779000",
        "address":       "Maker Chambers IV, 222 Nariman Point, Mumbai - 400021",
        "rating":        4.5,
    },
    {
        "name":          "Mahindra Packaging Solutions",
        "contact_email": "orders@mahindrapack.in",
        "phone":         "+91-20-27475000",
        "address":       "Mahindra Towers, Dr. G. M. Bhosale Marg, Pune - 411001",
        "rating":        4.2,
    },
    {
        "name":          "Wipro Raw Materials Ltd.",
        "contact_email": "rawmaterials@wipro.in",
        "phone":         "+91-80-28440011",
        "address":       "Doddakannelli, Sarjapur Road, Bengaluru - 560035",
        "rating":        4.6,
    },
    {
        "name":          "Infosys Component Distributors",
        "contact_email": "components@infosyssupply.in",
        "phone":         "+91-80-28520261",
        "address":       "Electronics City, Phase I, Hosur Road, Bengaluru - 560100",
        "rating":        4.3,
    },
]

# supplier_id references are 1-based (inserted in order above)
INVENTORY = [
    # Electronics
    {
        "product_name":  "Microcontroller ATmega328P",
        "sku":           "ELEC-MCU-001",
        "category":      "Electronics",
        "quantity":      150,
        "reorder_level": 30,
        "unit_price":    185.00,
        "supplier_id":   1,
    },
    {
        "product_name":  "Raspberry Pi 4 Model B (4GB)",
        "sku":           "ELEC-RPI-002",
        "category":      "Electronics",
        "quantity":      20,
        "reorder_level": 25,   # low stock intentionally
        "unit_price":    4200.00,
        "supplier_id":   1,
    },
    {
        "product_name":  "HDMI Cable 1.5m",
        "sku":           "ELEC-CBL-003",
        "category":      "Electronics",
        "quantity":      300,
        "reorder_level": 50,
        "unit_price":    120.00,
        "supplier_id":   5,
    },
    # Raw Materials
    {
        "product_name":  "Aluminium Sheet 1mm (1m x 2m)",
        "sku":           "RAW-ALU-001",
        "category":      "Raw Materials",
        "quantity":      80,
        "reorder_level": 20,
        "unit_price":    950.00,
        "supplier_id":   4,
    },
    {
        "product_name":  "Copper Wire Spool 22AWG (100m)",
        "sku":           "RAW-COP-002",
        "category":      "Raw Materials",
        "quantity":      10,
        "reorder_level": 15,   # low stock
        "unit_price":    760.00,
        "supplier_id":   4,
    },
    {
        "product_name":  "Stainless Steel Bolt M8 x 30mm (Pack of 100)",
        "sku":           "RAW-BOLT-003",
        "category":      "Raw Materials",
        "quantity":      500,
        "reorder_level": 100,
        "unit_price":    45.00,
        "supplier_id":   2,
    },
    # Packaging
    {
        "product_name":  "Corrugated Box 30x20x15 cm",
        "sku":           "PKG-BOX-001",
        "category":      "Packaging",
        "quantity":      1000,
        "reorder_level": 200,
        "unit_price":    18.50,
        "supplier_id":   3,
    },
    {
        "product_name":  "Bubble Wrap Roll 50m",
        "sku":           "PKG-BUB-002",
        "category":      "Packaging",
        "quantity":      8,
        "reorder_level": 10,   # low stock
        "unit_price":    380.00,
        "supplier_id":   3,
    },
    {
        "product_name":  "Thermal Shrink Film 200mm x 300m",
        "sku":           "PKG-SHR-003",
        "category":      "Packaging",
        "quantity":      60,
        "reorder_level": 15,
        "unit_price":    1100.00,
        "supplier_id":   3,
    },
    # Industrial
    {
        "product_name":  "Industrial Bearing 6204-2RS",
        "sku":           "IND-BRG-001",
        "category":      "Industrial",
        "quantity":      200,
        "reorder_level": 40,
        "unit_price":    320.00,
        "supplier_id":   2,
    },
    {
        "product_name":  "High-Torque DC Motor 12V 100RPM",
        "sku":           "IND-MOT-002",
        "category":      "Industrial",
        "quantity":      45,
        "reorder_level": 10,
        "unit_price":    870.00,
        "supplier_id":   5,
    },
]

ORDERS = [
    {
        "product_idx":   0,   # Microcontroller ATmega328P
        "quantity":      5,
        "customer_name": "Arjun Mehta",
        "status":        "delivered",
    },
    {
        "product_idx":   2,   # HDMI Cable
        "quantity":      10,
        "customer_name": "Priya Sharma",
        "status":        "shipped",
    },
    {
        "product_idx":   6,   # Corrugated Box
        "quantity":      100,
        "customer_name": "Rajesh Kumar Industries",
        "status":        "pending",
    },
    {
        "product_idx":   3,   # Aluminium Sheet
        "quantity":      3,
        "customer_name": "Sneha Patil Enterprises",
        "status":        "pending",
    },
    {
        "product_idx":   9,   # Industrial Bearing
        "quantity":      20,
        "customer_name": "Vikram Singh Tech",
        "status":        "delivered",
    },
]


# ── Seeder ────────────────────────────────────────────────────────────────────

def seed():
    conn   = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")

    # Skip if data already exists
    if cursor.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] > 0:
        print("[seed] Database already has data. Skipping.")
        conn.close()
        return

    # Insert suppliers
    supplier_ids = []
    for s in SUPPLIERS:
        cursor.execute(
            """
            INSERT INTO suppliers (name, contact_email, phone, address, rating)
            VALUES (:name, :contact_email, :phone, :address, :rating)
            """,
            s
        )
        supplier_ids.append(cursor.lastrowid)
        print(f"  [supplier] {s['name']}")

    # Insert inventory
    inventory_ids = []
    for item in INVENTORY:
        cursor.execute(
            """
            INSERT INTO inventory
                (product_name, sku, category, quantity, reorder_level,
                 unit_price, supplier_id)
            VALUES (:product_name, :sku, :category, :quantity, :reorder_level,
                    :unit_price, :supplier_id)
            """,
            item
        )
        inventory_ids.append(cursor.lastrowid)
        print(f"  [inventory] {item['product_name']}")

    # Insert orders — deduct stock and compute total_price
    for o in ORDERS:
        prod_db_id = inventory_ids[o["product_idx"]]

        # Get unit_price for total calculation
        unit_price = cursor.execute(
            "SELECT unit_price FROM inventory WHERE id = ?", (prod_db_id,)
        ).fetchone()[0]
        total_price = round(unit_price * o["quantity"], 2)

        cursor.execute(
            """
            INSERT INTO orders
                (product_id, quantity, status, total_price, customer_name)
            VALUES (?, ?, ?, ?, ?)
            """,
            (prod_db_id, o["quantity"], o["status"], total_price, o["customer_name"])
        )

        # Deduct stock
        cursor.execute(
            "UPDATE inventory SET quantity = quantity - ? WHERE id = ?",
            (o["quantity"], prod_db_id)
        )
        print(f"  [order] {o['customer_name']} — qty {o['quantity']}")

    conn.commit()
    conn.close()
    print("\n[seed] Done! Database populated successfully.")


if __name__ == "__main__":
    # Ensure tables exist before seeding
    from app import create_app
    app = create_app()
    with app.app_context():
        seed()
