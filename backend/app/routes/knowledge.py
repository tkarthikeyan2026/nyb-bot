from fastapi import APIRouter, HTTPException

from app.rag.retriever import TfIdfRetriever
from app.config.settings import KNOWLEDGE_FILE
from app.services.crawler import crawl_company_knowledge


router = APIRouter()
retriever = TfIdfRetriever(KNOWLEDGE_FILE)


@router.post("/api/knowledge/refresh")
async def refresh_knowledge():
    try:
        data = crawl_company_knowledge()
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Knowledge refresh failed") from exc

    retriever.reload()
    if not data["pages"]:
        raise HTTPException(status_code=502, detail="No accessible company pages were indexed")
    return {
        "status": "complete",
        "indexed_pages": len(data["pages"]),
        "knowledge_chunks": len(data["chunks"]),
        "processed_at": data["processed_at"],
    }
