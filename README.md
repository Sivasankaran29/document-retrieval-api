# Document Retrieval API (Flask + ChromaDB)

REST API for ingesting machine-manual documents and retrieving the most relevant text chunks with semantic search. A building block for RAG pipelines over industrial documentation.

## Pipeline
`Upload` → `Text extraction (PyMuPDF)` → `Chunking` → `Embeddings (multilingual-e5-base)` → `ChromaDB` → `Similarity search`

## Endpoints
| Method | Route | Purpose |
|---|---|---|
| POST | `/upload` | Upload a PDF/text file with a `machine_type`; extract, chunk, embed and store it |
| PATCH | `/append` | Add content to an existing document |
| DELETE | `/delete` | Remove a document and its vectors |
| GET | `/retrieve` | Return the top-k most similar chunks for a query |

## Stack
Python · Flask · SQLAlchemy (SQLite metadata) · ChromaDB · sentence-transformers (`intfloat/multilingual-e5-base`, with `query:`/`passage:` prefixes) · PyMuPDF

## Run
```bash
pip install flask flask-sqlalchemy chromadb sentence-transformers pymupdf
chroma run --port 8000     # vector store
python app.py
```
