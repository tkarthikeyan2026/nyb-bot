import re
import logging
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config.settings import KNOWLEDGE_FILE, RATE_LIMIT_PER_MINUTE
from app.rag.retriever import TfIdfRetriever
from app.services.model_client import ModelUnavailableError, generate_grounded_answer


router = APIRouter()
retriever = TfIdfRetriever(KNOWLEDGE_FILE)
limiter = Limiter(key_func=get_remote_address)
logger = logging.getLogger("nyb.chat.api")

INSUFFICIENT_ANSWER = "I could not find sufficient information about this topic on the official NYB Infotech website."


class ChatMessage(BaseModel):
    role: str = Field(pattern=r"^(user|assistant)$")
    content: str = Field(min_length=1, max_length=2000)


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=12)


@router.post("/api/chat")
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def chat(request: Request, payload: ChatRequest):
    logger.info("Chat request received", extra={"question_length": len(payload.question.strip())})
    retriever.reload()
    question = payload.question.strip()
    history_text = [
        message.content.strip()
        for message in payload.history
        if message.role == "user"
    ][-6:]

    if re.search(r"\b(capital|president|prime minister|weather|football|recipe)\b", question, re.I):
        if not re.search(r"\b(nyb|infotech|company|company's|website|services|technologies|mission|contact|product)\b", question, re.I):
            return {
                "answer": "I am designed to answer questions about NYB Infotech and the information published on its official website.",
                "sources": [],
            }

    matches = retriever.retrieve(question, history_text, limit=5)
    relevant = [match for match in matches if match["score"] >= 0.035]
    logger.info("Relevant context retrieved", extra={"context_count": len(relevant)})

    if not relevant:
        return {"answer": INSUFFICIENT_ANSWER, "sources": []}

    try:
        answer = await generate_grounded_answer(
            question,
            relevant,
            [message.model_dump() for message in payload.history],
        )
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    sources = []
    seen = set()
    for match in relevant:
        chunk = match["chunk"]
        url = chunk["page_url"]
        if url not in seen:
            seen.add(url)
            sources.append({"title": chunk["page_title"], "url": url})

    return {"answer": answer, "sources": sources}
