import uuid
from datetime import datetime, date
from typing import Dict, Any, Optional
from app.database import get_db_connection
from app.rag_engine import rag_index

def search_knowledge_base(query: str, top_k: int = 3) -> Dict[str, Any]:
    """
    Search enterprise SOPs, warranty guidelines, return policies, and shipping rules.
    """
    chunks = rag_index.retrieve(query, top_k=top_k)
    return {
        "tool": "search_knowledge_base",
        "query": query,
        "results_count": len(chunks),
        "documents": chunks
    }

def lookup_order(order_id: str) -> Dict[str, Any]:
    """
    Query the ERP/Database for customer order information, tracking, status, and SKU details.
    """
    clean_id = order_id.strip().upper()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE order_id = ?", (clean_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return {
            "tool": "lookup_order",
            "order_id": clean_id,
            "found": False,
            "message": f"Order {clean_id} not found in the enterprise database."
        }

    return {
        "tool": "lookup_order",
        "order_id": row["order_id"],
        "found": True,
        "data": {
            "order_id": row["order_id"],
            "customer_name": row["customer_name"],
            "customer_email": row["customer_email"],
            "customer_phone": row["customer_phone"],
            "sku": row["sku"],
            "product_name": row["product_name"],
            "order_date": row["order_date"],
            "delivery_date": row["delivery_date"],
            "status": row["status"],
            "tracking_carrier": row["tracking_carrier"],
            "tracking_awb": row["tracking_awb"],
            "amount_inr": row["amount_inr"],
            "delivery_city": row["delivery_city"]
        }
    }

def check_return_eligibility(order_id: str) -> Dict[str, Any]:
    """
    Evaluates return policy against actual delivery date and SKU rules in the database.
    """
    order_info = lookup_order(order_id)
    if not order_info.get("found"):
        return {"tool": "check_return_eligibility", "eligible": False, "reason": "Order not found"}

    data = order_info["data"]
    status = data["status"]
    delivery_date_str = data["delivery_date"]

    if status != "DELIVERED" or not delivery_date_str:
        return {
            "tool": "check_return_eligibility",
            "eligible": False,
            "reason": f"Order has not been marked DELIVERED yet (Current status: {status})."
        }

    delivery_date = datetime.strptime(delivery_date_str, "%Y-%m-%d").date()
    today = date(2026, 11, 26)  # Reference date
    days_since_delivery = (today - delivery_date).days

    # Policy: High value computing (laptops) is 7 days, electronics is 15 days
    is_high_value = "Laptop" in data["product_name"] or "LuminaBook" in data["product_name"]
    return_window = 7 if is_high_value else 15

    is_eligible = days_since_delivery <= return_window
    return {
        "tool": "check_return_eligibility",
        "order_id": data["order_id"],
        "product_name": data["product_name"],
        "delivery_date": delivery_date_str,
        "days_elapsed": days_since_delivery,
        "return_window_days": return_window,
        "eligible": is_eligible,
        "reason": f"Delivered {days_since_delivery} days ago. Return window is {return_window} days."
                  if is_eligible else f"Return window expired ({days_since_delivery} days elapsed, maximum allowed: {return_window} days)."
    }

def create_support_ticket(
    customer_email: str,
    issue_type: str,
    priority: str,
    summary: str,
    order_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Creates an escalated support ticket in the enterprise database.
    """
    ticket_id = f"TKT-{uuid.uuid4().hex[:6].upper()}"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO tickets (ticket_id, customer_email, order_id, issue_type, priority, summary, status, created_at)
    VALUES (?, ?, ?, ?, ?, ?, 'OPEN', ?)
    """, (ticket_id, customer_email, order_id, issue_type, priority.upper(), summary, now_str))
    conn.commit()
    conn.close()

    return {
        "tool": "create_support_ticket",
        "ticket_id": ticket_id,
        "status": "OPEN",
        "priority": priority.upper(),
        "customer_email": customer_email,
        "order_id": order_id,
        "created_at": now_str,
        "message": f"Support ticket {ticket_id} created successfully."
    }

def list_recent_tickets(customer_email: str) -> Dict[str, Any]:
    """
    Retrieves past support tickets filed by customer email.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tickets WHERE customer_email = ? ORDER BY created_at DESC LIMIT 5", (customer_email,))
    rows = cursor.fetchall()
    conn.close()

    tickets = [dict(r) for r in rows]
    return {
        "tool": "list_recent_tickets",
        "customer_email": customer_email,
        "tickets": tickets
    }
