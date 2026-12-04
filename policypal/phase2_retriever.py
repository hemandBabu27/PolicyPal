"""Phase 2: Hybrid Sparse Retrieval Engine (BM25 + TF-IDF Cosine Similarity).

Indexes PolicySection records from Phase 1 using phrase normalization,
controlled workplace synonyms, lightweight suffix stripping, and title-weighted
scoring. Returns ranked RetrievalResult objects with confidence, coverage,
vocabulary-presence, and sentence-level match signals for Phase 3 refusal logic.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence, Set, Tuple

from policypal.phase1_handbook import PolicySection


_TOKEN_RE = re.compile(r"[a-z0-9_]+")

# Multi-word phrase canonicalization applied before tokenization so common
# employee expressions map cleanly to the handbook's governing concepts.
_PHRASE_REPLACEMENTS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bwork(?:ing)?\s+from\s+home\b"), "remote"),
    (re.compile(r"\bwork(?:ing)?\s+remotely\b"), "remote"),
    (re.compile(r"\bpaid\s+time\s+off\b"), "pto"),
    (re.compile(r"\btime\s+off\b"), "pto"),
    (re.compile(r"\b401\s*\(\s*k\s*\)"), "401k"),
    (re.compile(r"\b401\s+k\b"), "401k"),
    (re.compile(r"\bhome\s+office\b"), "home_office"),
    (re.compile(r"\bjury\s+duty\b"), "jury_duty"),
    (re.compile(r"\bdress\s+code\b"), "dress_code"),
    (re.compile(r"\bdirect\s+deposit\b"), "direct_deposit"),
    (re.compile(r"\bparental\s+leave\b"), "parental"),
    (re.compile(r"\bmaternity\s+leave\b"), "parental"),
    (re.compile(r"\bpaternity\s+leave\b"), "parental"),
    (re.compile(r"\bsick\s+(?:leave|days?)\b"), "sick"),
    (re.compile(r"\bbereavement\s+leave\b"), "bereavement"),
    (re.compile(r"\bconflicts?\s+of\s+interest\b"), "conflict_interest"),
    (re.compile(r"\boutside\s+employment\b"), "outside_employment"),
    (re.compile(r"\banti[- ]harassment\b"), "harassment"),
    (re.compile(r"\bnon[- ]discrimination\b"), "discrimination"),
    (re.compile(r"\bprobationary\s+period\b"), "probationary"),
    (re.compile(r"\bcore\s+(?:collaboration\s+)?hours\b"), "core_hours"),
    (re.compile(r"\bworking\s+hours\b"), "working_hours"),
    (re.compile(r"\bdata\s+breach\b"), "breach"),
    (re.compile(r"\bhealth\s+insurance\b"), "medical insurance"),
    (re.compile(r"\bdental\s+insurance\b"), "dental insurance"),
    (re.compile(r"\bvision\s+insurance\b"), "vision insurance"),
    (re.compile(r"\bopen\s+enrollment\b"), "enrollment"),
    (re.compile(r"\btuition\s+(?:assistance|reimbursement)\b"), "tuition"),
    (re.compile(r"\bper\s+diem\b"), "meal"),
)

_STOPWORDS: Set[str] = {
    "a", "about", "all", "an", "and", "any", "are", "as", "at", "be", "been",
    "before", "between", "both", "but", "by", "can", "company", "could",
    "did", "do", "does", "each", "employee", "employees", "etc", "every",
    "for", "from", "get", "give", "has", "have", "here", "how", "i", "if",
    "in", "into", "is", "it", "its", "many", "may", "me", "more", "most",
    "much", "must", "my", "need", "no", "not", "of", "on", "only", "or",
    "other", "our", "out", "over", "per", "policy", "please", "provide",
    "provides", "required", "require", "rule", "rules", "say", "section",
    "should", "so", "some", "such", "take", "tell", "than", "that", "the",
    "their", "them", "then", "there", "these", "they", "this", "those",
    "through", "to", "under", "until", "up", "us", "use", "using", "was",
    "we", "were", "what", "when", "where", "which", "while", "who", "will",
    "with", "within", "without", "would", "you", "your",
    "auroratech", "handbook",
}

# Generic verbs/time-units that occur across many sections and carry weak topical specificity.
_GENERIC_POLICY_TERMS: Set[str] = {
    "allow", "allowed", "amount", "apply", "approval", "approved", "benefit",
    "benefits", "business", "calendar", "claim", "cover", "covered", "covers",
    "day", "days", "eight", "eligible", "eligibility", "expense", "expenses",
    "five", "four", "full", "hour", "hours", "limit", "long", "maximum",
    "month", "months", "much", "nine", "offer", "offers", "one", "paid",
    "pay", "payment", "period", "permitted", "receive", "reimburse",
    "reimbursed", "reimbursement", "report", "request", "seven", "six",
    "standard", "submit", "submitted", "ten", "three", "time", "two",
    "week", "weeks", "work", "working", "year", "years",
}

_SYNONYMS: Dict[str, str] = {
    "wfh": "remote",
    "telecommut": "remote",
    "telework": "remote",
    "hybrid": "hybrid",
    "vacation": "pto",
    "holiday": "holiday",
    "holidays": "holiday",
    "matern": "parental",
    "patern": "parental",
    "baby": "parental",
    "newborn": "parental",
    "adopt": "parental",
    "adoption": "parental",
    "foster": "parental",
    "caregiv": "parental",
    "funer": "bereavement",
    "ill": "sick",
    "illness": "sick",
    "flu": "sick",
    "doctor": "healthcare",
    "medic": "medical",
    "paycheck": "payroll",
    "payday": "payroll",
    "salari": "payroll",
    "biweek": "biweekly",
    "flight": "travel",
    "airfar": "travel",
    "airlin": "travel",
    "air": "travel",
    "hotel": "lodging",
    "food": "meal",
    "dinner": "meal",
    "lunch": "meal",
    "ergonom": "home_office",
    "chair": "home_office",
    "desk": "home_office",
    "stipend": "stipend",
    "gym": "wellness",
    "fit": "wellness",
    "medit": "wellness",
    "tuition": "tuition",
    "degre": "degree",
    "certif": "certification",
    "retir": "401k",
    "401k": "401k",
    "laptop": "device",
    "comput": "device",
    "password": "password",
    "phish": "phishing",
    "breach": "breach",
    "hack": "breach",
    "attir": "dress_code",
    "cloth": "dress_code",
    "wear": "dress_code",
    "jean": "dress_code",
    "bully": "harassment",
    "harass": "harassment",
    "discrimin": "discrimination",
    "vote": "election",
    "poll": "election",
    "juri": "jury_duty",
    "appeal": "grievance",
    "complaint": "grievance",
    "moonlight": "outside_employment",
    "freelanc": "outside_employment",
    "probat": "probationary",
    "mfa": "mfa",
    "encrypt": "encryption",
}


def _stem(token: str) -> str:
    """Lightweight deterministic suffix normalization for English policy words."""
    if "_" in token or len(token) <= 3:
        return token
    for suffix in (
        "ingly", "edly", "ation", "ment", "ness", "able", "ible",
        "ing", "ies", "ied", "ers", "es", "ed", "ly", "s",
    ):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            if suffix in ("ies", "ied"):
                return token[:-3] + "y"
            return token[: -len(suffix)]
    return token


def normalize_phrases(text: str) -> str:
    """Apply canonical phrase replacements to lowercased text."""
    lowered = text.lower()
    for pattern, replacement in _PHRASE_REPLACEMENTS:
        lowered = pattern.sub(f" {replacement} ", lowered)
    return lowered


def tokenize(text: str, apply_synonyms: bool = True) -> List[str]:
    """Extract normalized, stopword-filtered tokens from text."""
    normalized = normalize_phrases(text)
    raw_tokens = _TOKEN_RE.findall(normalized)

    out: List[str] = []
    for tok in raw_tokens:
        if tok in _STOPWORDS:
            continue
        stemmed = _stem(tok)
        if stemmed in _STOPWORDS:
            continue
        if apply_synonyms:
            stemmed = _SYNONYMS.get(stemmed, _SYNONYMS.get(tok, stemmed))
        out.append(stemmed)
    return out


@dataclass(frozen=True)
class RetrievalResult:
    """Ranked search hit for a single PolicySection."""

    section: PolicySection
    combined_score: float
    bm25_score: float
    cosine_score: float
    term_coverage: float
    specific_coverage: float
    vocab_presence: float
    matched_terms: List[str]
    unmatched_specific_terms: List[str]
    top_sentences: List[str]


class PolicyRetriever:
    """Hybrid BM25 + TF-IDF Cosine retriever over structured policy sections."""

    def __init__(
        self,
        sections: Sequence[PolicySection],
        k1: float = 1.5,
        b: float = 0.75,
        title_boost: float = 2.2,
    ) -> None:
        self.sections: List[PolicySection] = list(sections)
        self.k1 = k1
        self.b = b
        self.title_boost = title_boost

        self._doc_tokens: List[List[str]] = []
        self._doc_tf: List[Counter[str]] = []
        self._title_token_sets: List[Set[str]] = []
        self._doc_token_sets: List[Set[str]] = []
        df: Counter[str] = Counter()

        for sec in self.sections:
            title_toks = tokenize(sec.title)
            body_toks = tokenize(sec.content)
            weighted = title_toks * 2 + body_toks
            self._doc_tokens.append(weighted)
            tf = Counter(weighted)
            self._doc_tf.append(tf)
            self._title_token_sets.append(set(title_toks))
            doc_set = set(title_toks) | set(body_toks)
            self._doc_token_sets.append(doc_set)
            for term in doc_set:
                df[term] += 1

        self.handbook_vocab: Set[str] = set(df.keys())
        n_docs = max(len(self.sections), 1)
        self._avg_dl = sum(len(toks) for toks in self._doc_tokens) / n_docs
        self._idf: Dict[str, float] = {
            term: math.log((n_docs - freq + 0.5) / (freq + 0.5) + 1.0)
            for term, freq in df.items()
        }
        self._tfidf_idf: Dict[str, float] = {
            term: math.log((n_docs + 1.0) / (freq + 1.0)) + 1.0
            for term, freq in df.items()
        }

        self._doc_vecs: List[Dict[str, float]] = []
        self._doc_norms: List[float] = []
        for tf in self._doc_tf:
            vec: Dict[str, float] = {}
            sq_sum = 0.0
            for term, count in tf.items():
                w = (1.0 + math.log(count)) * self._tfidf_idf.get(term, 1.0)
                vec[term] = w
                sq_sum += w * w
            self._doc_vecs.append(vec)
            self._doc_norms.append(math.sqrt(sq_sum) or 1.0)

    def _score_bm25(self, query_tokens: Iterable[str], doc_idx: int) -> float:
        tf = self._doc_tf[doc_idx]
        dl = len(self._doc_tokens[doc_idx]) or 1
        norm = 1.0 - self.b + self.b * (dl / (self._avg_dl or 1.0))
        score = 0.0
        for term in query_tokens:
            freq = tf.get(term, 0)
            if freq == 0:
                continue
            idf = self._idf.get(term, 0.0)
            denom = freq + self.k1 * norm
            term_score = idf * (freq * (self.k1 + 1.0)) / denom
            if term in self._title_token_sets[doc_idx]:
                term_score *= self.title_boost
            score += term_score
        return score

    def _score_cosine(self, query_tokens: Sequence[str], doc_idx: int) -> float:
        q_tf = Counter(query_tokens)
        q_vec: Dict[str, float] = {}
        q_sq = 0.0
        for term, count in q_tf.items():
            idf = self._tfidf_idf.get(term, 0.0)
            if idf == 0.0:
                continue
            w = (1.0 + math.log(count)) * idf
            q_vec[term] = w
            q_sq += w * w
        if q_sq == 0.0:
            return 0.0
        q_norm = math.sqrt(q_sq)
        d_vec = self._doc_vecs[doc_idx]
        dot = sum(w * d_vec.get(term, 0.0) for term, w in q_vec.items())
        return dot / (q_norm * self._doc_norms[doc_idx])

    def _rank_sentences(
        self, query_tokens: Set[str], section: PolicySection, max_sentences: int = 3
    ) -> List[str]:
        if not section.sentences:
            return [section.content]
        scored: List[Tuple[float, int, str]] = []
        for idx, sent in enumerate(section.sentences):
            s_toks = set(tokenize(sent))
            overlap = query_tokens & s_toks
            weighted = sum(self._tfidf_idf.get(t, 1.0) for t in overlap)
            scored.append((weighted + 0.1 * len(overlap), -idx, sent))
        scored.sort(reverse=True)
        chosen = sorted(scored[:max_sentences], key=lambda item: -item[1])
        positive = [item[2] for item in chosen if item[0] > 0]
        return positive if positive else section.sentences[:max_sentences]

    def retrieve(self, query: str, top_k: int = 3) -> List[RetrievalResult]:
        """Retrieve and rank top_k policy sections for a natural-language query."""
        q_tokens = tokenize(query)
        if not q_tokens:
            return []

        unique_q = set(q_tokens)
        specific_q = {t for t in unique_q if t not in _GENERIC_POLICY_TERMS}
        if not specific_q:
            specific_q = unique_q

        vocab_hits = specific_q & self.handbook_vocab
        vocab_presence = len(vocab_hits) / len(specific_q)

        raw_results: List[Tuple[float, int, float, float, float, float, List[str], List[str]]] = []

        for idx, _sec in enumerate(self.sections):
            bm25 = self._score_bm25(q_tokens, idx)
            cos = self._score_cosine(q_tokens, idx)
            doc_set = self._doc_token_sets[idx]
            matched = sorted(unique_q & doc_set)
            coverage = len(matched) / len(unique_q)
            matched_specific = specific_q & doc_set
            spec_cov = len(matched_specific) / len(specific_q)
            unmatched_spec = sorted(specific_q - self.handbook_vocab)

            norm_bm25 = min(bm25 / 12.0, 1.0) if bm25 > 0 else 0.0
            combined = 0.40 * norm_bm25 + 0.30 * cos + 0.15 * coverage + 0.15 * spec_cov
            if bm25 == 0.0 and cos == 0.0:
                combined = 0.0

            raw_results.append(
                (combined, idx, bm25, cos, coverage, spec_cov, matched, unmatched_spec)
            )

        raw_results.sort(key=lambda item: (-item[0], -item[2], item[1]))
        results: List[RetrievalResult] = []
        for combined, idx, bm25, cos, coverage, spec_cov, matched, unmatched_spec in raw_results[:top_k]:
            sec = self.sections[idx]
            results.append(
                RetrievalResult(
                    section=sec,
                    combined_score=round(combined, 4),
                    bm25_score=round(bm25, 4),
                    cosine_score=round(cos, 4),
                    term_coverage=round(coverage, 4),
                    specific_coverage=round(spec_cov, 4),
                    vocab_presence=round(vocab_presence, 4),
                    matched_terms=matched,
                    unmatched_specific_terms=unmatched_spec,
                    top_sentences=self._rank_sentences(unique_q, sec),
                )
            )
        return results


if __name__ == "__main__":
    from policypal.phase1_handbook import load_handbook

    retriever = PolicyRetriever(load_handbook())
    sample_queries = [
        "How many days can I work from home each week?",
        "What is the 401k company match?",
        "Does the company reimburse cryptocurrency losses?",
    ]
    for q in sample_queries:
        hits = retriever.retrieve(q, top_k=2)
        print(f"\nQuery: {q}")
        for h in hits:
            print(
                f"  -> {h.section.citation} | combined={h.combined_score} "
                f"bm25={h.bm25_score} cos={h.cosine_score} spec_cov={h.specific_coverage} "
                f"vocab={h.vocab_presence} unmatched={h.unmatched_specific_terms}"
            )
