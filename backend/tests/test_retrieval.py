import json
from pathlib import Path

from app.rag.retriever import TfIdfRetriever


def test_retriever_returns_grounded_source(tmp_path: Path):
    knowledge = tmp_path / "knowledge.json"
    knowledge.write_text(
        json.dumps(
            {
                "pages": [
                    {
                        "url": "https://nybinfotech.com/contact",
                        "title": "Contact NYB Infotech",
                        "text": "Contact NYB Infotech by email at info@nybinfotech.com",
                    }
                ],
                "chunks": [
                    {
                        "page_url": "https://nybinfotech.com/contact",
                        "page_title": "Contact NYB Infotech",
                        "text": "Contact NYB Infotech by email at info@nybinfotech.com",
                        "index": 0,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    retriever = TfIdfRetriever(knowledge)
    matches = retriever.retrieve("How can I contact NYB Infotech?")

    assert matches
    assert matches[0]["chunk"]["page_url"] == "https://nybinfotech.com/contact"
