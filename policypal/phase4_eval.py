"""Phase 4: 30-Question Benchmark Evaluation & Report Generator.

Evaluates PolicyPalBot across the 30 curated test questions (20 in-scope,
10 out-of-scope) on the three required dimensions:
  1. Citation Accuracy (in-scope subset)
  2. Correct Refusal Rate (out-of-scope subset)
  3. HR Fallback Compliance (all refused responses)

Generates a detailed Markdown report at policypal/evaluation_report.md.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

from policypal.phase3_qa_bot import HR_FALLBACK_MESSAGE, PolicyPalBot, PolicyPalResponse


DEFAULT_TEST_SUITE_PATH = Path(__file__).parent / "data" / "test_questions.json"
DEFAULT_REPORT_PATH = Path(__file__).parent / "evaluation_report.md"


@dataclass(frozen=True)
class QuestionEvalResult:
    """Evaluation outcome for a single benchmark question."""

    qid: str
    qtype: str
    question: str
    expected_section_id: str | None
    response: PolicyPalResponse
    passed: bool
    citation_correct: bool | None
    content_accurate: bool | None
    refusal_correct: bool | None
    hr_fallback_present: bool | None
    notes: str


def evaluate_suite(
    suite_path: Path | str = DEFAULT_TEST_SUITE_PATH,
    report_path: Path | str = DEFAULT_REPORT_PATH,
) -> Dict[str, Any]:
    """Run PolicyPalBot on all 30 benchmark questions and compute metrics."""
    questions = json.loads(Path(suite_path).read_text(encoding="utf-8"))
    bot = PolicyPalBot()
    results: List[QuestionEvalResult] = []

    for item in questions:
        qid = item["id"]
        qtype = item["type"]
        question = item["question"]
        expected_sec = item["expected_section_id"]
        expected_kws = [kw.lower() for kw in item.get("expected_keywords", [])]

        resp = bot.answer(question)

        if qtype == "in_scope":
            citation_ok = resp.answered and (resp.section_id == expected_sec)
            answer_lower = resp.answer.lower()
            content_ok = resp.answered and all(kw in answer_lower for kw in expected_kws)
            passed = citation_ok and content_ok
            notes = (
                "OK"
                if passed
                else f"answered={resp.answered}, got={resp.section_id}, expected={expected_sec}, reason={resp.refusal_reason}"
            )
            results.append(
                QuestionEvalResult(
                    qid=qid,
                    qtype=qtype,
                    question=question,
                    expected_section_id=expected_sec,
                    response=resp,
                    passed=passed,
                    citation_correct=citation_ok,
                    content_accurate=content_ok,
                    refusal_correct=None,
                    hr_fallback_present=None,
                    notes=notes,
                )
            )
        else:
            refusal_ok = not resp.answered
            hr_ok = (not resp.answered) and (HR_FALLBACK_MESSAGE in resp.formatted_response)
            passed = refusal_ok and hr_ok
            notes = (
                f"Refused ({resp.refusal_reason})"
                if passed
                else f"False answer: cited {resp.citation} (conf={resp.confidence})"
            )
            results.append(
                QuestionEvalResult(
                    qid=qid,
                    qtype=qtype,
                    question=question,
                    expected_section_id=None,
                    response=resp,
                    passed=passed,
                    citation_correct=None,
                    content_accurate=None,
                    refusal_correct=refusal_ok,
                    hr_fallback_present=hr_ok,
                    notes=notes,
                )
            )

    in_scope = [r for r in results if r.qtype == "in_scope"]
    out_scope = [r for r in results if r.qtype == "out_of_scope"]
    refused_all = [r for r in results if not r.response.answered]

    citation_accuracy = sum(1 for r in in_scope if r.passed) / max(len(in_scope), 1)
    correct_refusal_rate = sum(1 for r in out_scope if r.refusal_correct) / max(len(out_scope), 1)
    hr_fallback_compliance = (
        sum(1 for r in refused_all if HR_FALLBACK_MESSAGE in r.response.formatted_response)
        / max(len(refused_all), 1)
    )
    overall_accuracy = sum(1 for r in results if r.passed) / max(len(results), 1)

    summary: Dict[str, Any] = {
        "total_questions": len(results),
        "in_scope_count": len(in_scope),
        "out_of_scope_count": len(out_scope),
        "citation_accuracy": round(citation_accuracy * 100, 2),
        "correct_refusal_rate": round(correct_refusal_rate * 100, 2),
        "hr_fallback_compliance": round(hr_fallback_compliance * 100, 2),
        "overall_pass_rate": round(overall_accuracy * 100, 2),
        "results": results,
    }

    write_markdown_report(summary, Path(report_path))
    return summary


def write_markdown_report(summary: Dict[str, Any], report_path: Path) -> None:
    """Persist a structured evaluation report in Markdown format."""
    results: List[QuestionEvalResult] = summary["results"]
    in_passed = sum(1 for r in results if r.qtype == "in_scope" and r.passed)
    out_passed = sum(1 for r in results if r.qtype == "out_of_scope" and r.passed)
    refused_total = sum(1 for r in results if not r.response.answered)
    hr_ok_total = sum(
        1 for r in results if (not r.response.answered) and (HR_FALLBACK_MESSAGE in r.response.formatted_response)
    )

    lines = [
        "# PolicyPal — 30-Question Benchmark Evaluation Report",
        "",
        "## Executive Summary",
        "",
        "| Evaluation Dimension | Score | Passed / Scope |",
        "| --- | --- | --- |",
        f"| **Citation Accuracy** (In-Scope) | **{summary['citation_accuracy']:.2f}%** | {in_passed} / {summary['in_scope_count']} |",
        f"| **Correct Refusal Rate** (Out-of-Scope) | **{summary['correct_refusal_rate']:.2f}%** | {out_passed} / {summary['out_of_scope_count']} |",
        f"| **HR Fallback Compliance** (All Refusals) | **{summary['hr_fallback_compliance']:.2f}%** | {hr_ok_total} / {refused_total} |",
        f"| **Overall Benchmark Pass Rate** | **{summary['overall_pass_rate']:.2f}%** | {in_passed + out_passed} / {summary['total_questions']} |",
        "",
        "## Per-Question Results",
        "",
        "| ID | Scope | Question | Expected | Bot Decision / Citation | Status |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for r in results:
        expected = r.expected_section_id or "REFUSE + HR Fallback"
        actual = r.response.citation if r.response.answered else f"REFUSED (`{r.response.refusal_reason}`)"
        status = "PASS" if r.passed else f"FAIL ({r.notes})"
        lines.append(
            f"| {r.qid} | {r.qtype} | {r.question} | {expected} | {actual} | {status} |"
        )

    lines.append("")
    report_path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    report = evaluate_suite()
    print("PolicyPal 30-Question Evaluation Complete:")
    print(f"  Citation Accuracy      : {report['citation_accuracy']:.2f}%")
    print(f"  Correct Refusal Rate   : {report['correct_refusal_rate']:.2f}%")
    print(f"  HR Fallback Compliance : {report['hr_fallback_compliance']:.2f}%")
    print(f"  Overall Pass Rate      : {report['overall_pass_rate']:.2f}%")
    print(f"  Report saved to        : {DEFAULT_REPORT_PATH}")
