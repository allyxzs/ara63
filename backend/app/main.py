"""ARA 63 API: transparent lead scoring and consent-aware outreach queue."""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, HttpUrl

DB_PATH = Path(__file__).resolve().parent.parent / "ara63.db"

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def score_lead(text: str, fit: int = 50, intent: int = 50, recency: int = 50):
    """Deterministic, inspectable baseline; replaceable by an opted-in model."""
    weights = {"fit": .40, "intent": .40, "recency": .20}
    score = round(fit * weights["fit"] + intent * weights["intent"] + recency * weights["recency"])
    rationale = []
    for label, value in [("aderência ao perfil", fit), ("intenção identificada", intent), ("recência", recency)]:
        rationale.append(f"{label}: {value}/100")
    if any(word in text.lower() for word in ["procurando", "indicação", "recomendam", "preciso de", "looking for", "recommend"]):
        rationale.append("texto contém sinal explícito de busca")
    return score, rationale

@asynccontextmanager
async def lifespan(app: FastAPI):
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS leads (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, channel TEXT NOT NULL, source_url TEXT,
          excerpt TEXT NOT NULL, score INTEGER NOT NULL, rationale TEXT NOT NULL,
          consent INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'review', created_at TEXT NOT NULL)""")
        count = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
        if count == 0:
            samples = [
              ("Marina Costa", "Reddit", "https://reddit.com/r/empreendedorismo", "Estou procurando uma ferramenta para organizar os contatos de vendas da minha pequena empresa.", 86, "aderência: 88; intenção: 90; recência: 75", 0, "review"),
              ("Lucas Almeida", "X", "https://x.com/", "Alguém recomenda uma plataforma simples para acompanhar oportunidades comerciais?", 78, "aderência: 72; intenção: 88; recência: 72", 0, "review"),
              ("Camila Rocha", "LinkedIn", "https://linkedin.com/", "Estamos avaliando soluções de prospecção com governança e opt-out.", 92, "aderência: 95; intenção: 90; recência: 85", 1, "approved"),
            ]
            for name, channel, url, excerpt, score, rationale, consent, status in samples:
                conn.execute("INSERT INTO leads VALUES(?,?,?,?,?,?,?,?,?,?,?)", (str(uuid4()), name, channel, url, excerpt, score, rationale, consent, status, datetime.now(timezone.utc).isoformat()))
    yield

app = FastAPI(title="ARA 63 API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])

class LeadIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    channel: Literal["X", "Reddit", "LinkedIn", "WhatsApp", "Outro"]
    source_url: HttpUrl | None = None
    excerpt: str = Field(min_length=5, max_length=2000)
    fit: int = Field(default=50, ge=0, le=100)
    intent: int = Field(default=50, ge=0, le=100)
    recency: int = Field(default=50, ge=0, le=100)
    consent: bool = False

class ConsentIn(BaseModel):
    consent: bool

@app.get("/api/health")
def health(): return {"status": "ok", "service": "ara63-api"}

@app.get("/api/leads")
def list_leads():
    with db() as conn:
        return [dict(r) | {"consent": bool(r["consent"])} for r in conn.execute("SELECT * FROM leads ORDER BY created_at DESC")]

@app.post("/api/leads", status_code=201)
def create_lead(data: LeadIn):
    score, rationale = score_lead(data.excerpt, data.fit, data.intent, data.recency)
    lead = (str(uuid4()), data.name, data.channel, str(data.source_url) if data.source_url else None, data.excerpt,
            score, "; ".join(rationale), int(data.consent), "review", datetime.now(timezone.utc).isoformat())
    with db() as conn: conn.execute("INSERT INTO leads VALUES(?,?,?,?,?,?,?,?,?,?,?)", lead)
    return dict(zip(["id","name","channel","source_url","excerpt","score","rationale","consent","status","created_at"], lead)) | {"consent": data.consent}

@app.patch("/api/leads/{lead_id}/consent")
def update_consent(lead_id: str, data: ConsentIn):
    with db() as conn:
        cur = conn.execute("UPDATE leads SET consent=? WHERE id=?", (int(data.consent), lead_id))
        if not cur.rowcount: raise HTTPException(404, "Lead não encontrado")
    return {"id": lead_id, "consent": data.consent}

@app.post("/api/leads/{lead_id}/approve")
def approve(lead_id: str):
    with db() as conn:
        row = conn.execute("SELECT consent FROM leads WHERE id=?", (lead_id,)).fetchone()
        if not row: raise HTTPException(404, "Lead não encontrado")
        if not row["consent"]: raise HTTPException(409, "Registre o consentimento verificável antes de aprovar qualquer contato.")
        conn.execute("UPDATE leads SET status='approved' WHERE id=?", (lead_id,))
    return {"id": lead_id, "status": "approved", "queued": False, "message": "Aprovado para revisão final. Conector de envio ainda não configurado."}
