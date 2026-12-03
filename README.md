# AI Procurement Decision Copilot

An AI-assisted procurement evaluation application that compares vendor
quotations against a procurement requirement document. It extracts
relevant information from PDFs, evaluates vendors against mandatory
criteria, requests human input when evidence is missing, and produces
explainable procurement reports.

> **Important:** This application supports procurement decision-making.
> It does not approve vendors, place purchase orders, or make payments
> automatically. Final decisions remain with a human.

## Problem

Procurement teams often receive requirement documents and multiple
vendor quotations in different PDF formats. Manually comparing every
quotation can be slow and inconsistent. Missing information---such as
warranty, delivery time, or technical specifications---can make
comparisons difficult.

## Solution

The application provides one workflow to:

1.  Upload a procurement requirement PDF and one or more vendor
    quotation PDFs.
2.  Extract structured requirement and vendor information.
3.  Evaluate vendors against mandatory procurement criteria.
4.  Run compliance, commercial, and risk analysis in parallel.
5.  Request human input when required evidence is missing.
6.  Re-evaluate vendors using the original requirements and supplied
    evidence.
7.  Generate PDF and JSON reports showing eligible vendors, rankings,
    and exclusion reasons.

## Key Features

-   **PDF upload and extraction** --- accepts requirement and vendor
    quotation PDFs.
-   **Structured extraction** --- uses Gemini with Pydantic-based
    structured outputs.
-   **RAG document Q&A** --- chunks documents, creates embeddings,
    stores vectors in FAISS, and retrieves relevant context for document
    questions.
-   **Parallel analysis** --- LangGraph runs compliance, commercial, and
    risk analysis branches and combines their results.
-   **Deterministic evaluation** --- Python comparison logic determines
    Pass, Fail, and Unknown statuses. The LLM does not decide the final
    ranking.
-   **Human-in-the-loop review** --- users can provide missing values or
    mark evidence unavailable, then re-run evaluation.
-   **Explainable results** --- reports show eligible vendors, ranking
    method, evidence, and reasons for exclusion.
-   **PDF and JSON exports** --- download the procurement outcome in
    both formats.

## Vendor Eligibility Rules

  -----------------------------------------------------------------------
  Evaluation result                   Treatment
  ----------------------------------- -----------------------------------
  Any mandatory criterion is **Fail** Vendor is ineligible and excluded.

  No Fail, but one or more criteria   Vendor is sent for human review of
  are **Unknown**                     the specific missing fields.

  All mandatory criteria are **Pass** Vendor is eligible for ranking.
  -----------------------------------------------------------------------

### Human review

-   Review is offered only for vendors that have no confirmed Fail.
-   The user can enter missing evidence values and, where supported,
    attach supporting documents.
-   User-entered values are identified as user-provided evidence; they
    are not treated as independently verified.
-   The system re-runs deterministic evaluation against the original
    requirement.
-   If evidence remains unavailable, remains Unknown, or fails the
    requirement, the vendor is excluded.
-   A review decision alone does not automatically make a vendor
    eligible.

### Ranking and recommendation

Only vendors that pass every mandatory criterion appear in the eligible
ranking. The current report ranks eligible vendors transparently by
quoted price (lowest first); vendors without a usable price are placed
after vendors with a price. This is a price-based ordering, not a
quality score.

If no vendor passes all mandatory criteria, the report states that no
eligible vendor was found. Excluded vendors are listed separately with
their reasons.

## Architecture

``` text
                 Streamlit Frontend
                         |
                         v
                  FastAPI Backend
                         |
             PDF upload and validation
                         |
             Requirement / Vendor extraction
                         |
               Structured procurement data
                         |
                         v
                  LangGraph Workflow
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
      Compliance     Commercial        Risk
      Analysis       Analysis         Analysis
          |              |              |
          +--------------+--------------+
                         |
                         v
                  Combine Results
                         |
                Conditional routing
                   /          \
                  /            \
          No review needed   Human review
                  |            |
                  |       Evidence / values
                  |            |
                  |       Re-evaluate
                  |            |
                  +------------+
                         |
                         v
               Eligible vendor ranking
                + exclusion reasons
                         |
               PDF and JSON reports
```

### RAG document Q&A flow

