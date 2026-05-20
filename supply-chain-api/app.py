"""
app.py — Desktop GUI for Supply Chain Scalability API
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040

Run Flask server first:   python run.py
Then launch this GUI:     python app.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
import requests

BASE_URL = "http://127.0.0.1:5000/api"

# ── Colour palette ─────────────────────────────────────────────────────────────
BG       = "#1e1e2e"
PANEL    = "#2a2a3e"
CARD     = "#313150"
ACCENT   = "#7c6af7"
ACCENT2  = "#56cfb2"
DANGER   = "#f87171"
WARNING  = "#fbbf24"
SUCCESS  = "#4ade80"
TEXT     = "#e2e8f0"
TEXT_DIM = "#94a3b8"
BORDER   = "#3f3f60"
ROW_ALT  = "#252538"
ROW_SEL  = "#4c3f9e"

FONT_TITLE  = ("Segoe UI", 22, "bold")
FONT_HEAD   = ("Segoe UI", 13, "bold")
FONT_BODY   = ("Segoe UI", 11)
FONT_SMALL  = ("Segoe UI", 9)
FONT_CARD_N = ("Segoe UI", 30, "bold")
FONT_CARD_L = ("Segoe UI", 10)


# ══════════════════════════════════════════════════════════════════════════════
# API helper
# ══════════════════════════════════════════════════════════════════════════════

def api(method, path, payload=None):
    """Call the Flask API. Returns (True, data) or (False, error_message)."""
    try:
        url = f"{BASE_URL}{path}"
        r = getattr(requests, method)(url, json=payload, timeout=5)
        body = r.json()
        if body.get("success"):
            return True, body["data"]
        return False, body.get("error", "Unknown error")
    except requests.exceptions.ConnectionError:
        return False, (
            "Cannot connect to the Flask server.\n\n"
            "Please start it first in a terminal:\n\n"
            "    python run.py"
        )
    except Exception as e:
        return False, str(e)


# ══════════════════════════════════════════════════════════════════════════════
# Reusable widgets
# ══════════════════════════════════════════════════════════════════════════════

class StyledButton(tk.Button):
    """Flat button with hover highlight."""
    def __init__(self, parent, text, command=None, color=ACCENT,
                 text_color=TEXT, **kw):
        super().__init__(
            parent, text=text, command=command,
            bg=color, fg=text_color, activebackground=color,
            activeforeground=TEXT, relief="flat", cursor="hand2",
            font=FONT_BODY, padx=16, pady=6, bd=0, **kw
        )
        self._color = color
        self.bind("<Enter>", lambda e: self.config(bg=self._lighten(color)))
        self.bind("<Leave>", lambda e: self.config(bg=color))

    @staticmethod
    def _lighten(hex_color):
        h = hex_color.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return f"#{min(255,r+25):02x}{min(255,g+25):02x}{min(255,b+25):02x}"


class StatCard(tk.Frame):
    """Dashboard KPI card."""
    def __init__(self, parent, label, value, color=ACCENT2, **kw):
        super().__init__(parent, bg=CARD, padx=20, pady=16, **kw)
        self._var = tk.StringVar(value=str(value))
        tk.Label(self, textvariable=self._var,
                 font=FONT_CARD_N, fg=color, bg=CARD).pack()
        tk.Label(self, text=label,
                 font=FONT_CARD_L, fg=TEXT_DIM, bg=CARD).pack()

    def update_value(self, v):
        self._var.set(str(v))


class StyledTable(tk.Frame):
    """
    Treeview with scrollbars, alternating row colours.

    Key design: raw API dicts are stored alongside display rows so that
    selected_raw() always returns the original unformatted data — this
    prevents formatted strings like '₹185.00' from breaking edit dialogs.
    """

    def __init__(self, parent, columns, **kw):
        super().__init__(parent, bg=BG, **kw)
        self.columns   = columns
        self._raw_data = []          # ← stores unformatted dicts

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("SC.Treeview",
                        background=PANEL, foreground=TEXT,
                        fieldbackground=PANEL, rowheight=28,
                        font=FONT_BODY, borderwidth=0)
        style.configure("SC.Treeview.Heading",
                        background=CARD, foreground=ACCENT,
                        font=("Segoe UI", 10, "bold"), relief="flat")
        style.map("SC.Treeview",
                  background=[("selected", ROW_SEL)],
                  foreground=[("selected", TEXT)])

        self.tree = ttk.Treeview(
            self, columns=list(columns.keys()),
            show="headings", style="SC.Treeview", selectmode="browse"
        )
        for col, width in columns.items():
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="w", minwidth=40)

        vsb = ttk.Scrollbar(self, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def load(self, rows, formatters=None):
        """Load rows into the table.

        ``formatters`` — {col_name: func(value)} — for display only.
        The original ``rows`` list is saved as-is in _raw_data.
        """
        self._raw_data = list(rows)               # save raw dicts
        for item in self.tree.get_children():
            self.tree.delete(item)

        for i, row in enumerate(rows):
            values = []
            for col in self.columns:
                val = row.get(col, "")
                if formatters and col in formatters:
                    val = formatters[col](val)    # format for display only
                values.append(val)
            tag = "even" if i % 2 == 0 else "odd"
            # Use row index as iid so selected_raw() can look it up directly
            self.tree.insert("", "end", iid=str(i), values=values, tags=(tag,))

        self.tree.tag_configure("even", background=PANEL)
        self.tree.tag_configure("odd",  background=ROW_ALT)

    def selected_raw(self):
        """Return the raw (unformatted) dict for the currently selected row."""
        sel = self.tree.selection()
        if not sel:
            return None
        try:
            return self._raw_data[int(sel[0])]
        except (IndexError, ValueError):
            return None


# ══════════════════════════════════════════════════════════════════════════════
# Toast notification (non-blocking success banner)
# ══════════════════════════════════════════════════════════════════════════════

class Toast:
    """A small status bar label at the bottom of a given frame."""
    def __init__(self, parent):
        self._lbl = tk.Label(parent, text="", font=FONT_SMALL,
                             fg=SUCCESS, bg=PANEL, anchor="w",
                             padx=16, pady=5)
        self._lbl.pack(side="bottom", fill="x")
        self._job = None

    def show(self, message, color=SUCCESS):
        if self._job:
            self._lbl.after_cancel(self._job)
        self._lbl.config(text=f"  ✓  {message}", fg=color)
        self._job = self._lbl.after(4000, lambda: self._lbl.config(text=""))


# ══════════════════════════════════════════════════════════════════════════════
# Base modal dialog
# ══════════════════════════════════════════════════════════════════════════════

class FormDialog(tk.Toplevel):
    """Base class for all pop-up forms."""

    def __init__(self, parent, title, width=440):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=BG)
        self.resizable(False, False)
        self.grab_set()

        # centre on parent window
        pw = parent.winfo_rootx() + parent.winfo_width()  // 2
        ph = parent.winfo_rooty() + parent.winfo_height() // 2
        self.geometry(f"{width}+{pw - width // 2}+{ph - 220}")

        tk.Label(self, text=title, font=FONT_HEAD, fg=ACCENT,
                 bg=BG, pady=14).pack(fill="x", padx=20)

        self._form = tk.Frame(self, bg=BG)
        self._form.pack(fill="both", expand=True, padx=20)
        self._form.columnconfigure(0, weight=1)

        # error label inside form
        self._err_var = tk.StringVar()
        self._err_lbl = tk.Label(self._form, textvariable=self._err_var,
                                 font=FONT_SMALL, fg=DANGER, bg=BG,
                                 wraplength=width - 40, justify="left")

        self._btn_row = tk.Frame(self, bg=BG, pady=14)
        self._btn_row.pack(fill="x", padx=20)

    def _show_error(self, msg):
        self._err_var.set(msg)
        self._err_lbl.grid(row=99, column=0, sticky="w", pady=(8, 0))

    def _clear_error(self):
        self._err_var.set("")
        self._err_lbl.grid_remove()

    def _field(self, label, var, row, **entry_kw):
        tk.Label(self._form, text=label, font=FONT_SMALL,
                 fg=TEXT_DIM, bg=BG, anchor="w").grid(
            row=row * 2, column=0, sticky="w", pady=(10, 0))
        e = tk.Entry(self._form, textvariable=var, font=FONT_BODY,
                     bg=CARD, fg=TEXT, insertbackground=TEXT,
                     relief="flat", bd=6, **entry_kw)
        e.grid(row=row * 2 + 1, column=0, sticky="ew", ipady=5)
        return e

    def _dropdown(self, label, var, choices, row):
        tk.Label(self._form, text=label, font=FONT_SMALL,
                 fg=TEXT_DIM, bg=BG, anchor="w").grid(
            row=row * 2, column=0, sticky="w", pady=(10, 0))
        cb = ttk.Combobox(self._form, textvariable=var, values=choices,
                          state="readonly", font=FONT_BODY)
        ttk.Style().configure("TCombobox",
                              fieldbackground=CARD, background=CARD,
                              foreground=TEXT)
        cb.grid(row=row * 2 + 1, column=0, sticky="ew", ipady=4)
        return cb

    def _info_row(self, text, row):
        """Read-only info label inside the form."""
        frm = tk.Frame(self._form, bg=CARD, padx=12, pady=8)
        frm.grid(row=row, column=0, sticky="ew", pady=(4, 0))
        tk.Label(frm, text=text, font=FONT_SMALL, fg=TEXT_DIM,
                 bg=CARD, anchor="w", wraplength=380).pack(fill="x")

    def _buttons(self, submit_label, submit_cmd):
        StyledButton(self._btn_row, "Cancel", self.destroy,
                     color=PANEL).pack(side="right", padx=4)
        StyledButton(self._btn_row, submit_label, submit_cmd,
                     color=ACCENT).pack(side="right", padx=4)


# ══════════════════════════════════════════════════════════════════════════════
# Supplier dialogs
# ══════════════════════════════════════════════════════════════════════════════

class AddSupplierDialog(FormDialog):
    def __init__(self, parent, on_success):
        super().__init__(parent, "Add New Supplier", width=420)
        self._cb = on_success
        self.v_name   = tk.StringVar()
        self.v_email  = tk.StringVar()
        self.v_phone  = tk.StringVar()
        self.v_addr   = tk.StringVar()
        self.v_rating = tk.StringVar(value="4.0")
        self._field("Supplier Name  *",  self.v_name,   0)
        self._field("Contact Email  *",  self.v_email,  1)
        self._field("Phone",             self.v_phone,  2)
        self._field("Address",           self.v_addr,   3)
        self._field("Rating  (0.0 – 5.0)", self.v_rating, 4)
        self._buttons("Add Supplier", self._submit)

    def _submit(self):
        self._clear_error()
        name  = self.v_name.get().strip()
        email = self.v_email.get().strip()
        if not name:
            self._show_error("Supplier Name is required."); return
        if not email:
            self._show_error("Contact Email is required."); return
        try:
            rating = float(self.v_rating.get())
            if not (0.0 <= rating <= 5.0):
                raise ValueError
        except ValueError:
            self._show_error("Rating must be a number between 0.0 and 5.0."); return

        ok, data = api("post", "/suppliers", {
            "name":          name,
            "contact_email": email,
            "phone":         self.v_phone.get().strip(),
            "address":       self.v_addr.get().strip(),
            "rating":        rating,
        })
        if ok:
            self.destroy(); self._cb(data)
        else:
            self._show_error(data)


# ══════════════════════════════════════════════════════════════════════════════
# Inventory dialogs
# ══════════════════════════════════════════════════════════════════════════════

class AddInventoryDialog(FormDialog):
    def __init__(self, parent, suppliers, on_success):
        super().__init__(parent, "Add Inventory Item", width=450)
        self._cb = on_success
        self._sup_map = {
            f"{s['name']}  (id: {s['id']})": s["id"] for s in suppliers
        }
        self.v_name    = tk.StringVar()
        self.v_sku     = tk.StringVar()
        self.v_cat     = tk.StringVar(value="Electronics")
        self.v_qty     = tk.StringVar(value="0")
        self.v_reorder = tk.StringVar(value="10")
        self.v_price   = tk.StringVar()
        self.v_sup     = tk.StringVar()

        self._field("Product Name  *",    self.v_name,   0)
        self._field("SKU  *",             self.v_sku,    1)
        self._dropdown("Category", self.v_cat,
                       ["Electronics", "Raw Materials", "Packaging",
                        "Industrial", "General"], 2)
        self._field("Quantity",           self.v_qty,    3)
        self._field("Reorder Level",      self.v_reorder, 4)
        self._field("Unit Price (₹)  *",  self.v_price,  5)
        if self._sup_map:
            self._dropdown("Supplier", self.v_sup,
                           list(self._sup_map.keys()), 6)
        self._buttons("Add Item", self._submit)

    def _submit(self):
        self._clear_error()
        name  = self.v_name.get().strip()
        sku   = self.v_sku.get().strip()
        price_str = self.v_price.get().strip()

        if not name:
            self._show_error("Product Name is required."); return
        if not sku:
            self._show_error("SKU is required."); return
        if not price_str:
            self._show_error("Unit Price is required."); return

        try:
            qty = int(self.v_qty.get() or 0)
            if qty < 0: raise ValueError
        except ValueError:
            self._show_error("Quantity must be a whole number >= 0."); return

        try:
            reorder = int(self.v_reorder.get() or 10)
            if reorder <= 0: raise ValueError
        except ValueError:
            self._show_error("Reorder Level must be a positive whole number."); return

        try:
            price = float(price_str)
            if price <= 0: raise ValueError
        except ValueError:
            self._show_error("Unit Price must be a positive number (e.g. 250.00)."); return

        ok, data = api("post", "/inventory", {
            "product_name":  name,
            "sku":           sku,
            "category":      self.v_cat.get(),
            "quantity":      qty,
            "reorder_level": reorder,
            "unit_price":    price,
            "supplier_id":   self._sup_map.get(self.v_sup.get()),
        })
        if ok:
            self.destroy(); self._cb(data)
        else:
            self._show_error(data)


class UpdateStockDialog(FormDialog):
    """
    Edit quantity, reorder level, and unit price for an existing inventory item.

    Receives a raw dict from StyledTable.selected_raw() — NOT a formatted
    display tuple — so values are always clean numbers.
    """
    def __init__(self, parent, item: dict, on_success):
        name = item.get("product_name", "Item")
        super().__init__(parent, f"Update Stock — {name}", width=420)
        self._cb      = on_success
        self._item_id = item["id"]

        # info banner showing current state
        self._info_row(
            f"SKU: {item['sku']}   |   Category: {item['category']}   "
            f"|   Supplier ID: {item.get('supplier_id', '—')}",
            row=0
        )

        # pre-fill with CURRENT raw values (integers / floats, never formatted strings)
        self.v_qty     = tk.StringVar(value=str(item["quantity"]))
        self.v_reorder = tk.StringVar(value=str(item["reorder_level"]))
        self.v_price   = tk.StringVar(value=str(item["unit_price"]))

        self._field("New Quantity",      self.v_qty,     1)
        self._field("Reorder Level",     self.v_reorder, 2)
        self._field("Unit Price (₹)",    self.v_price,   3)
        self._buttons("Update", self._submit)

    def _submit(self):
        self._clear_error()
        try:
            qty = int(self.v_qty.get())
            if qty < 0: raise ValueError
        except ValueError:
            self._show_error("Quantity must be a whole number (0 or more)."); return

        try:
            reorder = int(self.v_reorder.get())
            if reorder <= 0: raise ValueError
        except ValueError:
            self._show_error("Reorder Level must be a positive whole number."); return

        try:
            price = float(self.v_price.get())
            if price <= 0: raise ValueError
        except ValueError:
            self._show_error("Unit Price must be a positive number (e.g. 185.00)."); return

        ok, data = api("put", f"/inventory/{self._item_id}", {
            "quantity":      qty,
            "reorder_level": reorder,
            "unit_price":    price,
        })
        if ok:
            self.destroy(); self._cb(data)
        else:
            self._show_error(data)


# ══════════════════════════════════════════════════════════════════════════════
# Order dialogs
# ══════════════════════════════════════════════════════════════════════════════

class PlaceOrderDialog(FormDialog):
    def __init__(self, parent, products, on_success):
        super().__init__(parent, "Place New Order", width=480)
        self._cb = on_success
        # map display label → raw product dict (keep full dict so we can show price preview)
        self._products = {
            f"{p['product_name']}  —  ₹{p['unit_price']}  (stock: {p['quantity']})": p
            for p in products
        }
        self.v_prod = tk.StringVar()
        self.v_qty  = tk.StringVar(value="1")
        self.v_cust = tk.StringVar()

        self._dropdown("Select Product  *", self.v_prod,
                       list(self._products.keys()), 0)

        # price preview label (updates when product changes)
        self._preview_var = tk.StringVar(value="")
        tk.Label(self._form, textvariable=self._preview_var,
                 font=FONT_SMALL, fg=ACCENT2, bg=BG, anchor="w").grid(
            row=1, column=0, sticky="w")

        self._field("Quantity  *",       self.v_qty,  1)
        self._field("Customer Name  *",  self.v_cust, 2)
        self._buttons("Place Order", self._submit)

        # bind live total preview
        self.v_prod.trace_add("write", self._update_preview)
        self.v_qty.trace_add("write",  self._update_preview)

    def _update_preview(self, *_):
        prod = self._products.get(self.v_prod.get())
        if not prod:
            self._preview_var.set(""); return
        try:
            qty   = int(self.v_qty.get() or 0)
            total = round(prod["unit_price"] * qty, 2)
            self._preview_var.set(
                f"  Total:  ₹{total:,.2f}   (unit ₹{prod['unit_price']} × {qty})"
            )
        except (ValueError, TypeError):
            self._preview_var.set("")

    def _submit(self):
        self._clear_error()
        prod = self._products.get(self.v_prod.get())
        if not prod:
            self._show_error("Please select a product."); return

        cust = self.v_cust.get().strip()
        if not cust:
            self._show_error("Customer Name is required."); return

        try:
            qty = int(self.v_qty.get())
            if qty <= 0: raise ValueError
        except ValueError:
            self._show_error("Quantity must be a positive whole number."); return

        if qty > prod["quantity"]:
            self._show_error(
                f"Not enough stock. Available: {prod['quantity']}, Requested: {qty}."
            ); return

        ok, data = api("post", "/orders", {
            "product_id":    prod["id"],
            "quantity":      qty,
            "customer_name": cust,
        })
        if ok:
            self.destroy(); self._cb(data)
        else:
            self._show_error(data)


class UpdateStatusDialog(FormDialog):
    """
    Advances an order's status along: pending → shipped → delivered.

    Receives a raw dict from StyledTable.selected_raw() so the status
    field is always a clean string ('pending', 'shipped', 'delivered').
    """
    FLOW = {"pending": "shipped", "shipped": "delivered"}
    STATUS_COLOR = {
        "pending":   WARNING,
        "shipped":   ACCENT,
        "delivered": SUCCESS,
    }

    def __init__(self, parent, order: dict, on_success):
        super().__init__(parent, f"Update Order #{order['id']}", width=400)
        self._cb       = on_success
        self._order_id = order["id"]
        cur    = order["status"]         # raw string — no emoji stripping needed
        next_s = self.FLOW.get(cur)

        # order summary info
        self._info_row(
            f"Customer: {order['customer_name']}   |   "
            f"Product ID: {order['product_id']}   |   "
            f"Qty: {order['quantity']}   |   "
            f"Total: ₹{order['total_price']:,.2f}",
            row=0
        )

        # current status badge
        badge = tk.Frame(self._form, bg=BG)
        badge.grid(row=1, column=0, sticky="w", pady=(14, 0))
        tk.Label(badge, text="Current Status:", font=FONT_SMALL,
                 fg=TEXT_DIM, bg=BG).pack(side="left")
        tk.Label(badge, text=f"  {cur.upper()}  ",
                 font=("Segoe UI", 11, "bold"),
                 fg=BG, bg=self.STATUS_COLOR.get(cur, ACCENT),
                 padx=8, pady=3, relief="flat").pack(side="left", padx=8)

        if not next_s:
            tk.Label(self._form,
                     text="This order has been delivered.\nNo further status updates are possible.",
                     font=FONT_BODY, fg=TEXT_DIM, bg=BG).grid(
                row=2, column=0, sticky="w", pady=12)
            StyledButton(self._btn_row, "Close", self.destroy,
                         color=PANEL).pack(side="right")
            return

        # arrow → next status
        arrow = tk.Frame(self._form, bg=BG)
        arrow.grid(row=2, column=0, sticky="w", pady=14)
        tk.Label(arrow, text="Advance to  →", font=FONT_SMALL,
                 fg=TEXT_DIM, bg=BG).pack(side="left")
        tk.Label(arrow, text=f"  {next_s.upper()}  ",
                 font=("Segoe UI", 11, "bold"),
                 fg=BG, bg=self.STATUS_COLOR.get(next_s, ACCENT2),
                 padx=8, pady=3).pack(side="left", padx=8)

        self._next = next_s
        self._buttons(f"Mark as {next_s.title()}", self._submit)

    def _submit(self):
        ok, data = api("patch", f"/orders/{self._order_id}/status",
                       {"status": self._next})
        if ok:
            self.destroy(); self._cb(data)
        else:
            self._show_error(data)


# ══════════════════════════════════════════════════════════════════════════════
# Tab pages
# ══════════════════════════════════════════════════════════════════════════════

class DashboardTab(tk.Frame):
    def __init__(self, parent, toast):
        super().__init__(parent, bg=BG)
        self._toast = toast
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=BG, pady=20)
        hdr.pack(fill="x", padx=30)
        tk.Label(hdr, text="Supply Chain Dashboard",
                 font=FONT_TITLE, fg=TEXT, bg=BG).pack(side="left")
        StyledButton(hdr, "↺  Refresh", self.refresh,
                     color=ACCENT2).pack(side="right")

        # ── KPI cards ──────────────────────────────────────────────────────
        cards_row = tk.Frame(self, bg=BG)
        cards_row.pack(fill="x", padx=30, pady=(0, 20))
        self._cards = {}
        defs = [
            ("total_products",        "Total Products",      ACCENT),
            ("total_orders",          "Total Orders",        ACCENT2),
            ("low_stock_count",       "Low Stock Alerts",    DANGER),
            ("total_inventory_value", "Inventory Value (₹)", WARNING),
        ]
        for i, (key, label, color) in enumerate(defs):
            card = StatCard(cards_row, label, "—", color=color)
            card.grid(row=0, column=i, padx=8, sticky="ew", ipadx=10)
            cards_row.columnconfigure(i, weight=1)
            self._cards[key] = card

        # ── Middle row ─────────────────────────────────────────────────────
        mid = tk.Frame(self, bg=BG)
        mid.pack(fill="x", padx=30, pady=(0, 20))
        mid.columnconfigure(0, weight=1)
        mid.columnconfigure(1, weight=1)

        stat_box = tk.LabelFrame(mid, text="  Orders by Status  ",
                                 font=FONT_SMALL, fg=TEXT_DIM, bg=CARD,
                                 bd=1, relief="flat", padx=20, pady=14)
        stat_box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self._status_vars = {}
        for s, color in [("pending", WARNING), ("shipped", ACCENT),
                         ("delivered", SUCCESS)]:
            row = tk.Frame(stat_box, bg=CARD)
            row.pack(fill="x", pady=5)
            tk.Label(row, text=s.title(), font=FONT_BODY, fg=TEXT_DIM,
                     bg=CARD, width=12, anchor="w").pack(side="left")
            v = tk.StringVar(value="—")
            tk.Label(row, textvariable=v,
                     font=("Segoe UI", 14, "bold"), fg=color,
                     bg=CARD).pack(side="right")
            self._status_vars[s] = v

        sup_box = tk.LabelFrame(mid, text="  Top Rated Supplier  ",
                                font=FONT_SMALL, fg=TEXT_DIM, bg=CARD,
                                bd=1, relief="flat", padx=20, pady=14)
        sup_box.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self._sup_name   = tk.StringVar(value="—")
        self._sup_rating = tk.StringVar(value="")
        tk.Label(sup_box, textvariable=self._sup_name,
                 font=("Segoe UI", 15, "bold"), fg=ACCENT2, bg=CARD,
                 wraplength=260).pack(pady=(8, 4))
        tk.Label(sup_box, textvariable=self._sup_rating,
                 font=FONT_BODY, fg=TEXT_DIM, bg=CARD).pack()

        # ── Low stock table ────────────────────────────────────────────────
        tk.Label(self, text="  ⚠  Low Stock Items",
                 font=FONT_HEAD, fg=DANGER, bg=BG,
                 anchor="w").pack(fill="x", padx=30, pady=(4, 0))

        cols = {"id": 40, "product_name": 200, "sku": 130,
                "category": 110, "quantity": 70, "reorder_level": 80,
                "unit_price": 110, "supplier_id": 80}
        self._low_table = StyledTable(self, cols)
        self._low_table.pack(fill="both", expand=True, padx=30, pady=(4, 20))
        self.refresh()

    def refresh(self):
        ok, data = api("get", "/dashboard")
        if not ok:
            messagebox.showerror("Connection Error", data); return

        self._cards["total_products"].update_value(data["total_products"])
        self._cards["total_orders"].update_value(data["total_orders"])
        self._cards["low_stock_count"].update_value(data["low_stock_count"])
        val = data.get("total_inventory_value", 0)
        self._cards["total_inventory_value"].update_value(f"{val:,.0f}")

        for s, v in self._status_vars.items():
            v.set(str(data.get("orders_by_status", {}).get(s, 0)))

        ts = data.get("top_supplier")
        self._sup_name.set(ts["name"] if ts else "No suppliers yet")
        self._sup_rating.set(f"Rating: {ts['rating']} / 5.0  ★" if ts else "")

        ok2, items = api("get", "/inventory?low_stock=true")
        if ok2:
            self._low_table.load(items, formatters={
                "unit_price": lambda v: f"₹{v:,.2f}",
            })


class InventoryTab(tk.Frame):
    def __init__(self, parent, toast):
        super().__init__(parent, bg=BG)
        self._toast      = toast
        self._cat_filter = tk.StringVar(value="All")
        self._build()

    def _build(self):
        tb = tk.Frame(self, bg=BG, pady=12)
        tb.pack(fill="x", padx=20)
        tk.Label(tb, text="Inventory", font=FONT_HEAD, fg=TEXT,
                 bg=BG).pack(side="left", padx=8)
        StyledButton(tb, "+ Add Item",      self._add,    color=ACCENT).pack(side="left", padx=4)
        StyledButton(tb, "✏  Update Stock", self._update, color=ACCENT2).pack(side="left", padx=4)
        StyledButton(tb, "↺  Refresh",      self.refresh, color=PANEL).pack(side="left", padx=4)
        StyledButton(tb, "⚠  Low Stock Only",
                     lambda: self.refresh(low_only=True),
                     color=DANGER).pack(side="right", padx=8)

        flt = tk.Frame(tb, bg=BG)
        flt.pack(side="right")
        tk.Label(flt, text="Filter:", font=FONT_SMALL,
                 fg=TEXT_DIM, bg=BG).pack(side="left")
        cb = ttk.Combobox(flt, textvariable=self._cat_filter, width=14,
                          values=["All", "Electronics", "Raw Materials",
                                  "Packaging", "Industrial", "General"],
                          state="readonly", font=FONT_BODY)
        cb.pack(side="left", padx=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        cols = {
            "id": 40, "product_name": 185, "sku": 120,
            "category": 110, "quantity": 70, "reorder_level": 90,
            "unit_price": 110, "low_stock": 80,
            "supplier_id": 80, "last_updated": 155,
        }
        self._table = StyledTable(self, cols)
        self._table.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        # click anywhere in table row to select
        self._table.tree.bind("<ButtonRelease-1>", lambda e: None)
        self.refresh()

    def refresh(self, low_only=False):
        cat = self._cat_filter.get()
        path = "/inventory"
        params = []
        if cat != "All":
            params.append(f"category={cat}")
        if low_only:
            params.append("low_stock=true")
        if params:
            path += "?" + "&".join(params)

        ok, items = api("get", path)
        if not ok:
            messagebox.showerror("Error", items); return

        self._table.load(items, formatters={
            "unit_price": lambda v: f"₹{v:,.2f}",
            "low_stock":  lambda v: "⚠  Low" if v else "✓  OK",
        })

    def _add(self):
        ok, sups = api("get", "/suppliers")
        def on_done(data):
            self.refresh()
            self._toast.show(f"Added:  {data['product_name']}  (SKU: {data['sku']})")
        AddInventoryDialog(self, sups if ok else [], on_done)

    def _update(self):
        raw = self._table.selected_raw()   # ← raw dict, not formatted tuple
        if not raw:
            messagebox.showwarning(
                "No Selection",
                "Please click on a row in the table to select an item first."
            ); return

        def on_done(data):
            self.refresh()
            self._toast.show(
                f"Updated:  {data['product_name']}  "
                f"— Qty: {data['quantity']}  |  ₹{data['unit_price']}"
            )
        UpdateStockDialog(self, raw, on_done)


class OrdersTab(tk.Frame):
    def __init__(self, parent, toast):
        super().__init__(parent, bg=BG)
        self._toast         = toast
        self._status_filter = tk.StringVar(value="All")
        self._build()

    def _build(self):
        tb = tk.Frame(self, bg=BG, pady=12)
        tb.pack(fill="x", padx=20)
        tk.Label(tb, text="Orders", font=FONT_HEAD, fg=TEXT,
                 bg=BG).pack(side="left", padx=8)
        StyledButton(tb, "+ Place Order",     self._place,   color=ACCENT).pack(side="left", padx=4)
        StyledButton(tb, "↑  Advance Status", self._advance, color=ACCENT2).pack(side="left", padx=4)
        StyledButton(tb, "↺  Refresh",        self.refresh,  color=PANEL).pack(side="left", padx=4)

        flt = tk.Frame(tb, bg=BG)
        flt.pack(side="right", padx=8)
        tk.Label(flt, text="Status:", font=FONT_SMALL,
                 fg=TEXT_DIM, bg=BG).pack(side="left")
        cb = ttk.Combobox(flt, textvariable=self._status_filter, width=12,
                          values=["All", "pending", "shipped", "delivered"],
                          state="readonly", font=FONT_BODY)
        cb.pack(side="left", padx=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        cols = {
            "id": 40, "customer_name": 185, "product_id": 85,
            "quantity": 70, "status": 105, "total_price": 125, "order_date": 155,
        }
        self._table = StyledTable(self, cols)
        self._table.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        self.refresh()

    def refresh(self):
        s = self._status_filter.get()
        path = "/orders" + (f"?status={s}" if s != "All" else "")
        ok, orders = api("get", path)
        if not ok:
            messagebox.showerror("Error", orders); return

        # Store raw dicts; status displayed with colour indicator (text only, no emoji)
        self._table.load(orders, formatters={
            "total_price": lambda v: f"₹{v:,.2f}",
            "status": lambda v: {
                "pending":   "[ pending  ]",
                "shipped":   "[ shipped  ]",
                "delivered": "[ delivered]",
            }.get(v, v),
        })

    def _place(self):
        ok, products = api("get", "/inventory")
        if not ok:
            messagebox.showerror("Error", products); return
        available = [p for p in products if p["quantity"] > 0]
        if not available:
            messagebox.showwarning("No Stock",
                                   "All products are currently out of stock."); return

        def on_done(data):
            self.refresh()
            self._toast.show(
                f"Order #{data['id']} placed for {data['customer_name']}  "
                f"— ₹{data['total_price']:,.2f}"
            )
        PlaceOrderDialog(self, available, on_done)

    def _advance(self):
        raw = self._table.selected_raw()   # ← raw dict with clean status string
        if not raw:
            messagebox.showwarning(
                "No Selection",
                "Please click on an order row to select it first."
            ); return

        def on_done(data):
            self.refresh()
            self._toast.show(
                f"Order #{data['id']}  status updated to  {data['status'].upper()}"
            )
        UpdateStatusDialog(self, raw, on_done)


class SuppliersTab(tk.Frame):
    def __init__(self, parent, toast):
        super().__init__(parent, bg=BG)
        self._toast = toast
        self._build()

    def _build(self):
        tb = tk.Frame(self, bg=BG, pady=12)
        tb.pack(fill="x", padx=20)
        tk.Label(tb, text="Suppliers", font=FONT_HEAD, fg=TEXT,
                 bg=BG).pack(side="left", padx=8)
        StyledButton(tb, "+ Add Supplier", self._add,    color=ACCENT).pack(side="left", padx=4)
        StyledButton(tb, "↺  Refresh",     self.refresh, color=PANEL).pack(side="left", padx=4)

        cols = {
            "id": 40, "name": 210, "contact_email": 220,
            "phone": 140, "rating": 75, "address": 260, "created_at": 155,
        }
        self._table = StyledTable(self, cols)
        self._table.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        self.refresh()

    def refresh(self):
        ok, sups = api("get", "/suppliers")
        if not ok:
            messagebox.showerror("Error", sups); return
        self._table.load(sups, formatters={
            "rating": lambda v: f"{v} / 5.0  ★",
        })

    def _add(self):
        def on_done(data):
            self.refresh()
            self._toast.show(f"Supplier added:  {data['name']}")
        AddSupplierDialog(self, on_done)


# ══════════════════════════════════════════════════════════════════════════════
# Main application window
# ══════════════════════════════════════════════════════════════════════════════

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Supply Chain Scalability API  |  PID: PRJN26-040")
        self.geometry("1260x760")
        self.minsize(980, 620)
        self.configure(bg=BG)
        self._build()

    def _build(self):
        # ── Sidebar ───────────────────────────────────────────────────────
        sidebar = tk.Frame(self, bg=PANEL, width=205)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        logo = tk.Frame(sidebar, bg=PANEL, pady=28)
        logo.pack(fill="x")
        tk.Label(logo, text="SC API", font=("Segoe UI", 20, "bold"),
                 fg=ACCENT, bg=PANEL).pack()
        tk.Label(logo, text="PID: PRJN26-040", font=FONT_SMALL,
                 fg=TEXT_DIM, bg=PANEL).pack(pady=(4, 0))
        tk.Label(logo, text="Supply Chain Scalability",
                 font=("Segoe UI", 8), fg=BORDER, bg=PANEL).pack()

        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill="x", padx=16, pady=(8, 0))

        # ── Content + toast ───────────────────────────────────────────────
        right = tk.Frame(self, bg=BG)
        right.pack(side="right", fill="both", expand=True)

        self._content = tk.Frame(right, bg=BG)
        self._content.pack(fill="both", expand=True)

        # Shared toast bar at the very bottom
        self._toast = Toast(right)

        # ── Build tabs ────────────────────────────────────────────────────
        self._tabs     = {}
        self._nav_btns = {}

        nav = [
            ("Dashboard", "  Dashboard",  DashboardTab),
            ("Inventory",  "  Inventory",  InventoryTab),
            ("Orders",     "  Orders",     OrdersTab),
            ("Suppliers",  "  Suppliers",  SuppliersTab),
        ]
        for name, label, TabClass in nav:
            self._tabs[name] = TabClass(self._content, self._toast)
            btn = tk.Button(
                sidebar,
                text=label,
                font=FONT_BODY,
                fg=TEXT_DIM, bg=PANEL,
                activebackground=CARD, activeforeground=TEXT,
                relief="flat", anchor="w",
                padx=24, pady=11,
                cursor="hand2",
                command=lambda n=name: self._switch(n),
            )
            btn.pack(fill="x")
            self._nav_btns[name] = btn

        # server status at bottom of sidebar
        tk.Frame(sidebar, bg=BORDER, height=1).pack(
            side="bottom", fill="x", padx=16, pady=(0, 4))
        tk.Label(sidebar, text="● Flask  127.0.0.1:5000",
                 font=FONT_SMALL, fg=SUCCESS, bg=PANEL,
                 anchor="w", padx=14, pady=8).pack(side="bottom", fill="x")

        self._switch("Dashboard")

    def _switch(self, name):
        for tab in self._tabs.values():
            tab.place_forget()
        for n, btn in self._nav_btns.items():
            active = (n == name)
            btn.config(
                bg=CARD if active else PANEL,
                fg=ACCENT if active else TEXT_DIM,
                font=("Segoe UI", 11, "bold") if active else FONT_BODY,
            )
        self._tabs[name].place(relx=0, rely=0, relwidth=1, relheight=1)
        if hasattr(self._tabs[name], "refresh"):
            self._tabs[name].refresh()


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    App().mainloop()
