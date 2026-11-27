# AI Procurement Decision Copilot — Project Status

> This file is the current handoff note. Update it whenever a meaningful milestone is completed or a technical decision changes.

## Current snapshot

**Project:** AI Procurement Decision Copilot  
**Local project directory:** `C:\Users\Dell\OneDrive\Desktop\Project\ai-procurement-copilot`  
**GitHub:** https://github.com/mayankmehta19032003/ai-procurement-copilot  
**Current branch:** `main`  
**Latest confirmed commit:** `4038ed2 chore: initialize project structure`  
**Latest confirmed Git state:** clean working tree, branch tracking `origin/main` (as reported by user).

## Completed

- [x] Project directory created.
- [x] Python virtual environment created as `venv` and activated.
- [x] Python version observed: `3.13.18`.
- [x] Initial directories created: `app/`, `data/`, `scripts/`, `tests/`.
- [x] `.gitignore` created. It ignores the virtual environment, `.env`, Python cache, pytest cache, `.vscode`, and runtime data directories.
- [x] `.env.example` created. It should contain placeholder values only, never real API keys.
- [x] `requirements.txt` exists and was installed successfully with `pip install -r requirements.txt`.
- [x] Initial packages confirmed installed: FastAPI, Uvicorn, Streamlit, Pydantic (plus their dependencies).
- [x] Git initialized; branch renamed to `main`.
- [x] Git local identity configured: `Mayank Mehta` and `mayankmehta880@gmail.com`. Brother's global Git configuration was left unchanged.
- [x] GitHub remote configured as `origin`: `https://github.com/mayankmehta19032003/ai-procurement-copilot.git`.
- [x] GitHub push protection detected a credential-like value in the first `.env.example` commit. The file was corrected to use a placeholder and the local first commit was amended.
- [x] Initial commit successfully pushed to GitHub.
- [x] Latest confirmed commit: `4038ed2 chore: initialize project structure`.

## Current project files confirmed in the initial commit

```text
ai-procurement-copilot/
├── app/
│   └── backend/
│       └── main.py
├── .env.example
├── .gitignore
└── requirements.txt
```

`app/backend/main.py` was an empty file at the time of the initial commit. No FastAPI endpoint has been implemented yet.

## Current phase

**Phase 1 — Project setup, final documentation and verification.**

The next development milestone is the smallest possible FastAPI application in `app/backend/main.py`, beginning with a `GET /` health/root endpoint. Do not implement uploads, analysis, RAG, agents, LangGraph, or frontend yet.

## Immediate next steps

1. Add `PROJECT_GUIDE.md` and `PROJECT_STATUS.md` to the project root.
2. Review and commit these project documentation files as a small documentation milestone.
3. Verify the local environment and current Git state.
4. Implement one minimal FastAPI `GET /` endpoint in `app/backend/main.py`.
5. Run it with Uvicorn and test it using the browser/Swagger UI.
6. Explain each concept and wait for the user's confirmation before moving to the next milestone.

## Dependency notes

The user installed `fastapi`, `uvicorn`, `streamlit`, and `pydantic` using `pip install fastapi uvicorn streamlit pydantic`, then ran `pip install -r requirements.txt`. The `pip list` output showed FastAPI `0.165.0`, Uvicorn `0.54.0`, Streamlit `1.67.0`, and Pydantic `2.14.4` at that time. `requirements.txt` was present and pinned dependencies. Do not assume these exact versions remain installed without checking.

Before adding a new dependency, explain why it is needed and verify compatibility with the current Python environment. Do not install the full future stack prematurely.

## Git workflow agreed with the user

The assistant should manage Git timing and provide exact commands only when needed. Do not ask the user to run `git add` / `git commit` after every tiny edit.

Use this practical workflow:
- Work on `main` while the project is tiny and the change is a small, low-risk setup/documentation step.
- Create a feature branch when starting a substantial, independently testable feature (for example, PDF extraction or the RAG pipeline), not for every file or tiny edit.
- Test the change before committing.
- Commit at meaningful milestones: a working feature, a completed fix, or a coherent documentation/setup change.
- Use concise conventional commit messages, e.g. `docs: add project guide and status`, `feat: add API health endpoint`, `test: add PDF extraction tests`, `fix: handle empty PDF pages`.
- Push after a meaningful commit or when ending a work session.
- Never force-push as a routine fix. If GitHub rejects a push, inspect the error first.
- Never stage `.env`, `venv/`, runtime uploads, processed files, or secrets.
- The assistant should explain what a Git command does when first introduced, but should not turn every coding step into repetitive Git instruction.

## Non-negotiable project requirements

- Dynamic vendor count; no hardcoded vendor count.
- PyMuPDF for PDF extraction.
- Chunking and embeddings.
- FAISS vector search, with metadata mapping back to original chunks, vendor IDs, document IDs, and page numbers.
- RAG grounded in retrieved evidence, using Gemini.
- Three independent analysis tasks: compliance, risk, and commercial.
- Numeric calculations in Python, not delegated to the LLM.
- LangGraph orchestration with parallel execution (fan-out/fan-in) and conditional routing.
- Vendor Knowledge Base with vendor/model/validity/applicability checks.
- Human-in-the-loop verification and final decision.
- Distinct `Pass`, `Fail`, and `Unknown` statuses.
- FastAPI backend and Streamlit frontend.
- PDF reports with ReportLab and JSON export.
- Local storage and JSON metadata for version one.
- No PostgreSQL, ChromaDB, microservices, Kubernetes, or Docker in the initial version.

## Teaching and collaboration contract

The user wants to build the project together, step by step. The assistant must:
- Teach a concept before using it.
- Explain why each important file exists before creating it.
- Explain important code and data flow.
- Provide exact run commands and expected output.
- Verify each small step and debug based on actual errors.
- Ask small comprehension questions where useful.
- Wait for confirmation before moving to the next major step.
- Avoid dumping the entire application or jumping ahead.
- Keep explanations short, simple, practical, and beginner-friendly.
- Be skeptical of unnecessary complexity and explain real-world trade-offs.

## Session handoff rule

At the end of a meaningful work session, update this file with:
- What changed.
- What was tested and the result.
- Latest commit hash and branch, if known.
- Current known issues.
- Exact next step.

At the start of a new chat/session, read `PROJECT_GUIDE.md` and `PROJECT_STATUS.md` (and inspect the repository if possible) before continuing. If the status file and actual code/Git state disagree, trust the actual repository state and reconcile this file.
