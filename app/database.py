import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "enterprise_data.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create Orders table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        order_id TEXT PRIMARY KEY,
        customer_name TEXT NOT NULL,
        customer_email TEXT NOT NULL,
        customer_phone TEXT NOT NULL,
        sku TEXT NOT NULL,
        product_name TEXT NOT NULL,
        order_date TEXT NOT NULL,
        delivery_date TEXT,
        status TEXT NOT NULL,
        tracking_carrier TEXT,
        tracking_awb TEXT,
        amount_inr REAL NOT NULL,
        delivery_city TEXT NOT NULL
    )
    """)

    # Create Support Tickets table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tickets (
        ticket_id TEXT PRIMARY KEY,
        customer_email TEXT NOT NULL,
        order_id TEXT,
        issue_type TEXT NOT NULL,
        priority TEXT NOT NULL,
        summary TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'OPEN',
        created_at TEXT NOT NULL
    )
    """)

    # Check if orders table is empty; if so, seed sample orders
    cursor.execute("SELECT COUNT(*) FROM orders")
    if cursor.fetchone()[0] == 0:
        seed_orders = [
            (
                "ORD-98214",
                "Arjun Mehta",
                "arjun.mehta@example.com",
                "+91-9876543210",
                "SKU-TECH-001",
                "PulseEdge Pro Noise-Cancelling Headphones",
                "2026-11-20",
                "2026-11-23",
                "DELIVERED",
                "BlueDart",
                "BD78492019IN",
                8999.00,
                "Bangalore"
            ),
            (
                "ORD-98215",
                "Priya Sharma",
                "priya.s@example.com",
                "+91-9812345678",
                "SKU-TECH-002",
                "LuminaBook Air Ultra 14\" Laptop",
                "2026-11-24",
                None,
                "OUT_FOR_DELIVERY",
                "Delhivery",
                "DL99210245IN",
                64999.00,
                "Hyderabad"
            ),
            (
                "ORD-98216",
                "Rohan Verma",
                "rohan.v@example.com",
                "+91-9723456789",
                "SKU-TECH-003",
                "AeroFit Track Pro Smartwatch",
                "2026-11-10",
                "2026-11-13",
                "DELIVERED",
                "Shadowfax",
                "SF44109281IN",
                3499.00,
                "Mumbai"
            ),
            (
                "ORD-98217",
                "Sneha Nair",
                "sneha.nair@example.com",
                "+91-9988776655",
                "SKU-HOME-101",
                "HydroPure Smart Water Ionizer & Purifier",
                "2026-11-25",
                None,
                "PROCESSING",
                "DTDC",
                "DT88129034IN",
                21500.00,
                "Bangalore"
            )
        ]

        cursor.executemany("""
        INSERT INTO orders (
            order_id, customer_name, customer_email, customer_phone,
            sku, product_name, order_date, delivery_date,
            status, tracking_carrier, tracking_awb, amount_inr, delivery_city
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_orders)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully at:", DB_PATH)
