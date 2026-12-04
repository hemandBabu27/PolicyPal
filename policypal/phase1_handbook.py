"""Phase 1: Synthetic Handbook Loading and Section-Level Parsing.

Parses the structured Markdown employee handbook into discrete PolicySection
objects while preserving exact section identifiers, titles, chapters, and
individual sentences for downstream retrieval and exact citation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List


DEFAULT_HANDBOOK_PATH = Path(__file__).parent / "data" / "company_handbook.md"

_CHAPTER_RE = re.compile(r"^##\s+(Chapter\s+\d+:\s+.+)$")
_SECTION_RE = re.compile(r"^###\s+(Section\s+\d+\.\d+)\s+[—-]\s+(.+)$")
# Split sentences on period/question/exclamation followed by whitespace + capital/digit,
# while avoiding common abbreviations and decimal numbers (e.g., 1.5, $2,500, v2.4).
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")


@dataclass(frozen=True)
class PolicySection:
    """Represents a single numbered policy section from the company handbook."""

    section_id: str
    title: str
    chapter: str
    content: str
    sentences: List[str]

    @property
    def citation(self) -> str:
        """Exact standardized citation string for this policy section."""
        return f"{self.section_id} — {self.title}"


def split_sentences(text: str) -> List[str]:
    """Split a policy paragraph into clean, standalone sentences."""
    collapsed = " ".join(line.strip() for line in text.splitlines() if line.strip())
    if not collapsed:
        return []
    parts = _SENTENCE_SPLIT_RE.split(collapsed)
    return [part.strip() for part in parts if part.strip()]


def load_handbook(path: Path | str = DEFAULT_HANDBOOK_PATH) -> List[PolicySection]:
    """Load and parse the synthetic company handbook into PolicySection items."""
    handbook_path = Path(path)
    if not handbook_path.exists():
        raise FileNotFoundError(f"Handbook file not found: {handbook_path}")

    raw_lines = handbook_path.read_text(encoding="utf-8").splitlines()

    sections: List[PolicySection] = []
    current_chapter = "General"
    current_id: str | None = None
    current_title: str | None = None
    buffer: List[str] = []

    def flush_section() -> None:
        if current_id is None or current_title is None:
            return
        body = "\n".join(buffer).strip()
        if body:
            sections.append(
                PolicySection(
                    section_id=current_id,
                    title=current_title,
                    chapter=current_chapter,
                    content=body,
                    sentences=split_sentences(body),
                )
            )

    for line in raw_lines:
        stripped = line.strip()
        chapter_match = _CHAPTER_RE.match(stripped)
        if chapter_match:
            flush_section()
            current_id = None
            current_title = None
            buffer = []
            current_chapter = chapter_match.group(1).strip()
            continue

        section_match = _SECTION_RE.match(stripped)
        if section_match:
            flush_section()
            current_id = section_match.group(1).strip()
            current_title = section_match.group(2).strip()
            buffer = []
            continue

        if stripped == "---":
            continue

        if current_id is not None:
            buffer.append(line)

    flush_section()
    return sections


if __name__ == "__main__":
    loaded = load_handbook()
    print(f"Loaded {len(loaded)} policy sections from {DEFAULT_HANDBOOK_PATH.name}:")
    for sec in loaded:
        print(f"  - {sec.citation} ({len(sec.sentences)} sentences)")
