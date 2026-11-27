# AI Procurement Decision Copilot — Project Guide

## 1. Project mission

Build a working, portfolio-quality **AI Procurement Decision Copilot** while learning the technologies and engineering decisions behind it.

There are two equally important outcomes:

1. A useful, reliable application.
2. The ability to explain its architecture, code, trade-offs, and behavior in an interview.

This is a decision-support system. It must never automatically approve a vendor, place an order, or make a payment. A human makes the final procurement decision.

## 2. Problem and user workflow

A user uploads:
- One **Requirement PDF** describing what the company wants to purchase.
- One **Vendor Information PDF** containing quotations and information for multiple vendors.

The application extracts the content, identifies vendors dynamically, compares each vendor against the requirements, identifies risks and missing details, searches historical vendor documents for supporting evidence, and prepares a recommendation with sources. A human reviews the findings and makes the final decision.

The vendor count must be dynamic. Never hardcode a fixed number of vendors.

## 3. Required capabilities

### 3.1 PDF upload and processing
- Accept a requirement PDF and a vendor information PDF.
- Extract text using **PyMuPDF**.
- Preserve page numbers and source-document references.
- Identify any number of vendors from the vendor document.
- Handle missing, unclear, or poorly formatted text without inventing values.

### 3.2 RAG and FAISS
Required flow:
1. Extract text.
2. Split text into chunks.
3. Generate embeddings.
4. Store vectors in **FAISS**.
5. Retrieve relevant chunks by similarity search.
6. Pass retrieved evidence to Gemini.
7. Produce answers grounded in the retrieved evidence, with source/page references.

FAISS is a vector-search index, not the original-document store and not a full database. Keep original documents and metadata separately using local files and JSON. Do not add PostgreSQL or ChromaDB in the first version.

### 3.3 Vendor analysis
Run three independent analysis tasks:
- **Compliance:** required specifications, mandatory requirements, unmet requirements, and missing information.
- **Risk:** warranty limitations, unclear delivery conditions, risky payment terms, and contractual concerns.
- **Commercial:** prices, delivery costs, other commercial terms, and competitiveness.

Use normal Python for deterministic numeric calculations. Use Gemini for interpreting document language, not basic arithmetic. The three tasks must run in parallel through **LangGraph**, and their findings must be combined.

### 3.4 Vendor Knowledge Base
Create a local knowledge base from historical vendor documents:
- Previous quotations.
- Warranty certificates.
- Product specification sheets.
- Vendor agreements.
- Other official vendor documents.

When current information is missing, search for potentially relevant historical evidence. Before relying on it, a human must verify:
- Vendor identity.
- Product/model.
- Document validity date.
- Applicability to the current quotation.

A different model, expired document, or unverified historical document is not confirmed proof. If reliable evidence is unavailable, the result remains **Unknown**.

### 3.5 Human-in-the-loop
Use exactly these distinct statuses:
- **Pass:** reliable evidence confirms the requirement is satisfied.
- **Fail:** reliable evidence confirms the requirement is not satisfied.
- **Unknown:** there is not enough reliable evidence.

For Unknown results, search the knowledge base, show possible evidence, and ask a human to verify it. If no suitable evidence exists, allow clarification or a new official document. Keep the result Unknown until reliable evidence exists. Missing information alone must not automatically reject a vendor.

### 3.6 Reports
Produce:
- Vendor comparison table.
- Compliance results.
- Risk analysis.
- Commercial comparison.
- Missing information.
- Supporting evidence with source-document/page references.
- Recommendation and reasons.
- Human-review status.

Export both:
- PDF using **ReportLab**.
- JSON using Python.

## 4. Technology choices

| Technology | Responsibility |
|---|---|
| Python | Main language |
| FastAPI | Backend API |
| Uvicorn | Local ASGI server for FastAPI |
| Streamlit | Frontend UI |
| Pydantic | Validate structured inputs and outputs |
| LangGraph | Workflow orchestration, parallel branches, conditional routing, human review |
| Gemini API | LLM-based document understanding and analysis |
| PyMuPDF | PDF text extraction |
| Embedding model | Convert text chunks into vectors |
| FAISS | Vector similarity search |
| JSON + local files | Simple metadata and document storage |
| ReportLab | PDF report generation |
| Pytest | Automated tests |

Keep the first version local and straightforward. Do not introduce microservices, Kubernetes, Docker, PostgreSQL, ChromaDB, or unnecessary frameworks.

## 5. High-level architecture

