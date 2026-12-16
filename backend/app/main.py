from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config.settings import NYB_ALLOWED_ORIGINS
from app.routes.chat import limiter, router as chat_router
from app.routes.health import router as health_router
from app.routes.knowledge import router as knowledge_router
from app.config.settings import KNOWLEDGE_FILE
from app.services.crawler import crawl_company_knowledge


app = FastAPI(
    title="NYB Infotech Company Chatbot",
    version="1.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(
    CORSMiddleware,
    allow_origins=NYB_ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(health_router)
app.include_router(knowledge_router)
app.include_router(chat_router)


@app.on_event("startup")
async def startup_knowledge_refresh():
    if not KNOWLEDGE_FILE.exists():
        try:
            crawl_company_knowledge()
        except Exception:
            return


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
