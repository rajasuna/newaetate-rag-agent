import os
import re
import json
from typing import Dict, Any, List
from app.tools import (
    search_knowledge_base,
    lookup_order,
    check_return_eligibility,
    create_support_ticket,
    list_recent_tickets
)

class EnterpriseFDEAgent:
    """
    Forward Deployed AI Solutions Agent.
    Coordinates RAG document search, SQL ERP data lookups, and support actions.
    Emits step-by-step reasoning traces for transparency.
    """
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")

    def run(self, user_message: str, customer_email: str = None) -> Dict[str, Any]:
        traces: List[Dict[str, Any]] = []
        user_message_clean = user_message.strip()

        # Step 1: Entity & Intent Recognition
        order_matches = re.findall(r'\bORD-\d{5}\b', user_message_clean, re.IGNORECASE)
        email_matches = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', user_message_clean)
        if email_matches and not customer_email:
            customer_email = email_matches[0]

        is_return_inquiry = any(k in user_message_clean.lower() for k in ['return', 'refund', 'send back', 'replace'])
        is_warranty_inquiry = any(k in user_message_clean.lower() for k in ['warranty', 'guarantee', 'repair', 'broken', 'defect'])
        is_shipping_inquiry = any(k in user_message_clean.lower() for k in ['track', 'where is', 'delivery', 'shipped', 'courier', 'status'])
        is_ticket_request = any(k in user_message_clean.lower() for k in ['create ticket', 'file complaint', 'escalate', 'raise ticket', 'issue'])

        context_data = {}
        tool_results = []

        # Step 2: Tool Execution - Order Lookup
        if order_matches:
            order_id = order_matches[0].upper()
            traces.append({
                "phase": "Action Execution",
                "tool": "lookup_order",
                "input": {"order_id": order_id},
                "status": "executing"
            })
            order_info = lookup_order(order_id)
            tool_results.append(order_info)
            context_data["order_info"] = order_info

            if order_info.get("found"):
                traces[-1]["status"] = "success"
                traces[-1]["output"] = {
                    "product": order_info["data"]["product_name"],
                    "status": order_info["data"]["status"],
                    "delivered": order_info["data"]["delivery_date"]
                }
            else:
                traces[-1]["status"] = "not_found"
                traces[-1]["output"] = order_info["message"]

        # Step 3: Tool Execution - Return Eligibility
        if order_matches and is_return_inquiry:
            order_id = order_matches[0].upper()
            traces.append({
                "phase": "Action Execution",
                "tool": "check_return_eligibility",
                "input": {"order_id": order_id},
                "status": "executing"
            })
            eligibility = check_return_eligibility(order_id)
            tool_results.append(eligibility)
            context_data["eligibility"] = eligibility
            traces[-1]["status"] = "success"
            traces[-1]["output"] = eligibility

        # Step 4: Tool Execution - RAG Knowledge Base Retrieval
        search_terms = user_message_clean
        if order_matches and context_data.get("order_info", {}).get("found"):
            prod = context_data["order_info"]["data"]["product_name"]
            search_terms = f"{user_message_clean} {prod}"

        traces.append({
            "phase": "RAG Document Retrieval",
            "tool": "search_knowledge_base",
            "input": {"query": search_terms, "top_k": 2},
            "status": "executing"
        })
        rag_results = search_knowledge_base(search_terms, top_k=2)
        tool_results.append(rag_results)
        context_data["rag_docs"] = rag_results.get("documents", [])

        traces[-1]["status"] = "success"
        traces[-1]["output"] = {
            "retrieved_count": len(context_data["rag_docs"]),
            "sources": [d["id"] for d in context_data["rag_docs"]]
        }

        # Step 5: Tool Execution - Ticket Creation if requested or high priority issue
        if is_ticket_request or "escalate" in user_message_clean.lower():
            target_email = customer_email or "client.support@enterprise.com"
            traces.append({
                "phase": "Action Execution",
                "tool": "create_support_ticket",
                "input": {"customer_email": target_email, "issue_type": "ESCALATION", "priority": "HIGH"},
                "status": "executing"
            })
            ticket = create_support_ticket(
                customer_email=target_email,
                issue_type="ESCALATION",
                priority="HIGH",
                summary=user_message_clean,
                order_id=order_matches[0].upper() if order_matches else None
            )
            tool_results.append(ticket)
            context_data["ticket"] = ticket
            traces[-1]["status"] = "success"
            traces[-1]["output"] = {"ticket_id": ticket["ticket_id"], "priority": ticket["priority"]}

        # Step 6: Synthesis & Response Generation
        final_response = self._synthesize_response(user_message_clean, context_data)

        return {
            "user_query": user_message_clean,
            "response": final_response,
            "traces": traces,
            "citations": [
                {
                    "source": doc["source"],
                    "title": doc["title"],
                    "relevance": doc["relevance_score"],
                    "snippet": doc["content"][:200] + "..."
                }
                for doc in context_data.get("rag_docs", [])
            ]
        }

    def _synthesize_response(self, query: str, context: Dict[str, Any]) -> str:
        """Constructs a professional, grounded enterprise response."""
        parts = []
        order_info = context.get("order_info")
        eligibility = context.get("eligibility")
        rag_docs = context.get("rag_docs", [])
        ticket = context.get("ticket")

        if order_info:
            if order_info.get("found"):
                d = order_info["data"]
                parts.append(f"### Order Details for `{d['order_id']}`")
                parts.append(f"- **Product:** {d['product_name']} (`{d['sku']}`)")
                parts.append(f"- **Status:** `{d['status']}`")
                if d["status"] == "DELIVERED":
                    parts.append(f"- **Delivered On:** {d['delivery_date']} to {d['delivery_city']}")
                elif d["status"] == "OUT_FOR_DELIVERY":
                    parts.append(f"- **Carrier:** {d['tracking_carrier']} (AWB: `{d['tracking_awb']}`)")
                    parts.append(f"- **Note:** Courier is out for delivery today.")
                elif d["status"] == "PROCESSING":
                    parts.append(f"- **Status Note:** Currently being picked & packed at the regional warehouse.")
            else:
                parts.append(f"⚠️ **Order Lookup Notice:** {order_info.get('message')}")

        if eligibility:
            parts.append("\n### Return & Refund Eligibility")
            if eligibility["eligible"]:
                parts.append(f"✅ **Eligible for Return:** {eligibility['reason']}")
                parts.append("- Refunds for UPI/Net Banking take 2-4 business days; Cards take 5-7 business days post-verification.")
            else:
                parts.append(f"❌ **Ineligible for Standard Return:** {eligibility['reason']}")

        if rag_docs and not eligibility:
            parts.append("\n### Policy & Guidelines (Knowledge Base)")
            for doc in rag_docs:
                parts.append(f"**From `{doc['source']}` ({doc['title']}):**")
                # Extract bullet points
                lines = [l for l in doc["content"].split("\n") if l.startswith("-") or l.startswith("##")]
                if lines:
                    parts.append("\n".join(lines[:4]))
                else:
                    parts.append(doc["content"][:300] + "...")

        if ticket:
            parts.append("\n### Support Ticket Generated")
            parts.append(f"🎫 **Ticket ID:** `{ticket['ticket_id']}` | **Priority:** `{ticket['priority']}`")
            parts.append(f"- Notification sent to `{ticket['customer_email']}`. An agent will follow up within 2 hours.")

        if not parts:
            parts.append("I have searched our operational SOPs and databases. How else may I assist with your orders, returns, warranty claims, or logistics tracking?")

        return "\n\n".join(parts)

# Singleton agent instance
fde_agent = EnterpriseFDEAgent()

if __name__ == "__main__":
    test_run = fde_agent.run("Can I return my order ORD-98214? Also how long do refunds take?")
    print("Agent Response:\n", test_run["response"])
    print("\nTraces:")
    for t in test_run["traces"]:
        print(t)
