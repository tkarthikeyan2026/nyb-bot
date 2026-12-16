from fastapi import APIRouter

from app.rag.retriever import TfIdfRetriever
from app.config.settings import KNOWLEDGE_FILE


router = APIRouter()
retriever = TfIdfRetriever(KNOWLEDGE_FILE)


@router.get("/api/health")
async def health():
    return {"status": "ok", "service": "NYB Infotech chatbot"}


@router.get("/api/knowledge/status")
async def knowledge_status():
    retriever.reload()
    return retriever.status()
