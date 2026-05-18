# main.py - Entry point: run this file to start the server
#
# Usage:
#   python main.py
#
# The API will be available at:
#   http://127.0.0.1:5000
#   http://127.0.0.1:5000/docs   (Swagger UI)
#   http://127.0.0.1:5000/redoc  (ReDoc)

import os
import json
import warnings
import uvicorn

warnings.filterwarnings('ignore')

from config import (
    FAISS_INDEX_FILE,
    METADATA_FILE,
    CACHE_PERSIST_FILE,
    CACHE_SIZE,
    SEMANTIC_CACHE_THRESHOLD,
)
from cache import query_cache
from api import app  # noqa: F401 — registers all routes via import

# =========================
# MAIN
# =========================
if __name__ == "__main__":
    print("="*60)
    print("RAG RETRIEVAL API (PRODUCTION READY WITH PERSISTENT CACHE)")
    print("="*60)

    # Check if RAG system exists
    if not os.path.exists(FAISS_INDEX_FILE) or not os.path.exists(METADATA_FILE):
        print("\n[ERROR] No existing RAG system found!")
        print("Please run your document processing script first to build the index.")
        print("\nPaths checked:")
        print(f"  - {FAISS_INDEX_FILE}")
        print(f"  - {METADATA_FILE}")
        exit(1)

    print("\n✅ RAG system files found!")

    # Show metadata statistics
    with open(METADATA_FILE, 'r', encoding='utf-8') as f:
        metadata = json.load(f)
    chunks = sum(1 for m in metadata if m.get('text_type') == 'chunk')
    questions = sum(1 for m in metadata if m.get('text_type') == 'question')
    print(f"\n📊 Index Statistics:")
    print(f"   - Document chunks: {chunks}")
    print(f"   - Question vectors: {questions}")
    print(f"   - Total FAISS vectors: {len(metadata)}")

    print(f"\n🔁 Persistent Semantic Cache:")
    print(f"   - Cache file: {CACHE_PERSIST_FILE}")
    print(f"   - Max size: {CACHE_SIZE} queries")
    print(f"   - Similarity threshold: {SEMANTIC_CACHE_THRESHOLD * 100}%")
    print(f"   - Cache persists across server restarts")

    print("\n🚀 Starting FastAPI server...")
    print("   API will be available at: http://127.0.0.1:5000")
    print("   API Documentation: http://127.0.0.1:5000/docs")
    print("   Interactive API: http://127.0.0.1:5000/redoc")
    print("\n" + "="*60)

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=5000,
        log_level="info",
        reload=False
    )
