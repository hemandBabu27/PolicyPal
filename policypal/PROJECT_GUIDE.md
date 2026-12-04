# PolicyPal — Complete Project Guide (Phased Implementation)

> **Track ID:** 37 — *Retrieval-Based Policy Q&A Assistant*  
> **Goal:** Answer employee policy questions strictly from a synthetic company handbook, cite the exact governing policy section, and politely refuse with a standardized Contact-HR fallback message whenever the handbook lacks supporting evidence.

---

## 1. Problem Overview & Core Requirements

Employees often struggle to locate accurate rules inside lengthy company handbooks. Keyword-only search returns fragmented snippets without clear context, while unconstrained generative AI models risk hallucinating non-existent policies.

**PolicyPal** solves this by enforcing four strict requirements:
1. **Grounded Policy Retrieval:** Retrieve relevant passages directly from a structured synthetic company handbook.
2. **Exact Policy Section Citation:** Append the exact section ID and title (e.g., `Section 2.3 — Parental Leave`) to every answered query.
3. **Controlled Polite Refusal:** Detect out-of-scope or unsupported questions and refuse politely without speculating.
4. **Contact-HR Fallback Message:** Include a standardized Human Resources escalation message on every refused response.

---

## 2. System Architecture

```mermaid
flowchart LR
    Q["Employee Question"] --> P2["Phase 2: Hybrid Retriever<br/>(BM25 + TF-IDF Cosine + Coverage)"]
    H["Phase 1: Synthetic Handbook<br/>(26 Numbered Sections)"] --> P1["Section & Sentence Parser"]
    P1 --> P2
    P2 --> G{"Phase 3: Evidence<br/>Sufficiency Gate"}
    G -- "Pass (In-Scope)" --> A["Grounded Extractive Answer<br/>+ Exact Section Citation"]
    G -- "Fail (Out-of-Scope)" --> R["Polite Refusal<br/>+ Contact-HR Fallback"]
    P4["Phase 4: 30-Question Benchmark"] --> G
    G --> E["evaluation_report.md"]
```

---

## 3. Project Structure

```text
policypal/
├── __init__.py
├── data/
│   ├── company_handbook.md     # Phase 1: Structured synthetic handbook (6 chapters, 26 sections)
│   └── test_questions.json     # Phase 4: 30 benchmark questions (20 in-scope, 10 out-of-scope)
├── phase1_handbook.py          # Phase 1: Handbook loader & section/sentence parser
├── phase2_retriever.py         # Phase 2: Hybrid BM25 + TF-IDF cosine retrieval engine
├── phase3_qa_bot.py            # Phase 3: Grounded Q&A bot, citation formatter, refusal gate & CLI
├── phase4_eval.py              # Phase 4: Automated 30-question evaluation & report generator
├── app.py                      # Phase 5: Streamlit web UI (Chat, Handbook Explorer, Benchmark)
├── requirements.txt            # Optional UI dependency (streamlit)
├── evaluation_report.md        # Phase 4 Output: Detailed pass/fail report across all 30 queries
└── PROJECT_GUIDE.md            # This guide
```

Phases 1–4 run purely on the **Python 3.12 standard library**; Phase 5 adds an interactive **Streamlit** frontend (`policypal/app.py`).

---

## 4. Phased Breakdown

### Phase 1 — Synthetic Handbook & Structured Parsing
- **Files:** `policypal/data/company_handbook.md`, `policypal/phase1_handbook.py`
- **What it does:**
  - Defines the **AuroraTech Solutions Employee Policy Handbook (v2.4)** across **6 chapters** and **26 numbered sections** (`Section 1.1` through `Section 6.4`), covering working hours, hybrid/remote work, overtime, probation, PTO, sick leave, parental leave, bereavement, holidays, jury duty/voting, payroll, travel, meals, home office stipends, expense deadlines, health insurance, 401(k), tuition assistance, wellness, IT security, acceptable use, incident reporting, anti-harassment, conflicts of interest, dress code, and disciplinary/grievance procedures.
  - `load_handbook()` parses Markdown headings (`## Chapter ...` and `### Section X.Y — Title`) into immutable `PolicySection` dataclasses containing `section_id`, `title`, `chapter`, `content`, and sentence-split `sentences`.
- **Run Phase 1:**
  ```powershell
  python -m policypal.phase1_handbook
  ```

---

