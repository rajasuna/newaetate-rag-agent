import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from app.database import init_db, get_db_connection
from app.rag_engine import rag_index
from app.agent import fde_agent

# Initialize database on startup
init_db()

app = FastAPI(
    title="Enterprise AI Solutions & RAG Agent",
    description="Forward Deployed Engineering (FDE) agent coordinating RAG document search, SQL ERP queries, and automated action execution.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    customer_email: Optional[str] = None

@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "chunks_indexed": len(rag_index.chunks),
        "db_connected": True
    }

@app.post("/api/chat")
def chat_with_agent(req: ChatRequest):
    if not req.message or not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    result = fde_agent.run(req.message, req.customer_email)
    return result

@app.get("/api/orders")
def get_orders():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders ORDER BY order_date DESC")
    orders = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"orders": orders}

@app.get("/api/tickets")
def get_tickets():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM tickets ORDER BY created_at DESC")
    tickets = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"tickets": tickets}

@app.get("/api/knowledge-base")
def get_knowledge_base():
    return {
        "total_chunks": len(rag_index.chunks),
        "sources": list({c["source"] for c in rag_index.chunks}),
        "chunks": [
            {
                "id": c["id"],
                "source": c["source"],
                "title": c["title"],
                "content_preview": c["content"][:150] + "..."
            }
            for c in rag_index.chunks
        ]
    }

# Mount static frontend
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
