from typing import List, Dict, Optional
import httpx
from app.config import settings

class QueryRewriter:
    """Conversation history-aware LLM query rewriter and pronoun resolver."""

    def rewrite_query(self, query: str, conversation_history: Optional[List[Dict[str, str]]] = None) -> str:
        if not settings.ENABLE_QUERY_REWRITE:
            return query

        if not conversation_history or len(conversation_history) == 0:
            return query

        # Quick check: if query has no pronouns and is detailed enough (> 5 words), skip LLM call overhead
        pronouns = ["it", "this", "that", "they", "them", "these", "those", "he", "she", "his", "her"]
        words = [w.lower().strip("?,.") for w in query.split()]
        has_pronoun = any(p in words for p in pronouns)

        if not has_pronoun and len(words) >= 6:
            return query

        # Build prompt for resolution
        prompt = self._build_prompt(query, conversation_history)
        
        try:
            rewritten = self._call_llm(prompt)
            if rewritten and len(rewritten.strip()) > 3:
                return rewritten.strip().strip('"')
        except Exception:
            pass

        return query

    def _build_prompt(self, query: str, history: List[Dict[str, str]]) -> str:
        recent_history = history[-4:]  # Last 2 turns
        history_text = "\n".join([f"{msg['role'].capitalize()}: {msg['content']}" for msg in recent_history])
        
        return (
            "Given the following conversation history and a follow-up user query, rewrite the user query to be a standalone, self-contained search query. "
            "Resolve any pronouns (e.g. 'it', 'this', 'that table') based on context. Do NOT answer the question, only output the rewritten search query.\n\n"
            f"Conversation History:\n{history_text}\n\n"
            f"Follow-up Query: {query}\n\n"
            "Standalone Query:"
        )

    def _call_llm(self, prompt: str) -> str:
        # Anthropic direct API or fallback
        if settings.ANTHROPIC_API_KEY and settings.LLM_PROVIDER == "anthropic":
            headers = {
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }
            body = {
                "model": settings.LLM_MODEL,
                "max_tokens": 100,
                "messages": [{"role": "user", "content": prompt}]
            }
            with httpx.Client(timeout=5.0) as client:
                res = client.post("https://api.anthropic.com/v1/messages", headers=headers, json=body)
                if res.status_code == 200:
                    data = res.json()
                    return data["content"][0]["text"]
        
        elif settings.OPENAI_API_KEY and settings.LLM_PROVIDER == "openai":
            headers = {
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            }
            body = {
                "model": "gpt-3.5-turbo",
                "max_tokens": 100,
                "messages": [{"role": "user", "content": prompt}]
            }
            with httpx.Client(timeout=5.0) as client:
                res = client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body)
                if res.status_code == 200:
                    data = res.json()
                    return data["choices"][0]["message"]["content"]

        return ""

query_rewriter = QueryRewriter()