```mermaid
flowchart TD
    UI[Streamlit UI] <--> API[FastAPI backend]
    U[Requirement PDF + Vendor PDF] --> API
    API --> P[PyMuPDF extraction]
    P --> S[Structured requirements and vendor data]
    P --> C[Chunking + source metadata]
    C --> E[Embeddings]
    E --> F[FAISS vector index]
    F --> R[RAG evidence retrieval]
    S --> G[LangGraph workflow]
    R --> G
    G --> A[Parallel analysis]
    A --> CO[Compliance]
    A --> RI[Risk]
    A --> CM[Commercial]
    CO --> M[Combine findings]
    RI --> M
    CM --> M
    M --> Q{Missing or uncertain evidence?}
    Q -->|Yes| KB[Search vendor knowledge base]
    KB --> H[Human verifies vendor, model, validity, applicability]
    H --> M
    Q -->|No| REC[Recommendation with evidence]
    M --> REC
    REC --> HR[Human makes final decision]
    HR --> REP[PDF and JSON reports]
```

## 6. Proposed project structure

Create files only when their phase is reached. This is the target structure, not a demand to create everything at once.

```text
ai-procurement-copilot/
├── app/
│   ├── frontend/
│   │   └── streamlit_app.py
│   ├── backend/
│   │   ├── main.py
│   │   └── routes/
│   │       ├── documents.py
│   │       ├── analysis.py
│   │       └── review.py
│   ├── core/
│   │   ├── config.py
│   │   └── logging_config.py
│   ├── document_processing/
│   │   ├── pdf_extractor.py
│   │   └── chunker.py
│   ├── rag/
│   │   ├── embeddings.py
│   │   ├── faiss_store.py
│   │   └── retriever.py
│   ├── agents/
│   │   ├── compliance_agent.py
│   │   ├── risk_agent.py
│   │   ├── commercial_agent.py
│   │   └── recommendation_agent.py
│   ├── workflow/
│   │   ├── state.py
│   │   ├── nodes.py
│   │   ├── edges.py
│   │   └── graph.py
│   ├── knowledge_base/
│   │   ├── vendor_search.py
│   │   └── document_verification.py
│   ├── services/
│   │   ├── comparison_service.py
│   │   └── report_service.py
│   ├── schemas/
│   │   ├── document.py
│   │   ├── vendor.py
│   │   └── analysis.py
│   └── utils/
│       └── file_utils.py
├── data/
│   ├── mock/
│   │   ├── requirements/
│   │   ├── vendors/
│   │   └── vendor_knowledge_base/
│   ├── uploads/
│   ├── processed/
│   └── faiss_index/
├── scripts/
│   └── create_mock_data.py
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── run.py
```

Folder responsibilities:
- `app/frontend/`: Streamlit screens and user interactions.
- `app/backend/`: FastAPI application and HTTP routes.
- `app/core/`: shared configuration and logging.
- `app/document_processing/`: PDF extraction and chunking.
- `app/rag/`: embeddings, FAISS persistence, and retrieval.
- `app/agents/`: independent analyses and recommendation logic.
- `app/workflow/`: LangGraph state, nodes, edges, and graph.
- `app/knowledge_base/`: historical vendor search and evidence verification.
- `app/services/`: application-level orchestration and report generation.
- `app/schemas/`: Pydantic models.
- `app/utils/`: small reusable utilities.
- `data/mock/`: synthetic sample PDFs and records, clearly labelled DEMO / MOCK DATA.
- `data/uploads/`: runtime user uploads; excluded from Git.
- `data/processed/`: runtime extracted data; excluded from Git.
- `data/faiss_index/`: runtime vector index; excluded from Git.
- `scripts/`: helper scripts such as mock-data generation.
- `tests/`: automated tests.

## 7. Mock data requirements

We have no real company documents, so create realistic synthetic examples and clearly label every generated document **DEMO / MOCK DATA**.

Create:
- A requirement PDF. Initial example: laptop purchase with minimum 16 GB RAM, 512 GB SSD, Intel i5 or equivalent, three-year warranty, delivery within 15 days, and budget up to ₹70,000 per unit. These are sample values and can be revised.
- One vendor information PDF containing multiple vendors with different specifications, prices, warranty, delivery, and payment terms.
- Historical vendor knowledge-base documents: previous quotations, warranty certificates, product specifications, and vendor agreements.

Include realistic edge cases:
- Current quotation has missing information.
- Historical document may help.
- Historical document refers to a different product model.
- Historical document is expired or otherwise not applicable.

The application must support new uploads later.

## 8. LangGraph workflow requirements

Conceptual flow:

```mermaid
flowchart TD
    A[Upload PDFs] --> B[Extract requirements and vendors]
    B --> C[Retrieve document evidence]
    C --> D[Parallel analysis fan-out]
    D --> E[Compliance]
    D --> F[Risk]
    D --> G[Commercial]
    E --> H[Combine findings fan-in]
    F --> H
    G --> H
    H --> I{Information missing?}
    I -->|Yes| J[Search vendor knowledge base]
    J --> K[Human verifies evidence]
    K --> L[Update findings]
    I -->|No| M[Recommendation]
    L --> M
    M --> N[Human reviews and chooses]
    N --> O[PDF / JSON report]
```

