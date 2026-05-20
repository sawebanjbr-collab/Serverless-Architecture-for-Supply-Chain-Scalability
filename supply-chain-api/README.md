# Supply Chain Scalability API

**Project Title:** Serverless Architecture for Supply Chain Scalability  
**Project ID (PID):** PRJN26-040  
**Degree:** Bachelor of Computer Applications (BCA) — Final Year Project  
**Tech Stack:** Python 3.x · Flask · SQLite · JSON REST API

---

## Objective

Design and implement a lightweight, serverless-style REST API for supply chain management using Python and Flask. The API demonstrates how backend functions handle input and return structured JSON output, supporting inventory tracking, order processing, and supplier management — core pillars of supply chain scalability.

---

## Project Structure

```
supply-chain-api/
├── app/
│   ├── __init__.py        # Application factory, blueprints, dashboard endpoint
│   ├── models.py          # Row serialisers (DB row → JSON dict)
│   ├── config.py          # Environment-based configuration
│   ├── utils.py           # DB helpers, response builders, validators
│   └── routes/
│       ├── __init__.py
│       ├── inventory.py   # Inventory endpoints
│       ├── orders.py      # Order endpoints
│       └── suppliers.py   # Supplier endpoints
├── tests/
│   └── test_api.py        # Automated test suite (pytest)
├── seed_data.py           # Populate DB with sample data
├── requirements.txt
├── README.md
└── run.py                 # Entry point
```

---

## Installation

### 1. Clone / Download the project

```bash
cd supply-chain-api
```

### 2. (Recommended) Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. (Optional) Seed the database with sample data

```bash
python seed_data.py
```

This inserts 5 Indian suppliers, 11 inventory items (electronics, raw materials, packaging, industrial), and 5 sample orders.

---

## Running the API

```bash
python run.py
```

The server starts at **http://127.0.0.1:5000**

---

## Running Tests

```bash
python -m pytest tests/ -v
```

All tests use an isolated in-memory SQLite database — no setup required.

---

## API Reference

All responses follow a consistent envelope:

```json
{ "success": true,  "data": { ... } }
{ "success": false, "error": "message" }
```

---

### Dashboard

#### `GET /api/dashboard`

Returns a high-level summary of the entire supply chain.

**Response:**
```json
{
  "success": true,
  "data": {
    "total_products": 11,
    "total_orders": 5,
    "low_stock_count": 3,
    "orders_by_status": {
      "pending": 2,
      "shipped": 1,
      "delivered": 2
    },
    "top_supplier": { "name": "Tata Electronics Pvt. Ltd.", "rating": 4.8 },
    "total_inventory_value": 987650.00
  }
}
```

---

### Suppliers

#### `GET /api/suppliers`

List all suppliers. Optional: `?min_rating=4.0`

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "name": "Tata Electronics Pvt. Ltd.",
      "contact_email": "procurement@tataelectronics.in",
      "phone": "+91-22-66658000",
      "address": "Bombay House, Mumbai",
      "rating": 4.8,
      "created_at": "2024-01-15T10:30:00"
    }
  ]
}
```

#### `POST /api/suppliers`

Register a new supplier.

**Request Body:**
```json
{
  "name": "New Supplier Ltd.",
  "contact_email": "contact@newsupplier.in",
  "phone": "+91-80-12345678",
  "address": "456 Industrial Area, Bengaluru",
  "rating": 4.1
}
```

**Response (201 Created):**
```json
{
  "success": true,
  "data": { "id": 6, "name": "New Supplier Ltd.", ... }
}
```

#### `GET /api/suppliers/<id>`

Fetch a single supplier by ID.

---

### Inventory

#### `GET /api/inventory`

List all inventory items.

Query params:
- `?category=Electronics` — filter by category
- `?low_stock=true` — only items where `quantity < reorder_level`

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "product_name": "Microcontroller ATmega328P",
      "sku": "ELEC-MCU-001",
      "category": "Electronics",
      "quantity": 150,
      "reorder_level": 30,
      "unit_price": 185.00,
      "supplier_id": 1,
      "last_updated": "2024-01-15T10:30:00",
      "low_stock": false
    }
  ]
}
```

