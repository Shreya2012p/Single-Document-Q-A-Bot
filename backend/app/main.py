
from pathlib import Path
from uuid import uuid4

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Request
)
from fastapi.middleware.cors import CORSMiddleware

from app import config, database
from app.document_loader import load_document, chunk_pages
from app.vector_store import VectorStore
from app.agent import SingleToolAgent
from app.schemas import AskRequest, AskResponse


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

app = FastAPI(
    title="DocuMind - Single Document Q&A",
    version="2.0.0",
    description=(
        "React + FastAPI + ChromaDB + "
        "Ollama Llama + Python agent"
    )
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"]
)


# --------------------------------------------------
# GLOBAL OBJECTS
# --------------------------------------------------

store = None
agent = None


# --------------------------------------------------
# APPLICATION STARTUP
# --------------------------------------------------

@app.on_event("startup")
def startup():

    global store, agent

    Path(config.CHROMA_DIR).mkdir(
        parents=True,
        exist_ok=True
    )

    database.init_db()

    store = VectorStore()

    agent = SingleToolAgent(store)


# --------------------------------------------------
# ROOT ENDPOINT
# --------------------------------------------------

@app.get("/")
def root():

    return {
        "name": "DocuMind API",
        "version": "2.0.0",
        "docs": "/docs",
        "llm_provider": config.LLM_PROVIDER,
        "llm_model": config.OLLAMA_MODEL
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():

    docs = database.list_documents()

    return {
        "status": "ok",
        "vector_count": store.count() if store else 0,
        "active_document": docs[0] if docs else None,
        "llm_provider": config.LLM_PROVIDER,
        "llm_model": config.OLLAMA_MODEL,
        "ollama_url": config.OLLAMA_BASE_URL,
        "max_file_mb": config.MAX_FILE_MB
    }


# --------------------------------------------------
# LIST ALL DOCUMENTS
# --------------------------------------------------

@app.get("/documents")
def documents():

    return {
        "documents": database.list_documents()
    }


# --------------------------------------------------
# UPLOAD DOCUMENT
# --------------------------------------------------

@app.post("/documents/upload")
@app.post("/upload", include_in_schema=False)
async def upload_document(file: UploadFile = File(...)):

    filename = Path(file.filename or "document").name

    # Validate file extension
    if Path(filename).suffix.lower() not in {".pdf", ".txt"}:

        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported."
        )

    # Read uploaded file
    data = await file.read()

    if not data:

        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    # Validate file size
    if len(data) > config.MAX_FILE_MB * 1024 * 1024:

        raise HTTPException(
            status_code=413,
            detail=f"File exceeds {config.MAX_FILE_MB} MB."
        )

    try:

        # Extract document content
        pages = load_document(filename, data)

        # Split content into chunks
        chunks = chunk_pages(
            pages,
            config.CHUNK_SIZE,
            config.CHUNK_OVERLAP
        )

        if not chunks:

            raise HTTPException(
                status_code=400,
                detail="No readable text found in the document."
            )

        # Generate embeddings and store vectors
        doc_id = store.replace_document(filename, chunks)

        # Save document metadata
        database.save_document(
            doc_id,
            filename,
            len(chunks),
            len(data)
        )

        return {
            "message": (
                "Document extracted, chunked, "
                "embedded and indexed."
            ),
            "document_id": doc_id,
            "filename": filename,
            "chunks": len(chunks),
            "status": "ready",
            "size_bytes": len(data)
        }

    except HTTPException:
        raise

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {e}"
        )


# --------------------------------------------------
# GET DOCUMENT DETAILS
# --------------------------------------------------

@app.get("/documents/{document_id}")
def get_document(document_id: str):

    document = database.get_document(document_id)

    if not document:

        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return document


# --------------------------------------------------
# DOCUMENT STATUS
# --------------------------------------------------

@app.get("/documents/{document_id}/status")
def document_status(document_id: str):

    document = database.get_document(document_id)

    if not document:

        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return {
        "document_id": document_id,
        "status": document["status"],
        "chunks": document["chunks"]
    }


# --------------------------------------------------
# PROCESS DOCUMENT
# --------------------------------------------------

@app.post("/documents/{document_id}/process")
def process_document(document_id: str):

    document = database.get_document(document_id)

    if not document:

        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return {
        "document_id": document_id,
        "status": document["status"],
        "chunks": document["chunks"],
        "message": "Processing is synchronous during upload."
    }


# --------------------------------------------------
# ASK QUESTIONS - RAG PIPELINE
# --------------------------------------------------

@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):

    docs = database.list_documents()

    doc_id = req.document_id or (
        docs[0]["document_id"] if docs else None
    )

    if not doc_id or not database.get_document(doc_id):

        raise HTTPException(
            status_code=400,
            detail="Upload a document before asking questions."
        )

    if not req.question or not req.question.strip():

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    chat_id = req.chat_id or str(uuid4())

    try:

        # Run document retrieval and LLM generation
        result = agent.run(req.question, doc_id)

        # Save user question
        database.save_message(
            chat_id,
            doc_id,
            "user",
            req.question
        )

        # Save assistant answer
        database.save_message(
            chat_id,
            doc_id,
            "assistant",
            result["answer"],
            result["sources"]
        )

        return {
            **result,
            "chat_id": chat_id,
            "document_id": doc_id
        }

    except RuntimeError as e:

        raise HTTPException(
            status_code=503,
            detail=str(e)
        )

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


# --------------------------------------------------
# CHAT HISTORY
# --------------------------------------------------

@app.get("/chat/{chat_id}/history")
def chat_history(chat_id: str):

    return {
        "chat_id": chat_id,
        "messages": database.get_history(chat_id)
    }


# --------------------------------------------------
# DELETE DOCUMENT
# --------------------------------------------------

@app.delete("/documents/{document_id}")
def delete_document(document_id: str):

    if not database.get_document(document_id):

        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    removed = store.delete_document(document_id)

    database.delete_document(document_id)

    return {
        "message": "Document and vectors deleted.",
        "document_id": document_id,
        "vectors_deleted": removed
    }


# --------------------------------------------------
# N8N WEBHOOK INTEGRATION
# --------------------------------------------------

@app.post("/webhooks/n8n")
async def n8n_webhook(request: Request):

    try:

        payload = await request.json()

    except (ValueError, UnicodeDecodeError):

        raise HTTPException(
            status_code=400,
            detail="Invalid or empty JSON request body."
        )

    if not isinstance(payload, dict):

        raise HTTPException(
            status_code=400,
            detail="Expected a JSON object."
        )

    question = payload.get("question")

    if not isinstance(question, str) or not question.strip():

        raise HTTPException(
            status_code=400,
            detail="A non-empty question is required."
        )

    return ask(
        AskRequest(
            question=question,
            document_id=payload.get("document_id"),
            chat_id=payload.get("chat_id")
        )
    )
