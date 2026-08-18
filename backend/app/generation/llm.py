import json
import time
from typing import AsyncGenerator, Dict, Any, List, Optional
import httpx
from app.config import settings

SYSTEM_PROMPT = """You are a production-grade Document Q&A AI Assistant.
Your task is to answer the user's question strictly grounded in the provided document context blocks.

CRITICAL RULES:
1. Answer ONLY using the facts present in the provided source context. Do NOT use outside knowledge or extrapolate beyond what is explicitly stated.
2. If the answer cannot be found in the provided context, state clearly and concisely: "I cannot answer this question based on the provided document context."
3. Every factual statement or claim MUST include an inline citation formatted exactly as `[Doc: filename.ext, p.X]` pointing to the exact source reference provided.
4. Keep answers clean, professional, structured, and easy to read.

Context Blocks:
{context}
"""

class LLMClient:
    """LLM Client supporting Anthropic Claude, OpenAI, and Local Mock fallback with streaming."""

    def generate_response_sync(self, prompt: str, system_prompt: str) -> str:
        """Non-streaming generation for internal verification or evaluation."""
        if settings.ANTHROPIC_API_KEY and settings.LLM_PROVIDER == "anthropic":
            headers = {
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }
            body = {
                "model": settings.LLM_MODEL,
                "max_tokens": 1024,
                "system": system_prompt,
                "messages": [{"role": "user", "content": prompt}]
            }
            with httpx.Client(timeout=30.0) as client:
                res = client.post("https://api.anthropic.com/v1/messages", headers=headers, json=body)
                if res.status_code == 200:
                    return res.json()["content"][0]["text"]

        elif settings.OPENAI_API_KEY and settings.LLM_PROVIDER == "openai":
            headers = {
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            }
            body = {
                "model": "gpt-4o",
                "max_tokens": 1024,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ]
            }
            with httpx.Client(timeout=30.0) as client:
                res = client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body)
                if res.status_code == 200:
                    return res.json()["choices"][0]["message"]["content"]

        # Local smart mock fallback when no external API key is configured
        return self._generate_mock_response(prompt, system_prompt)

    async def generate_response_stream(
        self, prompt: str, system_prompt: str
    ) -> AsyncGenerator[str, None]:
        """Streaming token-by-token generator."""
        if settings.ANTHROPIC_API_KEY and settings.LLM_PROVIDER == "anthropic":
            headers = {
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }
            body = {
                "model": settings.LLM_MODEL,
                "max_tokens": 1024,
                "system": system_prompt,
                "stream": True,
                "messages": [{"role": "user", "content": prompt}]
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                async with client.stream("POST", "https://api.anthropic.com/v1/messages", headers=headers, json=body) as res:
                    async for line in res.aiter_lines():
                        if line.startswith("data:"):
                            data_str = line[5:].strip()
                            if data_str == "[DONE]":
                                break
                            try:
                                data = json.loads(data_str)
                                if data.get("type") == "content_block_delta":
                                    token = data.get("delta", {}).get("text", "")
                                    if token:
                                        yield token
                            except Exception:
                                pass
            return

        elif settings.OPENAI_API_KEY and settings.LLM_PROVIDER == "openai":
            headers = {
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            }
            body = {
                "model": "gpt-4o",
                "max_tokens": 1024,
                "stream": True,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ]
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                async with client.stream("POST", "https://api.openai.com/v1/chat/completions", headers=headers, json=body) as res:
                    async for line in res.aiter_lines():
                        if line.startswith("data:"):
                            data_str = line[5:].strip()
                            if data_str == "[DONE]":
                                break
                            try:
                                data = json.loads(data_str)
                                token = data.get("choices", [{}])[0].get("delta", {}).get("content", "")
                                if token:
                                    yield token
                            except Exception:
                                pass
            return

        # Mock streaming fallback for offline / keyless testing
        mock_full = self._generate_mock_response(prompt, system_prompt)
        words = mock_full.split()
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")
            import asyncio
            await asyncio.sleep(0.03)

    def _generate_mock_response(self, prompt: str, system_prompt: str) -> str:
        """Extracts facts directly from context prompt for deterministic offline response generation."""
        if "Context Blocks:\n" in system_prompt:
            context_part = system_prompt.split("Context Blocks:\n")[1].strip()
        else:
            context_part = system_prompt

        if not context_part or "No relevant source context" in context_part:
            return "I cannot answer this question based on the provided document context."

        # Parse citations from context string
        import re
        citations = re.findall(r"Document:\s*(.*?)\nPage:\s*(\d+)", context_part)
        cite_tag = f"[Doc: {citations[0][0]}, p.{citations[0][1]}]" if citations else "[Doc: context.pdf, p.1]"

        # Extract sentences from context
        lines = [line.strip() for line in context_part.split("\n") if line.strip() and not line.startswith("---") and not line.startswith("Document:") and not line.startswith("Page:") and not line.startswith("Section:") and not line.startswith("Content:")]
        relevant_text = " ".join(lines[:3])

        if not relevant_text:
            return "I cannot answer this question based on the provided document context."

        return f"Based on the provided document context, {relevant_text} {cite_tag}"

llm_client = LLMClient()
