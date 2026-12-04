"""Phase 3: Grounded Policy Q&A Assistant with Exact Citation & Controlled Refusal.

Consumes ranked RetrievalResult items from Phase 2, verifies evidence
sufficiency before answering, returns grounded answers paired with the
exact governing policy section citation, and issues a polite refusal plus
the standardized Contact-HR fallback message when coverage is lacking.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import List, Optional

from policypal.phase1_handbook import PolicySection, load_handbook
from policypal.phase2_retriever import PolicyRetriever, RetrievalResult


HR_FALLBACK_MESSAGE = (
    "Please contact Human Resources at hr@auroratech.example (ext. 4100) "
    "or submit a ticket through the HR Service Portal for further assistance."
)


@dataclass(frozen=True)
class PolicyPalResponse:
    """Structured output returned by PolicyPal for a single employee query."""

    query: str
    answered: bool
    answer: str
    citation: Optional[str]
    section_id: Optional[str]
    hr_fallback: Optional[str]
    confidence: float
    evidence_sentences: List[str]
    refusal_reason: Optional[str]
    formatted_response: str


class PolicyPalBot:
    """Retrieval-based policy Q&A assistant with strict grounding & refusal."""

    def __init__(
        self,
        sections: Optional[List[PolicySection]] = None,
        min_combined_score: float = 0.48,
        min_bm25_score: float = 2.5,
        min_cosine_score: float = 0.08,
        min_specific_coverage: float = 0.55,
        min_vocab_presence: float = 0.50,
    ) -> None:
        self.sections = sections if sections is not None else load_handbook()
        self.retriever = PolicyRetriever(self.sections)
        self.min_combined_score = min_combined_score
        self.min_bm25_score = min_bm25_score
        self.min_cosine_score = min_cosine_score
        self.min_specific_coverage = min_specific_coverage
        self.min_vocab_presence = min_vocab_presence

    def _check_refusal(self, hits: List[RetrievalResult]) -> Optional[str]:
        """Return a refusal reason string if evidence is insufficient, else None."""
        if not hits:
            return "no_matching_tokens"

        top = hits[0]
        if top.bm25_score < self.min_bm25_score:
            return f"low_bm25_score ({top.bm25_score} < {self.min_bm25_score})"
        if top.cosine_score < self.min_cosine_score:
            return f"low_cosine_similarity ({top.cosine_score} < {self.min_cosine_score})"
        if top.combined_score < self.min_combined_score:
            return f"low_combined_score ({top.combined_score} < {self.min_combined_score})"
        if top.vocab_presence < self.min_vocab_presence:
            return (
                f"out_of_scope_terms ({top.unmatched_specific_terms}; "
                f"vocab_presence={top.vocab_presence})"
            )
        if top.specific_coverage < self.min_specific_coverage:
            return (
                f"low_topic_coverage (specific_coverage={top.specific_coverage} "
                f"< {self.min_specific_coverage})"
            )
        return None

    def answer(self, query: str) -> PolicyPalResponse:
        """Answer an employee policy question or refuse politely with HR fallback."""
        cleaned = query.strip()
        if not cleaned:
            refusal_text = (
                "I'm sorry, I couldn't find a question to look up in the company handbook. "
                + HR_FALLBACK_MESSAGE
            )
            return PolicyPalResponse(
                query=query,
                answered=False,
                answer=refusal_text,
                citation=None,
                section_id=None,
                hr_fallback=HR_FALLBACK_MESSAGE,
                confidence=0.0,
                evidence_sentences=[],
                refusal_reason="empty_query",
                formatted_response=refusal_text,
            )

        hits = self.retriever.retrieve(cleaned, top_k=3)
        refusal_reason = self._check_refusal(hits)

        if refusal_reason is not None:
            polite_refusal = (
                "I'm sorry, I could not find a policy in the AuroraTech Employee Handbook "
                "that answers your question, and I don't want to speculate outside official documentation."
            )
            formatted = f"{polite_refusal}\n\n{HR_FALLBACK_MESSAGE}"
            return PolicyPalResponse(
                query=cleaned,
                answered=False,
                answer=polite_refusal,
                citation=None,
                section_id=None,
                hr_fallback=HR_FALLBACK_MESSAGE,
                confidence=hits[0].combined_score if hits else 0.0,
                evidence_sentences=[],
                refusal_reason=refusal_reason,
                formatted_response=formatted,
            )

        top = hits[0]
        # Grounded extractive synthesis strictly from the winning section's sentences.
        evidence = top.top_sentences
        grounded_answer = " ".join(evidence)
        citation = top.section.citation
        formatted = f"{grounded_answer}\n\nCitation: {citation}"

        return PolicyPalResponse(
            query=cleaned,
            answered=True,
            answer=grounded_answer,
            citation=citation,
            section_id=top.section.section_id,
            hr_fallback=None,
            confidence=top.combined_score,
            evidence_sentences=evidence,
            refusal_reason=None,
            formatted_response=formatted,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="PolicyPal Q&A CLI")
    parser.add_argument("--ask", type=str, help="Ask a single policy question and exit.")
    args = parser.parse_args()

    bot = PolicyPalBot()

    if args.ask:
        resp = bot.answer(args.ask)
        print(resp.formatted_response)
        return

    print("PolicyPal — AuroraTech Employee Policy Assistant")
    print("Type your question (or 'quit' to exit).\n")
    while True:
        try:
            q = input("Employee> ").strip()
        except EOFError:
            break
        if not q or q.lower() in {"quit", "exit", "q"}:
            break
        resp = bot.answer(q)
        print(f"\nPolicyPal>\n{resp.formatted_response}\n")


if __name__ == "__main__":
    main()