``` text
PDF documents
     |
     v
Text extraction and chunking
     |
     v
Embedding generation
     |
     v
FAISS vector index
     |
     v
Relevant context retrieval
     |
     v
LLM-generated answer grounded in retrieved context
```

RAG is used for document retrieval and question answering. Vendor
eligibility and ranking are determined by comparison rules, not
free-form LLM output.

## Technology Stack

  Area                          Technology
  ----------------------------- ---------------
  Frontend                      Streamlit
  Backend API                   FastAPI
  Workflow orchestration        LangGraph
  LLM / structured extraction   Google Gemini
  Data validation               Pydantic
  PDF text extraction           PyMuPDF
  Embeddings / vector search    FAISS
  Language                      Python
  Testing                       pytest

## Project Structure

``` text
ai-procurement-copilot/
├── app/
│   ├── backend/          # FastAPI application and API routes
│   ├── frontend/         # Streamlit UI and API client
│   ├── graph/            # LangGraph state, nodes, review, workflow
│   ├── services/         # Extraction, LLM, comparison and related services
│   └── ...               # Supporting application modules
├── data/
│   └── demo/             # Demo procurement PDFs
├── scripts/              # Utility scripts
├── tests/                # Automated tests
├── .env.example          # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

The exact contents may vary as the project evolves.

## Getting Started

### Prerequisites

-   Python 3.13 (the project has been developed and tested with Python
    3.13)
-   Git
-   A Gemini API key configured using the variable names documented in
    `.env.example`

### 1. Clone the repository

``` bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd ai-procurement-copilot
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

``` powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

``` powershell
Copy-Item .env.example .env
```

Open `.env` and add your own Gemini API key and any other required
configuration. Use the exact variable names from `.env.example`.

Do not commit `.env` or expose API keys.

### 5. Start the backend

From the repository root:

``` powershell
uvicorn app.backend.main:app --reload
```

The API is available at `http://127.0.0.1:8000`.

  ---------------------------------------------------------------------------------------
  Method                  Endpoint                                Purpose
  ----------------------- --------------------------------------- -----------------------
  GET                     `/`                                     Basic service check

  GET                     `/health`                               Health check

  POST                    `/api/procurement/analyze`              Submit procurement PDFs
                                                                  for analysis

  GET                     `/api/procurement/{thread_id}`          Retrieve analysis/job
                                                                  state

  POST                    `/api/procurement/{thread_id}/review`   Submit human-review
                                                                  evidence
  ---------------------------------------------------------------------------------------

Interactive API documentation: `http://127.0.0.1:8000/docs`.

### 6. Start the frontend

Open a second terminal, activate the virtual environment, navigate to
the repository root, and run:

``` powershell
python -m streamlit run app/frontend/streamlit_app.py
```

Streamlit will print the local URL for the application.

## Demo Data

Demo PDFs are provided in:

``` text
data/demo/demo_requirement.pdf
data/demo/demo_vendor_quotations.pdf
```

Use these documents to try the end-to-end workflow.

## Run Tests

From the repository root, activate the virtual environment and run:

``` powershell
$env:PYTHONPATH = "."
python -m pytest -q
```

To compile-check the Streamlit frontend:

``` powershell
python -m py_compile .\app\frontend\streamlit_app.py
```

## Current Limitations

-   Scanned PDFs requiring OCR are not currently supported by the
    standard extraction workflow.
-   Job state and LangGraph checkpoints are held in memory; restarting
    the backend loses active job/review state.
-   The current setup is intended as a local demonstration and
    single-process application, not a production multi-worker
    deployment.
-   Human-entered evidence is labelled as user-provided and is not
    independently verified automatically.
-   Ranking is currently price-based among eligible vendors; it is not a
    weighted quality or multi-objective score.
-   The application does not automatically approve vendors or execute
    procurement transactions.

## Security and Responsible Use

-   Keep API keys and secrets in `.env`; never commit them.
-   Treat uploaded quotations and requirements as confidential business
    documents.
-   Validate extracted information against the source documents before
    making procurement decisions.
-   Review user-provided evidence and supporting documents before
    relying on them.
-   Treat the generated report as decision support, not automatic
    approval.

## Future Improvements

Potential next steps include OCR for scanned documents, persistent
job/checkpoint storage, stronger evidence provenance, configurable
ranking criteria, authentication and access control, and production
deployment hardening.

## License

Add the license and usage terms applicable to your repository before
distributing the project.
