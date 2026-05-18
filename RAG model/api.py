# api.py - FastAPI application, middleware, lifespan, and all route endpoints

import os
import json
import time
from datetime import datetime
from contextlib import asynccontextmanager
from typing import Dict, List

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

from config import (
    METADATA_FILE,
    FAISS_INDEX_FILE,
    SIMILARITY_THRESHOLD,
    CACHE_SIZE,
    ENABLE_CACHING,
    CACHE_PERSIST_FILE,
    SEMANTIC_CACHE_THRESHOLD,
)
from models import (
    QueryRequest,
    QueryResponse,
    DetailedQueryResponse,
    HealthResponse,
    BulkQueryRequest,
    BulkQueryResponse,
)
from cache import query_cache
from pipeline import RetrievalSystem

# =========================
# FASTAPI APPLICATION
# =========================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("\n" + "="*60)
    print("Starting FastAPI RAG Retrieval System")
    print("="*60)

    # Initialize the system
    system = RetrievalSystem()
    app.state.system = system

    # Load stats
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        app.state.chunks = sum(1 for m in metadata if m.get('text_type') == 'chunk')
        app.state.questions = sum(1 for m in metadata if m.get('text_type') == 'question')
    else:
        app.state.chunks = 0
        app.state.questions = 0

    print(f"\n✅ System initialized with {app.state.chunks} chunks, {app.state.questions} questions")
    print(f"✅ Persistent Semantic Cache: {query_cache.size()}/{CACHE_SIZE} queries loaded from disk")
    print(f"✅ Cache file: {CACHE_PERSIST_FILE}")
    print(f"✅ Similarity threshold: {SEMANTIC_CACHE_THRESHOLD * 100}%")
    print("✅ API ready for requests\n")

    yield

    # Shutdown
    print("\n🛑 Shutting down API...")
    print(f"💾 Cache saved to disk ({query_cache.size()} entries)")