### Phase 2 — Hybrid Retrieval Engine
- **File:** `policypal/phase2_retriever.py`
- **What it does:**
  - Preprocesses both handbook sections and incoming questions using:
    - **Canonical phrase normalization** (e.g., `"work from home"` → `"remote"`, `"paid time off"` → `"pto"`, `"401(k)"` → `"401k"`, `"jury duty"` → `"jury_duty"`).
    - **Lightweight suffix stemming** and **stopword filtering**.
    - **Controlled workplace synonyms** (e.g., `"vacation"` → `"pto"`, `"laptop"` → `"device"`, `"gym"` → `"wellness"`).
  - Indexes sections with **title boosting (`2.2x`)** and computes four complementary relevance signals per section:
    1. **BM25 Score** (term frequency saturation + document length normalization).
    2. **TF-IDF Cosine Similarity** (L2-normalized vector similarity).
    3. **Overall Term Coverage** (fraction of query tokens present in the section).
    4. **Specific Topic Coverage & Vocabulary Presence** (fraction of non-generic subject terms matched in the section and anywhere in the handbook).
  - Ranks sentences inside the winning section (`top_sentences`) so Phase 3 surfaces the exact sentences answering the question.
- **Run Phase 2:**
  ```powershell
  python -m policypal.phase2_retriever
  ```

---

### Phase 3 — Grounded Q&A, Exact Citation & Controlled Refusal
- **File:** `policypal/phase3_qa_bot.py`
- **What it does:**
  - `PolicyPalBot.answer(query)` passes the top retrieved section through a **5-check Evidence Sufficiency Gate** (`_check_refusal`):
    - `bm25_score >= 2.5`
    - `cosine_score >= 0.08`
    - `combined_score >= 0.48`
    - `vocab_presence >= 0.50`
    - `specific_coverage >= 0.55`
  - **If all checks pass (In-Scope):** Constructs a grounded answer strictly from the top-ranked section's `top_sentences` and appends the exact citation:
    ```text
    Citation: Section X.Y — <Exact Section Title>
    ```
  - **If any check fails (Out-of-Scope / Unsupported):** Refuses politely without fabricating policy details and appends the standardized Contact-HR fallback message:
    ```text
    Please contact Human Resources at hr@auroratech.example (ext. 4100) or submit a ticket through the HR Service Portal for further assistance.
    ```
- **Run Phase 3 (Single Question or Interactive CLI):**
  ```powershell
  python -m policypal.phase3_qa_bot --ask "How many days per week can I work from home?"
  python -m policypal.phase3_qa_bot
  ```

---

### Phase 4 — 30-Question Benchmark & Evaluation Suite
- **Files:** `policypal/data/test_questions.json`, `policypal/phase4_eval.py`, `policypal/evaluation_report.md`
- **What it does:**
  - Tests PolicyPal against **30 curated questions**:
    - **20 in-scope questions (`Q01`–`Q20`)** verifying both exact governing section citation and presence of expected factual answers.
    - **10 out-of-scope questions (`Q21`–`Q30`)** covering missing topics such as office pets, paid sabbaticals, stock option vesting, cryptocurrency losses, severance formulas, work visa sponsorship, childcare, relocation packages, cafeteria hours, and guest Wi-Fi passwords.
  - Computes the three official benchmark metrics and writes `policypal/evaluation_report.md`.
- **Run Phase 4:**
  ```powershell
  python -m policypal.phase4_eval
  ```

---

### Phase 5 — Streamlit Web Frontend
- **Files:** `policypal/app.py`, `policypal/requirements.txt`
- **What it does:**
  - Provides a 3-tab web interface built with Streamlit:
    1. **Ask PolicyPal:** Interactive chat UI with quick sample prompts, exact section citation banners, expandable source passages, and polite refusal + Contact-HR fallback cards.
    2. **Handbook Explorer:** Chapter-filterable and keyword-searchable browser over all 26 policy sections.
    3. **30-Question Benchmark:** Live evaluation runner showing metric cards and the filterable 30-question results table.
  - Includes sidebar sliders for live tuning of retrieval/refusal thresholds.
- **Run Phase 5:**
  ```powershell
  streamlit run policypal/app.py
  ```

---

## 5. Benchmark Results (30 Test Questions)

| Evaluation Dimension | Measured Score | Scope |
| --- | --- | --- |
| **Citation Accuracy** | **100.00% (20 / 20)** | In-scope questions |
| **Correct Refusal Rate** | **100.00% (10 / 10)** | Out-of-scope questions |
| **HR Fallback Compliance** | **100.00% (10 / 10)** | All refused queries |
| **Overall Pass Rate** | **100.00% (30 / 30)** | Full 30-question suite |

See `policypal/evaluation_report.md` for the per-question breakdown.

---

## 6. How to Extend PolicyPal

- **Add new policies:** Append new `### Section X.Y — Title` blocks to `policypal/data/company_handbook.md`; Phase 1–4 automatically re-index them at startup.
- **Tune strictness:** Adjust `min_combined_score` or `min_specific_coverage` in `PolicyPalBot.__init__()` depending on whether you prefer higher recall or stricter refusal.
- **Optional LLM synthesis:** You can pass `top_sentences` from `PolicyPalResponse.evidence_sentences` into an LLM prompt constrained to rewrite *only* the retrieved sentences while retaining `PolicyPalResponse.citation` verbatim and bypassing the LLM whenever `answered == False`.
