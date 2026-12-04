"""Streamlit Frontend for PolicyPal — Retrieval-Based Policy Q&A Assistant.

Run from workspace root:
    streamlit run policypal/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, List

import streamlit as st

# Ensure workspace root is importable regardless of where `streamlit run` is invoked.
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from policypal.phase1_handbook import PolicySection, load_handbook  # noqa: E402
from policypal.phase3_qa_bot import HR_FALLBACK_MESSAGE, PolicyPalBot, PolicyPalResponse  # noqa: E402
from policypal.phase4_eval import evaluate_suite  # noqa: E402

st.set_page_config(
    page_title="PolicyPal — Policy Q&A Assistant",
    page_icon="📘",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource(show_spinner="Loading company handbook...")
def get_handbook() -> List[PolicySection]:
    """Load and cache the parsed company handbook sections."""
    sections = load_handbook()
    if not sections:
        raise ValueError("Handbook loaded with 0 policy sections.")
    return sections


def build_bot(
    sections: List[PolicySection],
    min_combined: float,
    min_specific_cov: float,
    min_vocab_pres: float,
) -> PolicyPalBot:
    """Create a PolicyPalBot with the currently configured refusal thresholds."""
    return PolicyPalBot(
        sections=sections,
        min_combined_score=min_combined,
        min_specific_coverage=min_specific_cov,
        min_vocab_presence=min_vocab_pres,
    )


def render_bot_response(resp: PolicyPalResponse, section_lookup: Dict[str, PolicySection]) -> None:
    """Render a structured PolicyPal answer or polite HR-fallback refusal."""
    if resp.answered:
        st.markdown(resp.answer)
        st.success(f"**Exact Citation:** `{resp.citation}`  |  **Confidence:** `{resp.confidence:.2f}`")
        if resp.section_id and resp.section_id in section_lookup:
            sec = section_lookup[resp.section_id]
            with st.expander(f"View Full Policy Passage ({sec.citation})"):
                st.caption(sec.chapter)
                st.write(sec.content)
    else:
        st.warning(resp.answer)
        st.info(f"**Contact-HR Fallback:** {resp.hr_fallback or HR_FALLBACK_MESSAGE}")
        if resp.refusal_reason:
            with st.expander("Refusal Gate Diagnostics"):
                st.code(
                    f"Reason: {resp.refusal_reason}\n"
                    f"Top candidate confidence: {resp.confidence:.4f}"
                )


def main() -> None:
    try:
        sections = get_handbook()
    except Exception as exc:
        st.error(f"Failed to load the policy handbook: {exc}")
        st.info(
            "Verify that the handbook data file exists in the repository and that "
            "`policypal.phase1_handbook.load_handbook()` succeeds from the project root."
        )
        st.stop()

    section_lookup = {sec.section_id: sec for sec in sections}

    st.title("📘 PolicyPal — Company Policy Q&A Assistant")
    st.caption(
        "Grounded answers from the AuroraTech Employee Handbook with exact policy section citations "
        "and controlled polite refusals with Contact-HR escalation."
    )

    with st.sidebar:
        st.header("Configuration")
        st.markdown(f"**Handbook Sections Loaded:** `{len(sections)}`")

        min_combined = st.slider(
            "Min Combined Retrieval Score",
            min_value=0.10,
            max_value=0.80,
            value=0.48,
            step=0.02,
            help="Minimum blended BM25 + TF-IDF cosine + coverage score required to answer.",
        )
        min_specific_cov = st.slider(
            "Min Specific Topic Coverage",
            min_value=0.10,
            max_value=1.00,
            value=0.55,
            step=0.05,
            help="Minimum fraction of subject-specific query terms that must match the winning section.",
        )
        min_vocab_pres = st.slider(
            "Min Handbook Vocabulary Presence",
            min_value=0.10,
            max_value=1.00,
            value=0.50,
            step=0.05,
            help="Minimum fraction of subject-specific query terms that must exist anywhere in the handbook.",
        )

        if st.button("Clear Chat History", width="stretch"):
            st.session_state["messages"] = []
            st.rerun()

        st.divider()
        st.subheader("Quick Sample Prompts")
        sample_prompts = [
            "How many days per week can eligible employees work from home?",
            "How does the 401(k) employer matching contribution work?",
            "When is a doctor's note required for sick leave?",
            "Are pets allowed inside AuroraTech offices?",
            "Does the company reimburse cryptocurrency losses?",
        ]
        for idx, sample in enumerate(sample_prompts):
            if st.button(sample, key=f"sample_{idx}", width="stretch"):
                st.session_state["pending_prompt"] = sample

    bot = build_bot(sections, min_combined, min_specific_cov, min_vocab_pres)

    tab_chat, tab_handbook, tab_eval = st.tabs(
        ["💬 Ask PolicyPal", "📖 Handbook Explorer", "📊 30-Question Benchmark"]
    )

    # ------------------------------------------------------------------ #
    # Tab 1: Interactive Q&A Chat                                         #
    # ------------------------------------------------------------------ #
    with tab_chat:
        if "messages" not in st.session_state:
            st.session_state["messages"] = []

        for msg in st.session_state["messages"]:
            with st.chat_message(msg["role"]):
                if msg["role"] == "user":
                    st.markdown(msg["content"])
                else:
                    render_bot_response(msg["response"], section_lookup)

        user_prompt = st.chat_input("Ask an employee policy question (e.g., PTO, remote work, 401k, travel)...")
        if not user_prompt and "pending_prompt" in st.session_state:
            user_prompt = st.session_state.pop("pending_prompt")

        if user_prompt:
            st.session_state["messages"].append({"role": "user", "content": user_prompt})
            with st.chat_message("user"):
                st.markdown(user_prompt)

            response = bot.answer(user_prompt)
            st.session_state["messages"].append({"role": "assistant", "response": response})
            with st.chat_message("assistant"):
                render_bot_response(response, section_lookup)

    # ------------------------------------------------------------------ #
    # Tab 2: Handbook Explorer                                            #
    # ------------------------------------------------------------------ #
    with tab_handbook:
        chapters = ["All Chapters"] + sorted({sec.chapter for sec in sections})
        col_filter, col_search = st.columns([1, 2])
        with col_filter:
            selected_chapter = st.selectbox("Filter by Chapter", chapters)
        with col_search:
            keyword_filter = st.text_input("Filter sections by keyword", placeholder="e.g., parental, stipend, MFA")

        filtered = [
            sec
            for sec in sections
            if (selected_chapter == "All Chapters" or sec.chapter == selected_chapter)
            and (
                not keyword_filter.strip()
                or keyword_filter.lower() in sec.title.lower()
                or keyword_filter.lower() in sec.content.lower()
            )
        ]

        st.write(f"Showing **{len(filtered)}** of **{len(sections)}** policy sections:")
        for sec in filtered:
            with st.expander(f"{sec.citation}  ({sec.chapter})"):
                st.write(sec.content)

    # ------------------------------------------------------------------ #
    # Tab 3: 30-Question Benchmark Evaluation                             #
    # ------------------------------------------------------------------ #
    with tab_eval:
        st.markdown(
            "Run the curated **30-question benchmark** (20 in-scope handbook queries + 10 out-of-scope prompts) "
            "to measure **Citation Accuracy**, **Correct Refusal Rate**, and **HR Fallback Compliance**."
        )
        if st.button("Run 30-Question Benchmark", type="primary"):
            st.session_state["eval_summary"] = evaluate_suite()

        summary = st.session_state.get("eval_summary")
        if summary is None:
            summary = evaluate_suite()
            st.session_state["eval_summary"] = summary

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Citation Accuracy", f"{summary['citation_accuracy']:.2f}%", f"{summary['in_scope_count']} in-scope")
        m2.metric("Correct Refusal Rate", f"{summary['correct_refusal_rate']:.2f}%", f"{summary['out_of_scope_count']} out-of-scope")
        m3.metric("HR Fallback Compliance", f"{summary['hr_fallback_compliance']:.2f}%")
        m4.metric("Overall Pass Rate", f"{summary['overall_pass_rate']:.2f}%", f"{summary['total_questions']} total")

        scope_filter = st.radio("Filter Questions", ["All (30)", "In-Scope (20)", "Out-of-Scope (10)"], horizontal=True)
        rows = []
        for r in summary["results"]:
            if scope_filter == "In-Scope (20)" and r.qtype != "in_scope":
                continue
            if scope_filter == "Out-of-Scope (10)" and r.qtype != "out_of_scope":
                continue
            rows.append(
                {
                    "ID": r.qid,
                    "Scope": r.qtype,
                    "Question": r.question,
                    "Expected": r.expected_section_id or "REFUSE + HR Fallback",
                    "Bot Output": r.response.citation if r.response.answered else f"REFUSED ({r.response.refusal_reason})",
                    "Status": "PASS" if r.passed else "FAIL",
                }
            )
        st.dataframe(rows, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