# Create FastAPI app
app = FastAPI(
    title="RAG Retrieval System API",
    description="Production-ready RAG system with multilingual query expansion, hybrid retrieval, and LLM answer generation",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# API ENDPOINTS
# =========================

@app.get("/", response_model=Dict)
async def root():
    return {
        "name": "RAG Retrieval System API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": [
            "/health",
            "/query",
            "/query/detailed",
            "/query/bulk",
            "/cache/stats",
            "/cache/clear"
        ]
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    cache_stats = query_cache.get_stats()
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        index_stats={
            "chunks": app.state.chunks,
            "question_vectors": app.state.questions,
            "total_vectors": app.state.chunks + app.state.questions,
            "faiss_index_size_bytes": os.path.getsize(FAISS_INDEX_FILE) if os.path.exists(FAISS_INDEX_FILE) else 0,
            "metadata_size_bytes": os.path.getsize(METADATA_FILE) if os.path.exists(METADATA_FILE) else 0
        },
        cache_stats={
            "enabled": ENABLE_CACHING,
            "size": cache_stats["size"],
            "max_size": cache_stats["max_size"],
            "threshold": cache_stats["threshold"],
            "persist_file": cache_stats["persist_file"],
            "disk_exists": cache_stats["disk_exists"]
        }
    )

@app.post("/query", response_model=QueryResponse)
async def query_endpoint(request: QueryRequest):
    start_time = time.time()
    system = app.state.system

    # Check semantic cache FIRST
    if ENABLE_CACHING:
        cached_answer, similarity = query_cache.get(request.query)
        if cached_answer:
            processing_time = time.time() - start_time
            return QueryResponse(
                success=True,
                answer=cached_answer,
                from_cache=True,
                cache_similarity=similarity,
                processing_time=processing_time,
                timestamp=datetime.now().isoformat()
            )

    # Process query
    try:
        results = system.process_query(request.query, verbose=request.verbose)

        processing_time = time.time() - start_time

        if ENABLE_CACHING and results['has_answer']:
            query_cache.set(request.query, results['answer'])

        return QueryResponse(
            success=results['has_answer'],
            answer=results['answer'],
            from_cache=False,
            processing_time=processing_time,
            timestamp=datetime.now().isoformat()
        )

    except Exception as e:
        processing_time = time.time() - start_time
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/query/detailed", response_model=DetailedQueryResponse)
async def detailed_query_endpoint(request: QueryRequest):
    start_time = time.time()
    system = app.state.system

    try:
        # Check cache first
        cached_answer, similarity = query_cache.get(request.query) if ENABLE_CACHING else (None, 0)

        if cached_answer:
            processing_time = time.time() - start_time
            return DetailedQueryResponse(
                success=True,
                answer=cached_answer,
                from_cache=True,
                cache_similarity=similarity,
                processing_time=processing_time,
                timestamp=datetime.now().isoformat(),
                retrieval_details={"cached": True, "similarity": similarity}
            )

        results = system.process_query(request.query, verbose=True)

        processing_time = time.time() - start_time

        if ENABLE_CACHING and results['has_answer']:
            query_cache.set(request.query, results['answer'])

        return DetailedQueryResponse(
            success=results['has_answer'],
            answer=results['answer'],
            from_cache=False,
            processing_time=processing_time,
            timestamp=datetime.now().isoformat(),
            retrieval_details=results.get('retrieval_summary', {})
        )

    except Exception as e:
        processing_time = time.time() - start_time
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/query/bulk", response_model=BulkQueryResponse)
async def bulk_query_endpoint(request: BulkQueryRequest):
    start_time = time.time()
    system = app.state.system

    results = []
    for query in request.queries[:10]:
        query_start = time.time()

        if ENABLE_CACHING:
            cached_answer, similarity = query_cache.get(query)
            if cached_answer:
                results.append(QueryResponse(
                    success=True,
                    answer=cached_answer,
                    from_cache=True,
                    cache_similarity=similarity,
                    processing_time=time.time() - query_start,
                    timestamp=datetime.now().isoformat()
                ))
                continue

        try:
            res = system.process_query(query, verbose=False)
            processing_time = time.time() - query_start

            if ENABLE_CACHING and res['has_answer']:
                query_cache.set(query, res['answer'])

            results.append(QueryResponse(
                success=res['has_answer'],
                answer=res['answer'],
                from_cache=False,
                processing_time=processing_time,
                timestamp=datetime.now().isoformat()
            ))
        except Exception as e:
            results.append(QueryResponse(
                success=False,
                answer=f"Error: {str(e)}",
                from_cache=False,
                processing_time=time.time() - query_start,
                timestamp=datetime.now().isoformat()
            ))

    total_time = time.time() - start_time

    return BulkQueryResponse(
        results=results,
        total_time=total_time
    )

@app.get("/cache/stats")
async def cache_stats():
    stats = query_cache.get_stats()
    return {
        "enabled": ENABLE_CACHING,
        "type": "Persistent Semantic Cache",
        "size": stats["size"],
        "max_size": stats["max_size"],
        "similarity_threshold": stats["threshold"],
        "persist_file": stats["persist_file"],
        "disk_exists": stats["disk_exists"],
        "cached_queries_hashes": query_cache.keys()[-10:] if stats["size"] > 0 else []
    }

@app.post("/cache/clear")
async def clear_cache():
    query_cache.clear()
    return {"status": "success", "message": "Cache cleared and persistence file deleted", "cache_size": 0}

@app.get("/index/stats")
async def index_stats():
    return {
        "chunks": app.state.chunks,
        "question_vectors": app.state.questions,
        "total_vectors": app.state.chunks + app.state.questions,
        "faiss_index_file": FAISS_INDEX_FILE,
        "metadata_file": METADATA_FILE,
        "similarity_method": "COSINE",
        "threshold": SIMILARITY_THRESHOLD
    }
