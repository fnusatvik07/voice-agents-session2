"""Create and fill Acme Electronics' database (store/acme.db).

Where it sits in the system:
    this file (run once) -> store/acme.db <- store/db.py <- the agent's tools (bots/acme_flow.py)
                                          <- dashboard/server.py (orders, returns, past calls)

    uv run python store/seed.py

Run it again any time to reset the data (this deletes the old file, including past calls).
Dates are relative to today, so order 1042 always "arrives Friday" and returns are in the 30-day window.
"""

# ---------------------------------------------------------------- 1. imports and the file location
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB = Path(__file__).parent / "acme.db"


# ---------------------------------------------------------------- 2. the tables
SCHEMA = """
CREATE TABLE products  (id INTEGER PRIMARY KEY, name TEXT, colour TEXT, price REAL, stock INTEGER);
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, phone TEXT, email TEXT);
CREATE TABLE orders    (number TEXT PRIMARY KEY, customer_id INTEGER, items TEXT, status TEXT,
                        ship_date TEXT, arrival_date TEXT);
CREATE TABLE returns   (id INTEGER PRIMARY KEY AUTOINCREMENT, order_number TEXT, item TEXT, reason TEXT,
                        status TEXT, created TEXT);
CREATE TABLE store_info(topic TEXT PRIMARY KEY, value TEXT);
CREATE TABLE calls     (call_id TEXT PRIMARY KEY, started TEXT, ended TEXT, transcript TEXT,
                        summary TEXT, outcome TEXT);
"""


# ---------------------------------------------------------------- 3. the fixed data
PRODUCTS = [  # name, colour, price, stock
    ("X200 headphones", "black", 129.00, 14), ("X200 headphones", "white", 129.00, 0),
    ("X100 earbuds", "black", 79.00, 25), ("X100 earbuds", "white", 79.00, 9),
    ("Mini speaker", "black", 49.00, 31), ("Mini speaker", "red", 49.00, 6),
    ("Boom speaker", "black", 119.00, 4), ("Pulse smartwatch", "silver", 199.00, 11),
    ("Pulse smartwatch", "black", 199.00, 0), ("Charge 65W charger", "white", 39.00, 52),
    ("Charge 20W charger", "white", 19.00, 80), ("USB-C cable 2m", "black", 12.00, 140),
    ("Webcam HD", "black", 69.00, 17), ("Keyboard K3", "grey", 89.00, 12),
    ("Wireless mouse", "grey", 29.00, 40),
]
CUSTOMERS = [  # name, phone, email
    ("Maya Patel", "+15550100001", "maya@example.com"), ("Liam Chen", "+15550100002", "liam@example.com"),
    ("Sofia Rossi", "+15550100003", "sofia@example.com"), ("Noah Williams", "+15550100004", "noah@example.com"),
    ("Aisha Khan", "+15550100005", "aisha@example.com"), ("Diego Garcia", "+15550100006", "diego@example.com"),
    ("Emma Johansson", "+15550100007", "emma@example.com"), ("Omar Haddad", "+15550100008", "omar@example.com"),
]
STORE_INFO = {
    "hours": "We are open 9 am to 8 pm, Monday to Saturday, and 10 am to 6 pm on Sunday.",
    "address": "Acme Electronics, 42 Market Street, Springfield.",
    "return_policy": "You can return an item within 30 days of delivery. We need the receipt or the order number. "
                     "The item must be undamaged. Refunds go back to the original payment method in 5 to 7 days.",
    "shipping": "Standard shipping takes 3 to 5 business days and is free over 50 dollars.",
}


# ---------------------------------------------------------------- 4. the data that depends on today's date
FRIDAY = 4  # date.weekday(): Monday is 0


def next_friday(today: date) -> date:
    """The coming Friday (a week from now if today is Friday)."""
    days_ahead = (FRIDAY - today.weekday()) % 7
    return today + timedelta(days=days_ahead or 7)


def make_orders(today: date) -> list[tuple]:
    def d(n: int) -> str:
        """The date n days from today, as text. d(-1) is yesterday."""
        return (today + timedelta(days=n)).isoformat()

    return [  # number, customer_id (1-based), items, status, ship_date, arrival_date
        ("1042", 1, "X200 headphones (black)", "shipped", d(-1), next_friday(today).isoformat()),
        ("1043", 2, "Mini speaker (black)", "being packed", None, d(6)),
        ("1044", 3, "Pulse smartwatch (silver)", "delivered", d(-12), d(-9)),
        ("1045", 4, "X100 earbuds (white), USB-C cable 2m (black)", "delivered", d(-6), d(-3)),
        ("1046", 5, "Keyboard K3 (grey)", "shipped", d(-2), d(2)),
        ("1047", 6, "Webcam HD (black)", "delivered", d(-45), d(-41)),
        ("1048", 7, "Charge 65W charger (white)", "being packed", None, d(5)),
        ("1049", 8, "Boom speaker (black)", "delivered", d(-20), d(-17)),
        ("1050", 1, "Mini speaker (red)", "delivered", d(-10), d(-7)),
        ("1051", 2, "Wireless mouse (grey)", "shipped", d(-1), d(3)),
        ("1052", 3, "X200 headphones (white)", "backordered", None, d(14)),
        ("1053", 4, "Charge 20W charger (white)", "delivered", d(-30), d(-27)),
        ("1054", 5, "X100 earbuds (black)", "being packed", None, d(4)),
        ("1055", 6, "Mini speaker (black), Charge 20W charger (white)", "delivered", d(-8), d(-5)),
        ("1056", 7, "Pulse smartwatch (black)", "backordered", None, d(21)),
    ]


# ---------------------------------------------------------------- 5. build the database
def main() -> None:
    today = date.today()
    orders = make_orders(today)
    DB.unlink(missing_ok=True)
    with sqlite3.connect(DB) as conn:
        conn.executescript(SCHEMA)
        conn.executemany("INSERT INTO products (name, colour, price, stock) VALUES (?,?,?,?)", PRODUCTS)
        conn.executemany("INSERT INTO customers (name, phone, email) VALUES (?,?,?)", CUSTOMERS)
        conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?)", orders)
        conn.executemany("INSERT INTO store_info VALUES (?,?)", STORE_INFO.items())
        conn.execute("INSERT INTO returns (order_number, item, reason, status, created) VALUES "
                     "('1049', 'Boom speaker', 'too big for my desk', 'refunded', ?)",
                     ((today - timedelta(days=3)).isoformat(),))
    print(f"created {DB}: {len(PRODUCTS)} products, {len(CUSTOMERS)} customers, {len(orders)} orders")


if __name__ == "__main__":
    main()
