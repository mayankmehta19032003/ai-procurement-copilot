# AI Procurement Decision Copilot — Project Status

> This file is the current project handoff document. Update it whenever a meaningful feature, milestone, or technical decision changes.

## 1. Project Overview

**Project:** AI Procurement Decision Copilot

**GitHub Repository:** https://github.com/mayankmehta19032003/ai-procurement-copilot

**Local Project Directory:** `C:\Users\Dell\OneDrive\Desktop\Project\ai-procurement-copilot`

**Current Branch:** `feature/langgraph-orchestration`

**Latest Confirmed Merged Commit on Main:** `cf9545f` — `Merge pull request #13 from mayankmehta19032003/feature/vendor-comparison`

**Current Feature:** LangGraph orchestration

**Feature Status:** Implementation and tests completed locally. Final Git review, commit, push, and pull request are pending.

**Latest Full Test Result:** 120 passed.

---

## 2. Project Objective

The AI Procurement Decision Copilot helps organizations evaluate vendor quotations against procurement requirements.

The system processes procurement requirement documents and vendor quotation documents, extracts relevant information, compares vendors, identifies risks and missing evidence, and presents the results for human review.

The objective is to make vendor evaluation more structured, consistent, explainable, and evidence-based.

The system does not automatically approve vendors, place orders, or make final procurement decisions.

---

## 3. Technology Stack

| Area | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | Streamlit (planned) |
| LLM | Google Gemini |
| LLM Integration | Google Gen AI SDK |
| Orchestration | LangGraph |
| Embeddings | Sentence Transformers |
| Embedding Model | all-MiniLM-L6-v2 |
| Vector Database | FAISS |
| PDF Processing | PyMuPDF |
| Data Validation | Pydantic |
| Testing | Pytest |
| Version Control | Git and GitHub |
| Local Configuration | Python dotenv |

### Important Technology Decisions

- FAISS is used instead of ChromaDB.
- Local JSON metadata and files are preferred for the initial version.
- PostgreSQL is not required for the initial version.
- No microservices, Kubernetes, or Docker are required for the initial version.
- Python handles deterministic calculations and comparisons.
- Gemini handles document extraction and language-based reasoning.
- LangGraph handles analysis orchestration and human-review routing.

---

## 4. Completed Features

### 4.1 Project Setup and Backend

- [x] Python virtual environment configured.
- [x] FastAPI backend initialized.
- [x] GitHub repository configured.
- [x] Basic backend health endpoint implemented.
- [x] Environment configuration using `.env`.
- [x] `.env.example` created.
- [x] `.gitignore` configured.

### 4.2 PDF Processing

- [x] PDF text extraction using PyMuPDF.
- [x] PDF file existence validation.
- [x] Encrypted PDF handling.
- [x] Page-wise text extraction.
- [x] Empty pages handled.
- [x] Page metadata preserved.
- [x] Character-based text chunking.
- [x] Configurable chunk size and overlap.

**Current limitation:** Scanned or image-only PDFs are not supported because OCR has not been implemented.

### 4.3 Embeddings and FAISS

- [x] Local embeddings using `sentence-transformers/all-MiniLM-L6-v2`.
- [x] 384-dimensional embedding vectors.
- [x] Float32 vector representation.
- [x] Vector normalization.
- [x] FAISS `IndexFlatIP` implementation.
- [x] Cosine similarity-based retrieval.
- [x] FAISS index save functionality.
- [x] FAISS index load functionality.
- [x] Chunk metadata stored separately in JSON.
- [x] Similarity-based document retrieval.

### 4.4 RAG Pipeline

- [x] Document indexing pipeline.
- [x] PDF extraction and chunking.
- [x] Embedding generation.
- [x] FAISS vector storage.
- [x] Query embedding generation.
- [x] Relevant document chunk retrieval.
- [x] Gemini-powered answer generation.
- [x] Evidence-grounded responses.
- [x] Document question-answering pipeline.

**Current limitation:** Retrieved source references identify retrieved pages, but they do not necessarily identify the exact supporting passages.

### 4.5 Procurement Requirement Extraction

- [x] Procurement requirement extraction from PDFs using Gemini.
- [x] Structured extraction using Pydantic.
- [x] Product name extraction.
- [x] RAM requirement extraction.
- [x] Storage requirement extraction.
- [x] Processor requirement extraction.
- [x] Maximum budget extraction.
- [x] Warranty requirement extraction.
- [x] Delivery requirement extraction.
- [x] Additional requirement extraction.
- [x] Missing field detection.
- [x] Review flags for incomplete extraction.
- [x] Requirement PDF processing pipeline.

