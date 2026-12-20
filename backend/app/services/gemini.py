from __future__ import annotations

import asyncio
import base64
import logging
from functools import lru_cache
from typing import Any

import httpx

from app.config import Settings, get_settings

logger = logging.getLogger("wakeelsaab.gemini")


class LLMError(RuntimeError):
    """Raised when the LLM provider cannot complete a request."""


class GeminiClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.api_key = settings.gemini_api_key.strip()
        self.base_url = settings.gemini_api_base.rstrip("/")
        self.model = settings.gemini_model
        self.vision_model = settings.effective_vision_model
        self.embed_model = settings.gemini_embed_model
        self.timeout = settings.llm_timeout_seconds

    @property
    def live(self) -> bool:
        return self.settings.live_ai

    async def _post(self, model: str, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise LLMError("GEMINI_API_KEY is not configured.")
        url = f"{self.base_url}/models/{model}:{method}"
        params = {"key": self.api_key}
        last_error: Exception | None = None
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for attempt in range(3):
                try:
                    response = await client.post(url, params=params, json=payload)
                except httpx.TimeoutException as exc:
                    last_error = exc
                    if attempt < 2:
                        await asyncio.sleep(1.5 * (attempt + 1))
                        continue
                    raise LLMError("The AI service timed out. Please try again.") from exc
                except httpx.HTTPError as exc:
                    last_error = exc
                    if attempt < 2:
                        await asyncio.sleep(1.5 * (attempt + 1))
                        continue
                    raise LLMError("Could not reach the AI service. Check your connection.") from exc

                if response.status_code == 200:
                    try:
                        return response.json()
                    except ValueError as exc:
                        raise LLMError("The AI service returned an invalid response.") from exc

                if response.status_code in (429, 500, 502, 503, 504) and attempt < 2:
                    await asyncio.sleep(1.5 * (attempt + 1))
                    continue

                detail = ""
                try:
                    body = response.json()
                    detail = str(body.get("error", {}).get("message", ""))
                except Exception:
                    detail = response.text[:300]
                if response.status_code in (400, 401, 403):
                    if "api key" in detail.lower() or response.status_code in (401, 403):
                        raise LLMError(
                            "The Gemini API key was rejected. Check GEMINI_API_KEY in your .env file."
                        )
                    raise LLMError(f"Gemini rejected the request: {detail[:240]}")
                if response.status_code == 429:
                    raise LLMError(
                        "Gemini rate limit or quota reached. Wait a moment or check your API plan."
                    )
                raise LLMError(f"Gemini error ({response.status_code}): {detail[:240]}")
        raise LLMError(f"Gemini request failed: {last_error}")

    @staticmethod
    def _extract_text(data: dict[str, Any]) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            feedback = data.get("promptFeedback") or {}
            reason = feedback.get("blockReason")
            if reason:
                raise LLMError(f"The AI safety filter blocked this request ({reason}).")
            raise LLMError("The AI service returned no answer. Please rephrase and try again.")
        candidate = candidates[0]
        content = candidate.get("content") or {}
        parts = content.get("parts") or []
        texts: list[str] = []
        for part in parts:
            if isinstance(part, dict) and not part.get("thought") and isinstance(part.get("text"), str):
                texts.append(part["text"])
        text = "".join(texts).strip()
        if not text:
            finish = candidate.get("finishReason")
            if finish == "SAFETY":
                raise LLMError("The AI safety filter blocked this response. Try rephrasing.")
            raise LLMError("The AI service returned an empty answer. Please try again.")
        return text

    async def generate_text(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
        history: list[dict[str, str]] | None = None,
    ) -> str:
        contents: list[dict[str, Any]] = []
        for turn in (history or [])[-8:]:
            role = "model" if turn.get("role") == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": turn.get("content", "")}]})
        contents.append({"role": "user", "parts": [{"text": prompt}]})
        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        data = await self._post(self.model, "generateContent", payload)
        return self._extract_text(data)

    async def generate_json(
        self,
        prompt: str,
        schema: dict[str, Any],
        system: str | None = None,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> str:
        payload: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
                "responseMimeType": "application/json",
                "responseSchema": schema,
            },
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        data = await self._post(self.model, "generateContent", payload)
        return self._extract_text(data)

    async def generate_with_image(
        self,
        image_bytes: bytes,
        mime_type: str,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.1,
        max_tokens: int = 4096,
    ) -> str:
        encoded = base64.b64encode(image_bytes).decode("ascii")
        payload: dict[str, Any] = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"inlineData": {"mimeType": mime_type, "data": encoded}},
                        {"text": prompt},
                    ],
                }
            ],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        data = await self._post(self.vision_model, "generateContent", payload)
        return self._extract_text(data)

    async def embed_text(self, text: str, task_type: str = "RETRIEVAL_QUERY") -> list[float] | None:
        if not self.live or not text.strip():
            return None
        payload = {
            "model": f"models/{self.embed_model}",
            "content": {"parts": [{"text": text[:8000]}]},
            "taskType": task_type,
        }
        try:
            data = await self._post(self.embed_model, "embedContent", payload)
        except LLMError as exc:
            logger.warning("Embedding request failed: %s", exc)
            return None
        values = (data.get("embedding") or {}).get("values")
        if not values:
            return None
        return [float(v) for v in values]

    async def embed_texts(
        self,
        texts: list[str],
        task_type: str = "RETRIEVAL_DOCUMENT",
        batch_size: int = 100,
    ) -> list[list[float]]:
        if not self.live:
            raise LLMError("GEMINI_API_KEY is required to build dense embeddings.")
        vectors: list[list[float]] = []
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            payload = {
                "requests": [
                    {
                        "model": f"models/{self.embed_model}",
                        "content": {"parts": [{"text": text[:8000]}]},
                        "taskType": task_type,
                    }
                    for text in batch
                ]
            }
            data = await self._post(self.embed_model, "batchEmbedContents", payload)
            embeddings = data.get("embeddings") or []
            if len(embeddings) != len(batch):
                raise LLMError("Embedding batch response size did not match the request.")
            for item in embeddings:
                vectors.append([float(v) for v in item.get("values", [])])
        return vectors


@lru_cache(maxsize=1)
def get_gemini() -> GeminiClient:
    return GeminiClient(get_settings())
