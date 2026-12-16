from fastapi.testclient import TestClient

import app.routes.chat as chat_route
from app.main import app


client = TestClient(app)


def test_unrelated_question_is_rejected(monkeypatch):
    response = client.post(
        "/api/chat",
        json={"question": "What is the capital of France?", "history": []},
    )
    assert response.status_code == 200
    assert "NYB Infotech" in response.json()["answer"]
    assert response.json()["sources"] == []


def test_relevant_question_returns_sources_and_model_answer(monkeypatch):
    async def fake_generate(question, context, history):
        assert "contact" in question.lower()
        assert context
        return "You can contact NYB Infotech at info@nybinfotech.com."

    monkeypatch.setattr(chat_route, "generate_grounded_answer", fake_generate)
    response = client.post(
        "/api/chat",
        json={"question": "How can I contact NYB Infotech?", "history": []},
    )

    assert response.status_code == 200
    data = response.json()
    assert "info@nybinfotech.com" in data["answer"]
    assert data["sources"]
