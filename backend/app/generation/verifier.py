import re
import time
from typing import List, Dict, Any
from app.config import settings

class AnswerVerifier:
    """Post-generation Answer Verification engine checking claim groundedness against source context."""

    def verify_answer(
        self,
        generated_answer: str,
        retrieved_chunks: List[Dict[str, Any]],
        verifier_enabled: bool = settings.ENABLE_SELF_CHECK
    ) -> Dict[str, Any]:
        
        if not verifier_enabled or not generated_answer or "cannot answer" in generated_answer.lower():
            return {
                "verified_supported": True,
                "confidence_score": 1.0,
                "flagged_claims": [],
                "verified_claims": [],
                "latency_verify_ms": 0.0
            }

        start_time = time.time()

        # Split answer into sentence claims
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", generated_answer) if s.strip()]
        
        verified_claims = []
        flagged_claims = []

        context_texts = [c.get("text", "").lower() for c in retrieved_chunks]
        full_context_str = " ".join(context_texts)

        for sent in sentences:
            # Extract citation tags if any
            citation_matches = re.findall(r"\[Doc:\s*(.*?), p\.(\d+)\]", sent)
            clean_sent = re.sub(r"\[Doc:.*?, p\.\d+\]", "", sent).strip().lower()

            if not clean_sent or len(clean_sent) < 10:
                continue

            # Check overlap / inclusion heuristic
            words = [w for w in re.findall(r"\w+", clean_sent) if len(w) > 3]
            if not words:
                continue

            matching_words = sum(1 for w in words if w in full_context_str)
            support_ratio = matching_words / len(words)

            if support_ratio >= 0.5:
                verified_claims.append(sent)
            else:
                flagged_claims.append(sent)

        latency_ms = (time.time() - start_time) * 1000.0
        all_supported = len(flagged_claims) == 0
        total_checked = len(verified_claims) + len(flagged_claims)
        confidence = (len(verified_claims) / total_checked) if total_checked > 0 else 1.0

        return {
            "verified_supported": all_supported,
            "confidence_score": round(confidence, 2),
            "flagged_claims": flagged_claims,
            "verified_claims": verified_claims,
            "latency_verify_ms": latency_ms
        }

answer_verifier = AnswerVerifier()
