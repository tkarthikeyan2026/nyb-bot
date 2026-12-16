import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Iterable


TOKEN_PATTERN = re.compile(r"[A-Za-z0-9]+")


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_PATTERN.findall(text)]


class TfIdfRetriever:
    def __init__(self, knowledge_file: Path):
        self.knowledge_file = knowledge_file
        self.pages: list[dict] = []
        self.chunks: list[dict] = []
        self.document_frequency: Counter[str] = Counter()
        self.reload()

    def reload(self) -> bool:
        if not self.knowledge_file.exists():
            self.pages = []
            self.chunks = []
            self.document_frequency = Counter()
            return False

        with self.knowledge_file.open("r", encoding="utf-8") as handle:
            data = json.load(handle)

        self.pages = data.get("pages", [])
        self.chunks = data.get("chunks", [])
        self.document_frequency = Counter()
        for chunk in self.chunks:
            for token in set(tokenize(chunk["text"])):
                self.document_frequency[token] += 1
        return bool(self.chunks)

    def _vector(self, text: str) -> dict[str, float]:
        frequencies = Counter(tokenize(text))
        document_count = max(len(self.chunks), 1)
        vector = {}
        for token, frequency in frequencies.items():
            idf = math.log((document_count + 1) / (self.document_frequency[token] + 1)) + 1
            vector[token] = frequency * idf
        return vector

    def _cosine(self, left: dict[str, float], right: dict[str, float]) -> float:
        shared = left.keys() & right.keys()
        numerator = sum(left[token] * right[token] for token in shared)
        left_norm = math.sqrt(sum(value * value for value in left.values()))
        right_norm = math.sqrt(sum(value * value for value in right.values()))
        if not left_norm or not right_norm:
            return 0.0
        return numerator / (left_norm * right_norm)

    def retrieve(self, question: str, history: Iterable[str] = (), limit: int = 5) -> list[dict]:
        if not self.chunks:
            return []

        combined = " ".join([*history, question]).strip()
        query_vector = self._vector(combined)
        ranked = []
        for chunk in self.chunks:
            score = self._cosine(query_vector, self._vector(chunk["text"]))
            if score > 0:
                ranked.append({"chunk": chunk, "score": score})

        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked[:limit]

    def status(self) -> dict:
        data = {}
        if self.knowledge_file.exists():
            with self.knowledge_file.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        return {
            "processed": bool(self.chunks),
            "indexed_pages": len(self.pages),
            "knowledge_chunks": len(self.chunks),
            "last_processed_at": data.get("processed_at"),
            "last_status": data.get("status", "not_processed"),
        }