### 4.6 Vendor Information Extraction

- [x] Vendor quotation extraction using Gemini.
- [x] Dynamic vendor extraction.
- [x] No fixed vendor count.
- [x] Vendor name extraction.
- [x] Product information extraction.
- [x] Quotation amount extraction.
- [x] Warranty extraction.
- [x] Delivery time extraction.
- [x] Payment terms extraction.
- [x] Technical specifications extraction.
- [x] Missing information detection.
- [x] Review flags.
- [x] Vendor PDF processing pipeline.

### 4.7 Demo Documents

- [x] Demo procurement requirement PDF created.
- [x] Demo vendor quotation PDF created.
- [x] Demo documents clearly labelled as mock data.

The current demo contains four vendors:

1. Alpha Technologies
2. Beta Systems
3. Gamma Computers
4. Delta Technologies

The demo requirements include RAM, storage, processor, budget, warranty, delivery, Wi-Fi, Windows, and manufacturer support.

### 4.8 Vendor Comparison Engine

- [x] Technical requirement comparison.
- [x] Commercial requirement comparison.
- [x] Product comparison.
- [x] RAM comparison.
- [x] Storage comparison.
- [x] Processor comparison.
- [x] Budget comparison.
- [x] Warranty comparison.
- [x] Delivery comparison.
- [x] Wi-Fi comparison.
- [x] Windows comparison.
- [x] Manufacturer support comparison.
- [x] Payment terms reported separately.
- [x] Dynamic vendor count supported.

**Comparison statuses:**

- `Pass` — Available evidence satisfies the requirement.
- `Fail` — Available evidence does not satisfy the requirement.
- `Unknown` — Evidence is missing or insufficient to make a reliable decision.

**Important rule:** Missing evidence must produce `Unknown`, not an automatic `Fail`.

**Current limitations:**
- Processor equivalence checks are conservative and are not a universal hardware benchmark.
- AMD processor equivalence may return `Unknown`.
- Manufacturer support information is not currently extracted from vendor quotations.

---

## 5. Current Feature: LangGraph Orchestration

**Branch:** `feature/langgraph-orchestration`

### 5.1 Graph State

- [x] Procurement graph state defined.
- [x] Requirement extraction results included.
- [x] Vendor extraction results included.
- [x] Vendor comparison results included.
- [x] Analysis outputs included.
- [x] Human-review state included.

### 5.2 Parallel Analysis

Three independent analysis branches have been implemented:

**1. Compliance Analysis**
- Evaluates technical requirements.
- Reviews technical comparison criteria.
- Produces Pass, Fail, or Unknown status.

**2. Commercial Analysis**
- Evaluates commercial criteria.
- Includes quotation amounts and payment terms.
- Produces Pass, Fail, or Unknown status.

**3. Risk Analysis**
- Identifies failed and unresolved criteria.
- Includes overall vendor status.
- Identifies vendors requiring human review.

### 5.3 Orchestration

- [x] LangGraph dependency added: `langgraph==1.2.24`.
- [x] Parallel branch execution implemented.
- [x] Fan-out implemented.
- [x] Fan-in implemented.
- [x] Analysis results combined.
- [x] Vendor consistency validated across branches.
- [x] Conditional routing implemented.
- [x] Human-review routing implemented.
- [x] Graph compilation with a checkpointer.

### 5.4 Human-in-the-Loop Review

- [x] Workflow pauses when human review is required.
- [x] Review request includes relevant vendor information.
- [x] Review decisions validated.
- [x] Unsupported decisions rejected.
- [x] Duplicate vendor decisions rejected.
- [x] Missing vendor decisions rejected.
- [x] Malformed review data rejected.
- [x] Workflow can resume using the submitted review response.
- [x] Review response stored in graph state.

Supported review decisions:

- `verified`
- `not_verified`
- `needs_more_information`

**Important:** Human review currently records the submitted decisions. It does not automatically modify vendor comparison statuses or approve a vendor.

### 5.5 Graph Runner

- [x] Requirement PDF processing connected.
- [x] Vendor PDF processing connected.
- [x] Vendor comparison connected.
- [x] LangGraph execution connected.
- [x] Thread ID generation implemented.
- [x] Graph result validation implemented.
- [x] Review-required status returned.
- [x] Review request returned when an interrupt occurs.

### 5.6 Important Implementation Decisions

