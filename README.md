# NYB Infotech Company Chatbot

A responsive, single-page company assistant grounded in public content from
[nybinfotech.com](https://nybinfotech.com).

## Technology

- React 19 and Vite 6
- FastAPI and Pydantic
- TF-IDF retrieval implemented without local model weights
- Hugging Face Gradio Space (`karthikeyan270/nybbbot`, `Qwen/Qwen2.5-0.5B-Instruct`)
- No Ollama, local model installation, OpenAI, Gemini, Groq, or paid inference APIs

## Repository layout

```text
frontend/                 React single-page application
backend/app/              FastAPI application
backend/app/routes/       Health, chat, and knowledge endpoints
backend/app/rag/          TF-IDF index and retrieval
backend/app/services/     Crawler and Hugging Face client
backend/app/knowledge/    Generated local knowledge store
hf-space/                 Optional remote Hugging Face model server
```

## Local setup

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend starts with no knowledge file and can crawl the official website on startup.
You can also refresh it manually:

```bash
curl -X POST http://127.0.0.1:8000/api/knowledge/refresh
curl http://127.0.0.1:8000/api/knowledge/status
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Copy `.env.example` to `.env` when configuration is needed. Never commit `.env`.

## Hugging Face Gradio Space

The backend calls the public Gradio API at `karthikeyan270/nybbbot` using the
`/generate_answer` endpoint. The Space ID can be overridden with `HF_SPACE_ID`.
No token is needed just to access the public Space. However, anonymous ZeroGPU runs
can hit a usage limit. If the Space reports that limit, set a Hugging Face User
Access Token in the backend environment to use the account's available quota, or
wait for the quota to reset. Never put the token in frontend code or share it in chat:

```env
HF_SPACE_ID=karthikeyan270/nybbbot
HF_SPACE_TOKEN=
HF_REQUEST_TIMEOUT_SECONDS=60
```

The backend uses `gradio_client` and performs its synchronous API call in a worker
thread so it does not block FastAPI's event loop. It returns a safe 503 error if the
Space is missing or unavailable.

## API

- `GET /api/health`
- `GET /api/knowledge/status`
- `POST /api/knowledge/refresh`
- `POST /api/chat`

Chat request:

```json
{
  "question": "What services does NYB Infotech provide?",
  "history": []
}
```

## Knowledge restrictions

The crawler:

- Crawls only `nybinfotech.com` and `www.nybinfotech.com`
- Honors `robots.txt`
- Rejects private, loopback, link-local, reserved, and multicast addresses
- Reads the official sitemap first
- Caps crawling at 30 pages
- Removes navigation, headers, footers, scripts, styles, and duplicate pages
- Stores cleaned chunks and original URLs locally

## Testing

```bash
cd backend
pytest -q
```

Frontend build:

```bash
cd frontend
npm run build
```