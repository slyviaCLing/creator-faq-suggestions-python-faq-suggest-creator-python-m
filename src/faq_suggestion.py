"""FAQ suggestions for creator-commerce support surfaces."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class FaqRequest:
    query: str
    asset_kind: str
    subscriber_status: str
    content_state: str


@dataclass(frozen=True)
class FaqEntry:
    question: str
    answer: str
    asset_kind: str
    subscriber_status: str
    content_state: str


class EmbeddingPort(Protocol):
    def embed(self, text: str) -> list[float]:
        raise NotImplementedError


class InfraiClient:
    """Small boundary for embeddings, vector retrieval, and reranking."""

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]

    def embed(self, text: str) -> list[float]:
        from openai import OpenAI

        client = OpenAI(api_key=self.api_key, base_url="https://api.infrai.cc/v1")
        result = client.embeddings.create(model="text-embedding-3-small", input=text)
        return list(result.data[0].embedding)

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        import json
        from urllib.error import HTTPError, URLError
        from urllib.request import Request, urlopen

        body = json.dumps(payload).encode("utf-8")
        for attempt in range(4):
            request = Request(
                f"https://api.infrai.cc{path}",
                data=body,
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urlopen(request, timeout=20) as response:
                    envelope = json.loads(response.read().decode("utf-8"))
                    if not envelope.get("ok"):
                        raise RuntimeError(str(envelope.get("error", "request rejected")))
                    return envelope["data"]
            except HTTPError as exc:
                envelope = json.loads(exc.read().decode("utf-8"))
                if not envelope.get("ok"):
                    if exc.code == 429 and attempt < 3:
                        retry_after = exc.headers.get("Retry-After")
                        time.sleep(float(retry_after) if retry_after else 2**attempt)
                        continue
                    raise RuntimeError(str(envelope.get("error", "request rejected"))) from exc
                raise RuntimeError("transport response was not successful") from exc
            except URLError as exc:
                raise RuntimeError("request could not reach the service") from exc
        raise RuntimeError("request retry budget exhausted")

    def related(self, query: str, embedding: list[float], top_k: int = 8) -> list[dict[str, Any]]:
        result = self._post("/v1/vector/query", {
            "collection": "creator_faq",
            "embedding": embedding,
            "top_k": top_k,
            "filter": {},
            "include_metadata": True,
        })
        return list(result.get("matches", result.get("items", [])))

    def rerank(self, query: str, candidates: list[str], top_k: int = 3) -> list[dict[str, Any]]:
        return list(self._post("/v1/ai/rerank", {
            "query": query,
            "candidates": candidates,
            "top_k": top_k,
            "model": "auto",
            "vendor": "cohere",
        }).get("results", []))


def choose_faqs(request: FaqRequest, entries: list[FaqEntry], limit: int = 3) -> list[FaqEntry]:
    """Keep answers aligned with the user's asset, subscription, and processing state."""
    query = request.query.casefold()
    scored: list[tuple[int, FaqEntry]] = []
    for entry in entries:
        score = sum(word in entry.question.casefold() for word in query.split())
        score += 2 * (entry.asset_kind == request.asset_kind)
        score += 2 * (entry.subscriber_status == request.subscriber_status)
        score += 2 * (entry.content_state == request.content_state)
        if score:
            scored.append((score, entry))
    scored.sort(key=lambda item: (-item[0], item[1].question))
    return [entry for _, entry in scored[:limit]]


def suggest(request: FaqRequest, entries: list[FaqEntry], client: InfraiClient) -> list[FaqEntry]:
    """Use local state to constrain the final answer set after remote ranking."""
    eligible = choose_faqs(request, entries, limit=8)
    if not eligible:
        return []
    embedding = client.embed(request.query)
    remote = client.related(request.query, embedding, top_k=len(eligible))
    candidates = [item.question for item in eligible]
    ranked = client.rerank(request.query, candidates, top_k=3)
    order = {item.get("text", item.get("candidate", "")): index for index, item in enumerate(ranked)}
    return sorted(eligible, key=lambda item: order.get(item.question, len(order)))[:3]


FAQ_ENTRIES = [
    FaqEntry("How do I download a purchased digital asset?", "Open the delivery email and select Download.", "digital_asset", "active", "ready"),
    FaqEntry("When does a subscriber receive the update?", "Active subscribers receive the next published update.", "digital_asset", "active", "published"),
    FaqEntry("Why is my uploaded content still processing?", "Processing finishes before the asset becomes available.", "digital_asset", "active", "processing"),
]