#### `POST /api/inventory`

Add a new product. Required: `product_name`, `sku`, `unit_price`

**Request Body:**
```json
{
  "product_name": "New Component",
  "sku": "COMP-NEW-001",
  "category": "Electronics",
  "quantity": 100,
  "reorder_level": 20,
  "unit_price": 250.00,
  "supplier_id": 1
}
```

#### `GET /api/inventory/<id>`

Fetch a single inventory item by ID.

#### `PUT /api/inventory/<id>`

Update one or more fields. Any subset of: `quantity`, `reorder_level`, `unit_price`, `category`, `supplier_id`.

**Request Body:**
```json
{ "quantity": 500, "unit_price": 199.99 }
```

---

### Orders

#### `GET /api/orders`

List all orders.

Query params:
- `?status=pending` / `shipped` / `delivered`
- `?customer=Arjun` — partial name match

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "order_date": "2024-01-15T11:00:00",
      "product_id": 1,
      "quantity": 5,
      "status": "delivered",
      "total_price": 925.00,
      "customer_name": "Arjun Mehta"
    }
  ]
}
```

#### `POST /api/orders`

Create a new order. Required: `product_id`, `quantity`, `customer_name`

- Automatically deducts stock from inventory.
- Automatically calculates `total_price = unit_price × quantity`.
- Returns `400` if insufficient stock.

**Request Body:**
```json
{
  "product_id": 1,
  "quantity": 10,
  "customer_name": "Neha Joshi"
}
```

**Response (201 Created):**
```json
{
  "success": true,
  "data": {
    "id": 6,
    "product_id": 1,
    "quantity": 10,
    "status": "pending",
    "total_price": 1850.00,
    "customer_name": "Neha Joshi",
    "order_date": "2024-01-15T12:00:00"
  }
}
```

#### `GET /api/orders/<id>`

Fetch a single order by ID.

#### `PATCH /api/orders/<id>/status`

Advance order status along the allowed flow:  
`pending` → `shipped` → `delivered`

Skipping a step or going backward returns `400`.

**Request Body:**
```json
{ "status": "shipped" }
```

---

## Error Responses

| HTTP Code | Meaning                        |
|-----------|--------------------------------|
| 200       | OK                             |
| 201       | Created                        |
| 400       | Bad Request (validation error) |
| 404       | Resource not found             |
| 405       | Method not allowed             |
| 409       | Conflict (duplicate entry)     |
| 500       | Internal server error          |

---

## Testing with Postman

1. Open Postman → **New Collection** → name it "Supply Chain API"
2. Set base URL variable: `{{base_url}}` = `http://127.0.0.1:5000`
3. Add requests for each endpoint above:
   - Set **Method** and **URL**
   - For POST/PUT/PATCH: set **Body → raw → JSON** and paste the request body
4. Send each request and verify the response

**Quick smoke test sequence:**
1. `POST /api/suppliers` — create a supplier
2. `POST /api/inventory` — add a product (use the supplier id)
3. `POST /api/orders` — place an order
4. `PATCH /api/orders/1/status` with `{"status": "shipped"}`
5. `GET /api/dashboard` — verify counts updated

---

## Screenshots

> *(Add screenshots of Postman requests and responses here)*

| Description              | Screenshot |
|--------------------------|------------|
| Dashboard response       | *(paste)* |
| Create order response    | *(paste)* |
| Low stock filter         | *(paste)* |
| Status transition        | *(paste)* |

---

## Environment Variables

| Variable        | Default                  | Description              |
|-----------------|--------------------------|--------------------------|
| `SECRET_KEY`    | `dev-secret-key-...`     | Flask secret key         |
| `DEBUG`         | `true`                   | Debug mode               |
| `DATABASE_PATH` | `supply_chain.db`        | Path to SQLite database  |
| `CORS_ORIGINS`  | `*`                      | Allowed CORS origins     |

---

*BCA Final Year Project — PID: PRJN26-040*
