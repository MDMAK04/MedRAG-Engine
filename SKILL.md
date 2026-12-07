---
name: medrag-engine
description: Set up, run, test, and maintain MedRAG-Engine, a local-first medical document RAG application with a FastAPI backend, Next.js frontend, Qdrant vector search, and Ollama models.
---

# MedRAG-Engine Agent Skill

Use this skill when working in the MedRAG-Engine repository: inspect or modify its backend, frontend, document-ingestion and retrieval pipeline, tests, or local development setup. Preserve the local-first data flow and do not present generated answers as clinical advice.

## Tools the agent needs

- **Terminal/shell:** create Python environments, install dependencies, run Qdrant and Ollama, start services, and run tests/builds.
- **File system/repository access:** inspect and edit source, configuration, and tests; never commit secrets or generated local data.
- **Browser or HTTP client (optional):** verify the frontend at `http://localhost:3000` and API docs/health at `http://localhost:8000/docs`.
- **Docker:** run the Qdrant vector database. **Ollama:** download and serve local text/vision models.

## Prerequisites and dependencies

- Python 3.11 and pip; install backend dependencies from `requirements.txt` (includes FastAPI/Uvicorn, Qdrant client, sentence-transformers, PyMuPDF, OCR/image and test packages).
- Node.js 18+ and npm; frontend dependencies are defined in `frontend/package.json` (Next.js, React, TypeScript, Tailwind CSS).
- Docker, for Qdrant; Ollama, for local language and vision inference.
- Models: `qwen2.5:7b` for text and `llava:7b` for vision. The embedding model defaults to `sentence-transformers/all-MiniLM-L6-v2` and is downloaded by the embedding library as needed.
- Optional Groq API key only for the evaluation script; that script sends evaluation questions and retrieved context to an external judge. Do not use it with confidential documents.

## Set up and run locally

From the repository root:

1. Start Qdrant:
   ```bash
   docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
   ```
2. Start Ollama and pull required models:
   ```bash
   ollama pull qwen2.5:7b
   ollama pull llava:7b
   ```
3. Create and activate a virtual environment, then install Python dependencies:
   ```bash
   python -m venv venv
   # macOS/Linux
   source venv/bin/activate
   # Windows PowerShell: .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` if configuration needs to change. Defaults include `QDRANT_URL=http://localhost:6333`, `COLLECTION_NAME=medical_articles`, and `OLLAMA_MODEL=qwen2.5:7b`. Keep credentials out of version control.
5. Run the API:
   ```bash
   python -m uvicorn backend.main:app --reload --port 8000
   ```
6. In another terminal, install and start the frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Open `http://localhost:3000`; the FastAPI documentation is at `http://localhost:8000/docs`.

## Validation

- Backend/unit tests: `pytest -v` from the repository root.
- Frontend production build: `cd frontend && npm run build`.
- Frontend lint: `cd frontend && npm run lint`.
- Optional RAG evaluation: `python -m tests.run_evaluation` (requires external Groq access and a configured key).

Before changes, inspect the relevant code and tests. Keep API/backend and frontend changes consistent, run the narrowest applicable tests and build, and report any services or credentials required but unavailable. Do not run `terraform apply` or modify cloud infrastructure unless explicitly authorized; it can provision billable AWS resources. Treat outputs as research assistance, not diagnosis or treatment guidance.
