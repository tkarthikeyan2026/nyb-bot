import os
import logging

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer


MODEL_ID = os.getenv("MODEL_ID", "google/flan-t5-small")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL_ID)
model.eval()

app = FastAPI(title="NYB Infotech Grounded Model")
logger = logging.getLogger("nyb.hf-space")

SYSTEM_INSTRUCTION = """You are the AI assistant for NavayuvaBharat Infotech.
Answer only from the verified website context below. Be clear, professional and concise.
Never invent services, technologies, projects, contact details, prices, addresses or other facts.
If the context does not contain the answer, respond exactly:
'I could not find sufficient information about this topic on the official NYB Infotech website.'
For unrelated questions, say that you answer questions about NYB Infotech.
Include no source URLs unless they appear in the context."""


class ContextItem(BaseModel):
    text: str
    title: str
    url: str


class GenerateRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    context: list[ContextItem] = Field(min_length=1, max_length=5)
    history: list[dict] = Field(default_factory=list, max_length=12)
    system_instructions: str | None = Field(default=None, max_length=2000)


@app.get("/health")
async def health():
    return {"status": "ok", "model": MODEL_ID}


@app.post("/generate")
async def generate(payload: GenerateRequest, authorization: str | None = Header(default=None)):
    logger.info(
        "Generation request received",
        extra={"context_count": len(payload.context), "question_length": len(payload.question)},
    )
    expected_token = os.getenv("HF_SPACE_TOKEN")
    if expected_token:
        if authorization != f"Bearer {expected_token}":
            raise HTTPException(status_code=401, detail="Unauthorized")

    context_text = "\n\n".join(
        f"Source: {item.title} ({item.url})\n{item.text}"
        for item in payload.context
    )
    history_text = "\n".join(
        f"{message.get('role', 'user')}: {message.get('content', '')}"
        for message in payload.history[-6:]
    )
    system_instructions = payload.system_instructions or SYSTEM_INSTRUCTION
    prompt = f"""{system_instructions}

Conversation:
{history_text or 'No previous messages.'}

Verified website context:
{context_text}

Question: {payload.question}
Answer:"""

    try:
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
        outputs = model.generate(
            **inputs,
            max_new_tokens=220,
            do_sample=False,
            num_beams=3,
        )
        answer = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
    except Exception as exc:
        logger.exception("Model generation failed")
        raise HTTPException(status_code=502, detail="Model generation failed") from exc
    if not answer:
        logger.error("Model returned an empty response")
        raise HTTPException(status_code=502, detail="Model returned no answer")
    logger.info("Model response generated", extra={"answer_length": len(answer)})
    return {"answer": answer}