- The three analysis branches currently use deterministic Python functions. They are not separate LLM agents.
- Requirement extraction, vendor extraction, and vendor comparison happen before graph execution.
- LangGraph orchestrates the three independent analysis branches and combines their results.
- The graph uses an in-memory checkpointer.
- In-memory checkpoints do not survive a Python process restart.
- Human review is not equivalent to final procurement approval.

---

## 6. Current Git Status

**Current branch:** `feature/langgraph-orchestration`

**Latest confirmed merged main commit:** `cf9545f`

**LangGraph feature:** Implemented and locally tested. Not yet committed or pushed.

The intended feature changes include:

```text
PROJECT_STATUS.md
requirements.txt
app/graph/__init__.py
app/graph/nodes.py
app/graph/review.py
app/graph/runner.py
app/graph/state.py
app/graph/workflow.py
tests/test_graph_nodes.py
tests/test_graph_runner.py
tests/test_review.py
tests/test_workflow.py
```

The actual staged and unstaged Git state must be verified before committing.

---

## 7. Testing Status

**Latest full test result: 120 passed.**

Tests cover:

- PDF extraction.
- Text chunking.
- Embedding generation.
- FAISS storage and retrieval.
- RAG pipeline.
- Requirement extraction.
- Vendor extraction.
- Procurement comparison.
- LangGraph analysis nodes.
- Parallel workflow execution.
- Graph runner.
- Human-review validation.
- Workflow pause and resume.

The full test suite must be run again if additional code changes are made.

Command:

```powershell
python -m pytest -v
```

---

## 8. Current Limitations

1. OCR for scanned or image-only PDFs is not implemented.
2. Processor equivalence logic is conservative.
3. Manufacturer support evidence is not fully extracted.
4. RAG references do not guarantee exact passage-level citations.
5. FAISS and metadata use local storage.
6. LangGraph checkpoints use in-memory storage.
7. Human review does not yet modify vendor comparison statuses.
8. Analysis branches are deterministic Python functions rather than separate LLM agents.
9. Streamlit frontend is not yet implemented.
10. PDF and JSON procurement report exports are not yet implemented.

These limitations should be addressed as part of relevant future features rather than by adding unnecessary infrastructure now.

---

## 9. Remaining Project Requirements

The following are planned capabilities, not all currently implemented:

- [ ] Vendor Knowledge Base.
- [ ] Vendor, model, validity, and applicability checks.
- [ ] Improved evidence verification.
- [ ] Human-review corrections reflected in the appropriate analysis results.
- [ ] FastAPI endpoints for procurement analysis and review.
- [ ] Streamlit frontend.
- [ ] PDF report generation using ReportLab.
- [ ] JSON report export.
- [ ] Complete end-to-end procurement workflow.
- [ ] Final procurement decision presented for human approval.

---

## 10. Development and Collaboration Guidelines

The project should be developed step by step.

- Understand the concept before implementing it.
- Explain why each important file exists.
- Explain the data flow between components.
- Provide exact PowerShell commands.
- Test each feature before proceeding.
- Debug using actual errors and outputs.
- Keep implementation practical and avoid unnecessary complexity.
- Do not introduce additional infrastructure without a clear requirement.
- Update this document after every meaningful milestone.

---

## 11. Git Workflow

For every substantial feature:

1. Create a separate feature branch.
2. Implement the feature.
3. Add focused tests.
4. Run the full test suite.
5. Update `PROJECT_STATUS.md`.
6. Review the complete source changes.
7. Run Git whitespace and diff checks.
8. Stage only intended files.
9. Inspect the staged diff.
10. Commit with a conventional commit message.
11. Push the feature branch.
12. Create and review a pull request.
13. Merge the pull request.
14. Pull the latest `main`.
15. Update this status document.

Never stage `.env`, `venv/`, runtime uploads, processed files, or secrets.

Never claim a commit, push, or merge until it has been verified.

---

## 12. Immediate Next Steps

### Current milestone: Complete LangGraph Git integration

1. Update and save this `PROJECT_STATUS.md`.
2. Verify Git status.
3. Run `git diff --check`.
4. Run `git diff --cached --check`.
5. Review all LangGraph source files and tests.
6. Stage the intended files.
7. Inspect the staged diff.
8. Commit using:

```powershell
git commit -m "feat: add LangGraph procurement orchestration"
```

9. Push the feature branch:

```powershell
git push -u origin feature/langgraph-orchestration
```

10. Create and review the pull request.
11. Merge into `main`.
12. Verify the merged Git state.

### Next development milestone

After LangGraph is merged, continue with the FastAPI procurement analysis and human-review endpoints, followed by the Streamlit frontend.
