# DocuMind — AI-Powered Document Q&A

DocuMind is a full-stack document question-answering application. Users can upload a PDF or TXT file, ask questions about its contents, and receive answers generated from relevant document passages.

The application combines a React frontend, a FastAPI backend, ChromaDB vector search, Sentence Transformers embeddings, a Python single-tool agent, Ollama for local large-language-model generation, SQLite persistence, and an optional n8n webhook integration.

> **Project scope:** This implementation is designed for one active document at a time. It extracts selectable text from PDFs; scanned/image-only PDFs require OCR, which is not included.

## Table of contents

- [Features](#features)
- [Technology stack](#technology-stack)
- [How it works](#how-it-works)
- [Architecture](#architecture)
- [Repository structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Installation and setup](#installation-and-setup)
- [Run the application](#run-the-application)
- [Try the application](#try-the-application)
- [API reference](#api-reference)
- [n8n integration](#n8n-integration)
- [Run tests](#run-tests)
- [Configuration reference](#configuration-reference)
- [Troubleshooting](#troubleshooting)
- [Known limitations and security considerations](#known-limitations-and-security-considerations)
- [Possible enhancements](#possible-enhancements)

## Features

- Upload PDF and UTF-8 TXT documents.
- Extract text from supported documents.
- Split extracted text into overlapping chunks while retaining PDF page metadata.
- Generate embeddings with `sentence-transformers/all-MiniLM-L6-v2`.
- Store and search document vectors using persistent ChromaDB.
- Retrieve relevant passages for a user's question.
- Generate answers with a locally running Ollama model.
- Return source excerpts, page numbers, retrieval distances, and an execution trace.
- Return a fallback response when retrieved passages do not meet the configured relevance threshold.
- Persist document metadata and chat history in SQLite.
- View API documentation through FastAPI Swagger UI.
- Expose a webhook endpoint and an importable n8n workflow.
- Delete a document and its associated vector records.

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, Vite, JavaScript, CSS |
| Backend | Python, FastAPI, Pydantic |
| LLM | Ollama (local model; default model: `llama3.2:3b`) |
| Embeddings | Sentence Transformers, `all-MiniLM-L6-v2` |
| Vector database | ChromaDB |
| Relational persistence | SQLite |
| Document processing | pypdf, Python text processing |
| Automation integration | n8n webhook |
| Testing | pytest, FastAPI TestClient, HTTPX |

## How it works

1. The user uploads a PDF or TXT file through the React interface.
2. FastAPI validates the file type and configured maximum size.
3. The document loader extracts text. PDF page numbers are retained where available.
4. The extracted text is divided into chunks using the configured chunk size and overlap.
5. ChromaDB generates embeddings through the configured Sentence Transformers embedding model and stores the chunks.
6. The document metadata is saved in SQLite.
7. The user submits a question.
8. The Python agent validates the question and calls the document Q&A tool.
9. The tool retrieves the top matching chunks from ChromaDB and filters them using the configured distance threshold.
10. Relevant passages are sent to Ollama with instructions to answer from the supplied document excerpts only.
11. The API returns the answer, grounding indicator, source excerpts, trace, chat ID, and document ID. The conversation messages are saved in SQLite.

If no retrieved passage passes the configured threshold, the application returns the configured fallback answer instead of asking the LLM to answer without retrieved evidence.

## Architecture

```mermaid
flowchart TD
    A[React + Vite frontend] -->|Upload / Ask| B[FastAPI backend]
    B --> C[Document loader]
    C --> D[Text extraction and chunking]
    D --> E[Sentence Transformers embeddings]
    E --> F[(ChromaDB)]
    B --> G[(SQLite metadata and chat history)]
    A -->|Question| B
    B --> H[Python single-tool agent]
    H --> I[Document Q&A tool]
    I -->|Semantic retrieval| F
    I -->|Relevant passages| J[Ollama local LLM]
    J --> H
    H --> B
    B -->|Answer, sources and trace| A
    K[n8n workflow] -->|Webhook request| B
```

## Repository structure

```text
DocuMind_FullStack/
├── backend/
│   ├── app/
│   │   ├── agent.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── document_loader.py
│   │   ├── llm.py
│   │   ├── main.py
│   │   ├── schemas.py
│   │   └── vector_store.py
│   ├── sample/
│   │   └── demo_document.txt
│   ├── tests/
│   │   ├── test_api_contract.py
│   │   └── test_document_loader.py
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
├── n8n/
│   ├── documind_webhook_workflow.json
│   └── README.md
├── sample/
│   └── demo_document.txt
├── DEMO_TALK_TRACK.md
└── README.md
```

Generated folders and local files such as `.venv/`, `node_modules/`, `.env`, `backend/data/`, and Python cache files should not be committed.

## Prerequisites

Install the following before starting:

- Python 3.10 or 3.11 (Python 3.11 is recommended).
- Node.js 18 or later and npm.
- Git.
- Ollama installed and running.
- A model downloaded in Ollama. The default configured model is `llama3.2:3b`.

### Install and prepare Ollama

Download and install Ollama from [https://ollama.com/](https://ollama.com/).

Open a terminal and run:

```bash
ollama pull llama3.2:3b
```

Make sure the Ollama service is running. Its default local API address is:

```text
http://localhost:11434
```

You can check the installed model with:

```bash
ollama list
```

If you choose another Ollama model, update `OLLAMA_MODEL` in the backend environment file to match the model name installed on your machine.

## Installation and setup

### 1. Clone the repository

```bash
git clone https://github.com/<your-github-username>/<your-repository-name>.git
cd <your-repository-name>
```

Replace the placeholders with the GitHub username and repository name you create.

### 2. Set up the backend

Open a terminal in the repository root.

**Windows PowerShell:**

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks virtual-environment activation, run the following in that terminal and try activation again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

**macOS / Linux:**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Open `backend/.env` and configure the local Ollama settings. A typical configuration is:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b

EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

CHROMA_DIR=./data/chroma
COLLECTION_NAME=documind
DATABASE_PATH=./data/documind.sqlite3

MAX_FILE_MB=20
TOP_K=5
MAX_DISTANCE=0.70
CHUNK_SIZE=900
CHUNK_OVERLAP=150

CORS_ORIGINS=http://localhost:5173
```

Save the file. Do not commit `.env` or API keys, passwords, or other credentials.

### 3. Set up the frontend

Open a **second terminal** at the repository root.

**Windows PowerShell:**

```powershell
cd frontend
npm install
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cd frontend
npm install
cp .env.example .env
```

The frontend environment file should contain:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

This points the React application to the local FastAPI backend.

## Run the application

You need three services/terminals: Ollama, the backend, and the frontend.

### Terminal 1 — Ollama

Make sure Ollama is running and the configured model is available:

```bash
ollama list
```

### Terminal 2 — FastAPI backend

From the repository root:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

For macOS/Linux, activate with:

```bash
source .venv/bin/activate
```

Backend URLs:

- API root: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- Health check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
- Interactive Swagger documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

On first startup, Sentence Transformers may download the embedding model. Allow the download to complete.

### Terminal 3 — React frontend

From the repository root:

```powershell
cd frontend
npm run dev
```

Open the local URL printed by Vite, normally:

[http://localhost:5173](http://localhost:5173)

To create a production frontend build:

```bash
npm run build
```

## Try the application

1. Start Ollama, the backend, and the frontend.
2. Open the frontend in your browser.
3. Upload the included `sample/demo_document.txt`, or upload your own selectable-text PDF or UTF-8 TXT file.
4. Wait for the upload and indexing operation to complete.
5. Ask a question whose answer is present in the uploaded document.
6. Inspect the generated answer, source excerpts, page information, and retrieval trace.
7. Ask a question that is not answered in the document to observe the fallback behavior.
8. Delete the document and confirm that its document metadata and vector records are removed.

Suggested demonstration question for the supplied sample document:

```text
What are the two major phases of RAG?
```

## API reference

The backend exposes the following routes.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Returns API name, version, and documentation path |
| GET | `/health` | Returns service and vector-store health information |
| GET | `/documents` | Lists document metadata |
| POST | `/documents/upload` | Uploads and indexes a PDF or TXT file |
| GET | `/documents/{document_id}` | Retrieves document metadata |
| GET | `/documents/{document_id}/status` | Retrieves document status and chunk count |
| POST | `/documents/{document_id}/process` | Returns the current processing status |
| POST | `/ask` | Asks a question about an indexed document |
| GET | `/chat/{chat_id}/history` | Retrieves saved chat messages |
| DELETE | `/documents/{document_id}` | Deletes document metadata and vectors |
| POST | `/webhooks/n8n` | Accepts an n8n-compatible question payload |

A legacy `POST /upload` alias is also retained for document upload.

### Example: ask a question

Request:

```http
POST /ask
Content-Type: application/json
```

```json
{
  "question": "What are the two major phases of RAG?",
  "document_id": null,
  "chat_id": null
}
```

The `document_id` can be omitted or set to `null` to use the active document. The `chat_id` can be omitted or set to `null` to start a new chat.

The response includes:

- `answer` — generated answer or fallback response.
- `grounded` — whether relevant retrieved passages were supplied to the LLM.
- `sources` — retrieved source chunk IDs, page numbers, excerpts, and distances.
- `trace` — high-level processing steps.
- `chat_id` — conversation identifier.
- `document_id` — document identifier.

For complete request and response schemas, use the interactive API documentation at `/docs`.

## n8n integration

An importable webhook workflow is provided at:

```text
n8n/documind_webhook_workflow.json
```

To use it:

1. Open your n8n instance.
2. Import the workflow JSON.
3. Keep the FastAPI backend running.
4. Check the HTTP Request node URL. The included workflow uses `http://host.docker.internal:8000/webhooks/n8n`, which is commonly used when n8n runs in Docker and the backend runs on the host.
5. If n8n is not running in Docker, replace that URL with a backend hostname or IP address reachable from n8n.
6. Save and activate the workflow as required by your n8n setup.
7. Send a POST request to the workflow's test or production webhook URL with a JSON body such as:

```json
{
  "question": "What are the two major phases of RAG?"
}
```

The workflow forwards the question to DocuMind and returns the API response.

The repository also documents optional Telegram and Slack trigger/message-delivery branches. Those integrations require you to configure your own n8n credentials, bot tokens, OAuth permissions, and event subscriptions. Credentials are not included in the repository.

## Run tests

Activate the backend virtual environment, move into `backend/`, and run:

```bash
pytest -q
```

The test suite includes document-loader tests and an API contract test. The API test starts the application and may trigger the initial embedding-model download.

## Configuration reference

| Variable | Purpose | Default |
|---|---|---|
| `LLM_PROVIDER` | LLM provider; this implementation supports `ollama` | `ollama` |
| `OLLAMA_BASE_URL` | Ollama API base URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Installed Ollama model name | `llama3.2:3b` |
| `EMBEDDING_MODEL` | Sentence Transformers embedding model | `sentence-transformers/all-MiniLM-L6-v2` |
| `CHROMA_DIR` | Persistent ChromaDB directory | `backend/data/chroma` |
| `COLLECTION_NAME` | ChromaDB collection name | `documind` |
| `DATABASE_PATH` | SQLite database file path | `backend/data/documind.sqlite3` |
| `MAX_FILE_MB` | Maximum accepted upload size in MB | `20` |
| `TOP_K` | Maximum number of candidate chunks retrieved | `5` |
| `MAX_DISTANCE` | Maximum accepted ChromaDB distance | `0.70` |
| `CHUNK_SIZE` | Preferred chunk size in characters | `900` |
| `CHUNK_OVERLAP` | Overlap between consecutive chunks | `150` |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | `http://localhost:5173` |
| `VITE_API_BASE_URL` | Backend base URL used by the frontend | `http://127.0.0.1:8000` |

The distance threshold is a configurable heuristic. Its meaning and useful value depend on the embedding model, vector distance metric, and document content.

## Troubleshooting

**1. The frontend cannot connect to the backend**

- Confirm that FastAPI is running on port `8000`.
- Check `frontend/.env` and verify `VITE_API_BASE_URL`.
- Check `CORS_ORIGINS` in `backend/.env`.
- Restart the Vite development server after changing frontend environment variables.

**2. Ollama connection or model error**

- Confirm that Ollama is installed and running.
- Run `ollama list` and verify that the configured model is installed.
- Check `OLLAMA_BASE_URL` and `OLLAMA_MODEL` in `backend/.env`.
- Ensure `LLM_PROVIDER=ollama`.

**3. Embedding model download is taking time**

The embedding model may be downloaded the first time the backend initializes ChromaDB. Ensure internet access is available for the initial download and wait for it to finish.

**4. The application cannot find an answer**

- Confirm that the uploaded document contains the requested information.
- Try a more specific question using terminology from the document.
- Review the returned sources and retrieval trace.
- The configured `MAX_DISTANCE` threshold may reject candidate chunks; changing it should be treated as an experiment and tested against relevant and irrelevant questions.

**5. PDF upload returns no readable text**

This version extracts selectable PDF text. Scanned PDFs and image-only pages require an OCR step, which is not included.

**6. Port already in use**

Stop the other process using the port or configure a different port, then update the frontend API URL and CORS settings accordingly.

## Known limitations and security considerations

- The current vector-store implementation replaces the existing indexed document when a new document is uploaded. Treat the application as a single-active-document demonstration.
- Scanned/image-only PDF OCR is not implemented.
- The `/documents/upload` route checks file extension and file size, but this project is not a production-grade secure upload service.
- The application does not implement user authentication, authorization, or multi-tenant data isolation.
- Local SQLite and ChromaDB persistence are intended for development and demonstration, not a multi-instance production deployment.
- The retrieval distance threshold is heuristic and does not guarantee answer correctness or eliminate hallucinations.
- The n8n webhook endpoint should not be exposed publicly without appropriate authentication and network controls.
- Before production use, add authentication, authorization, tenant isolation, rate limiting, robust upload validation and malware scanning, secure secret management, data-retention controls, backups, monitoring, and operational logging.
- Keep `.env` files, credentials, local databases, vector-store data, virtual environments, and dependency folders out of Git.

## Possible enhancements

- Add OCR support for scanned PDFs.
- Support multiple documents and document collections.
- Add authentication and per-user document isolation.
- Add streaming responses and richer conversation management.
- Add configurable retrieval evaluation and reranking.
- Add stronger automated tests for API, retrieval quality, and error handling.
- Add deployment configuration, monitoring, and production security controls.

## Learning outcomes

By exploring this project, students can practise:

- Building a full-stack application with React and FastAPI.
- Designing REST APIs and validating requests with Pydantic.
- Extracting and preprocessing PDF and text documents.
- Understanding chunking, embeddings, semantic search, and vector databases.
- Implementing a retrieval-augmented generation (RAG) workflow.
- Connecting a Python agent/tool to a local LLM.
- Persisting application metadata and chat history with SQLite.
- Integrating an API with n8n webhooks.
- Writing tests and documenting a software project.

## License

No license is currently specified. If you intend students or other developers to reuse, modify, or redistribute this project, add an appropriate open-source license file before publishing.
