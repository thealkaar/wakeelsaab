from __future__ import annotations

import os

os.environ["LLM_PROVIDER"] = "mock"
os.environ.pop("GEMINI_API_KEY", None)

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings

get_settings.cache_clear()
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_reports_mock_mode_and_corpus(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["liveAi"] is False
    assert payload["llmProvider"] == "mock"
    assert payload["retrieval"] == "bm25"
    assert payload["corpus"]["chunks"] > 0
    assert payload["corpus"]["acts"] > 0
    assert payload["sessionTtlMinutes"] == 30


def test_corpus_and_samples_endpoints(client: TestClient) -> None:
    corpus = client.get("/api/corpus")
    assert corpus.status_code == 200
    corpus_payload = corpus.json()
    assert corpus_payload["stats"]["chunks"] > 0
    assert any(act["code"] == "bns-2023" for act in corpus_payload["acts"])

    samples = client.get("/api/samples")
    assert samples.status_code == 200
    sample_ids = {sample["id"] for sample in samples.json()["samples"]}
    assert {"bank-recovery", "cheque-bounce", "rent-eviction"} <= sample_ids

    draft_types = client.get("/api/draft-types")
    assert draft_types.status_code == 200
    assert "RTI Application" in draft_types.json()["draftTypes"]


def test_search_returns_grounded_sources(client: TestClient) -> None:
    response = client.get("/api/search", params={"q": "section 138 cheque dishonour", "k": 4})
    assert response.status_code == 200
    payload = response.json()
    assert payload["query"] == "section 138 cheque dishonour"
    assert payload["results"]
    assert any(result["sourceType"] == "statute" for result in payload["results"])


def test_analyze_sample_chat_draft_and_privacy_wipe(client: TestClient) -> None:
    analyze = client.post(
        "/api/analyze/sample",
        json={"sampleId": "cheque-bounce", "language": "en"},
    )
    assert analyze.status_code == 200
    analysis_payload = analyze.json()
    session_id = analysis_payload["sessionId"]
    assert session_id
    assert analysis_payload["mode"] == "mock"
    assert "Cheque" in analysis_payload["analysis"]["documentType"]
    assert analysis_payload["analysis"]["plainSummary"]
    assert analysis_payload["analysis"]["nextStepsChecklist"]
    assert "educational information" in analysis_payload["analysis"]["disclaimer"].lower()
    assert "advocate" in analysis_payload["analysis"]["disclaimer"].lower()
    assert analysis_payload["sources"]

    status = client.get(f"/api/session/{session_id}")
    assert status.status_code == 200
    assert status.json()["active"] is True

    chat = client.post(
        "/api/chat",
        json={
            "sessionId": session_id,
            "message": "What is the deadline and what happens if I ignore it?",
            "language": "en",
        },
    )
    assert chat.status_code == 200
    chat_payload = chat.json()
    assert chat_payload["mode"] == "mock"
    assert chat_payload["reply"]
    assert "educational" in chat_payload["reply"].lower()
    assert chat_payload["sources"]

    draft = client.post(
        "/api/draft",
        json={
            "sessionId": session_id,
            "draftType": "RTI Application",
            "instructions": "Ask for status of my complaint",
            "language": "en",
        },
    )
    assert draft.status_code == 200
    draft_payload = draft.json()
    assert draft_payload["mode"] == "mock"
    assert draft_payload["title"]
    assert draft_payload["content"]
    assert draft_payload["disclaimer"]

    wipe = client.delete(f"/api/session/{session_id}")
    assert wipe.status_code == 200
    assert wipe.json()["wiped"] is True
    assert wipe.json()["existed"] is True

    after = client.get(f"/api/session/{session_id}")
    assert after.status_code == 200
    assert after.json()["active"] is False

    expired_chat = client.post(
        "/api/chat",
        json={"sessionId": session_id, "message": "Can you still see my document?", "language": "en"},
    )
    assert expired_chat.status_code == 404
    assert "expired" in expired_chat.json()["error"].lower()


def test_analyze_text_and_validation_errors(client: TestClient) -> None:
    text = (
        "LEGAL NOTICE: You are called upon to pay Rs. 50,000 within 7 days. "
        "Failure will lead to a civil suit for recovery."
    )
    response = client.post("/api/analyze/text", json={"text": text, "language": "en"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "mock"
    assert payload["analysis"]["criticalDeadlines"]
    assert payload["sessionId"]

    short = client.post("/api/analyze/text", json={"text": "too short", "language": "en"})
    assert short.status_code == 422

    missing = client.post("/api/analyze/sample", json={"sampleId": "does-not-exist"})
    assert missing.status_code == 404


def test_creator_question_answers_with_creator_profile(client: TestClient) -> None:
    response = client.post(
        "/api/chat",
        json={"message": "Who made you?", "language": "en"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["reply"]
    assert "Alok Kumar" in payload["reply"]
    assert "Alkaar" in payload["reply"]
    assert "MANIT" in payload["reply"]
    assert "Farrukhabad" in payload["reply"]
    assert "https://thealkaar.github.io/alokportfolio" in payload["reply"]
    assert payload["sources"] == []


def test_chat_without_document_uses_law_library(client: TestClient) -> None:
    response = client.post(
        "/api/chat",
        json={"message": "What is the punishment for cheating under BNS?", "language": "en"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "mock"
    assert payload["reply"]
    assert "educational" in payload["reply"].lower()
    assert payload["sources"]