Build it progressively and teach:
- Graph state.
- Nodes and edges.
- Conditional routing.
- Parallel execution.
- Fan-out and fan-in.
- Passing state between nodes.
- Human interrupt and resume.

Do not dump a finished graph implementation.

## 9. API requirements

Implement only the required endpoints initially:

```text
POST /documents/upload
POST /cases/{case_id}/analyze
GET  /cases/{case_id}/results
POST /cases/{case_id}/review
```

Teach API, endpoint, request/response, FastAPI, Pydantic schemas, and how Streamlit communicates with FastAPI.

## 10. Development roadmap — follow this order

1. **Project setup:** directory, virtual environment, folder structure, dependencies, `.env.example`, `.gitignore`, and environment verification.
2. **Mock data:** requirement PDF, multi-vendor PDF, historical vendor documents.
3. **PDF processing:** upload, PyMuPDF extraction, page-level text, dynamic vendor identification, handling poor formatting.
4. **Chunking and embeddings:** chunk strategy, embedding model, vector dimensions.
5. **FAISS:** index, metadata mapping, persistence, similarity search, document/vendor/page references.
6. **RAG:** Gemini integration, evidence-grounded responses, citations to source documents/pages, handling unsupported answers.
7. **Vendor comparison:** compliance, risk, commercial; Python calculations; Pydantic outputs; independent tests.
8. **LangGraph:** state, nodes, edges, parallel branches, fan-in, conditional routing, knowledge-base branch, human review, recommendation.
9. **Vendor knowledge base:** metadata filtering and human verification of vendor/model/validity/applicability.
10. **FastAPI backend:** required endpoints, workflow integration, file handling, errors, Swagger testing.
11. **Streamlit frontend:** upload, analysis trigger, progress, comparison, findings, human review, recommendation, downloads.
12. **Reports and tests:** ReportLab PDF, JSON, unit/integration/end-to-end tests, README.

Do not skip phases or implement the whole application in one response.

## 11. Learn-while-building rules

The assistant must act as senior Python developer, software architect, and coding mentor.

For each small step:
1. Explain what the concept is.
2. Explain why this project needs it and what problem it solves.
3. Explain where it fits in the architecture.
4. Explain why the file is needed before creating it.
5. Show the code in a small increment.
6. Explain important imports, functions, parameters, return values, data structures, and execution flow.
7. Give the exact command to run.
8. State the expected output.
9. Help verify and debug it.
10. Ask a small question or exercise to check understanding.
11. Wait for the user's confirmation before the next major step.

Do not turn this into a copy-paste exercise. Make the user think. Give hints before full answers when appropriate. When an error is shared, identify the actual cause before recommending changes.

Keep explanations simple and practical. Do not repeat basic Python explanations unnecessarily.

## 12. Engineering and safety rules

- Readable Python, meaningful names, and useful type hints.
- Separate responsibilities without overengineering.
- Validate structured LLM outputs; never blindly trust them.
- Keep API keys in environment variables, never in source control.
- Use logging where appropriate.
- Use Python for deterministic numeric calculations.
- Preserve original documents and source/page references.
- Never fabricate vendor facts or supporting evidence.
- Keep `Pass`, `Fail`, and `Unknown` distinct.
- Do not treat an unverified historical document as confirmed evidence.
- Filter knowledge-base retrieval by vendor and check product/model and validity.
- Clearly label all mock documents.
- Test important functionality.
- Avoid unnecessary agents, microservices, Kubernetes, Docker in the initial version, PostgreSQL, ChromaDB, and unnecessary abstractions.

## 13. Completion criteria

The final application should allow a user to:
1. Upload a requirement PDF and a vendor PDF containing any number of vendors.
2. Extract requirements and vendor details.
3. Chunk documents, generate embeddings, and index them in FAISS.
4. Retrieve evidence with RAG and source/page references.
5. Run compliance, risk, and commercial analysis in parallel with LangGraph.
6. Combine findings and conditionally search the Vendor Knowledge Base when evidence is missing.
7. Ask a human to verify historical evidence.
8. Present an evidence-backed recommendation for human review.
9. Generate PDF and JSON reports.

The user should also be able to explain the project structure, PDF processing, embeddings, FAISS, RAG, Gemini, LangGraph, parallel execution, conditional routing, human-in-the-loop, Pydantic, FastAPI, Streamlit, testing, and debugging.

---

**Guiding principle:** Build a working, understandable project—not the most complicated architecture possible.
