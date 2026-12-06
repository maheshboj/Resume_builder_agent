# AI Job Hunter & Resume Tailoring Agent 🚀
An educational agent engineering course project teaching students how to build an autonomous, human-governed AI agent using **LangGraph**, **Browser-use**, and **Pydantic**.

---

## 🎯 What Students Learn
1. **Gmail API & Job Alert Extraction**: Reading Hirist Job Alert emails (`info@hirist.com` / `info@hirist.tech`) using `GmailToolkit` and parsing HTML bodies.
2. **Computer Use & Autonomous Web Scraping**: How to steer a real browser using `browser-use` + Playwright to find job openings.
2. **Schema-Driven Extraction**: Transforming noisy web page dumps into strictly typed Pydantic models.
3. **STAR Bullet Rewriting & ATS Matching**: Prompt engineering to align candidate achievements with job keywords without hallucination.
4. **LangGraph State Management**: Building cyclic agent workflows with branching logic.
5. **Human-in-the-Loop (HITL) Checkpointing**: Adding safety breakpoints where students review and approve proposed resume changes.
6. **Multi-Format Export**: Generating polished Markdown and formatted `.docx` resumes.

---

## 📁 Repository Structure
```
Resume_builder_agent/
│
├── notebooks/                              # Step-by-step interactive lessons
│   ├── 00_gmail_job_alerts.ipynb           # Lesson 0: Fetch Hirist Job Alerts from Gmail
│   ├── 01_intro_to_browser_use.ipynb       # Lesson 1: Browser-use live navigation
│   ├── 02_structured_job_extraction.ipynb  # Lesson 2: Pydantic schemas & LLM extraction
│   ├── 03_resume_gap_analysis.ipynb        # Lesson 3: ATS matching & STAR rewrites
│   ├── 04_langgraph_full_pipeline.ipynb    # Lesson 4: End-to-end graph with HITL
│
├── src/                                    # Modular Python package
│   ├── config.py                           # LLM configuration (OpenAI & Gemini)
│   ├── schemas.py                          # Agent state and data schemas
│   ├── gmail_agent.py                      # GmailToolkit job alert extractor
│   ├── browser_agent.py                    # Browser-use integration & fallbacks
│   ├── nodes.py                            # Extraction, analysis, tailoring nodes
│   ├── graph.py                            # LangGraph workflow builder
│   └── utils/
│       ├── doc_generator.py                # Markdown to styled DOCX compiler
│       └── diff_viewer.py                  # Rich terminal diff table
│
├── data/
│   ├── sample_resumes/
│   │   ├── master_resume_example.md        # Synthetic example resume
│   │   └── sample_resume.docx              # Synthetic sample for the app
│   └── output/                             # Generated resumes (ignored by Git)
│
├── .env.example
└── README.md
```

Local credentials (`.env`, `credentials.json`, and `token.json`) and generated
resume outputs are excluded from Git. Use only synthetic data in committed
examples, and revoke any credentials that may have been exposed.

---

## 🛠️ Quickstart Setup

### 1. Install Dependencies
```bash
uv sync
uv run playwright install
```

### 2. Configure Environment
Copy `.env.example` to `.env` and insert your API key:
```env
OPENAI_API_KEY=sk-...
# or GEMINI_API_KEY=...
```

### 3. Launch Notebooks
```bash
uv run jupyter lab
```
Navigate to `notebooks/` and follow them in sequence (01 $\rightarrow$ 04).
