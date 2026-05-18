# models.py - Pydantic models for the API

from typing import List, Dict, Optional
from pydantic import BaseModel, Field

# =========================
# PYDANTIC MODELS FOR API
# =========================

class QueryRequest(BaseModel):
    query: str = Field(..., description="The user's question", min_length=1, max_length=1000)
    verbose: bool = Field(False, description="Return detailed retrieval information")
    session_id: Optional[str] = Field(None, description="Optional session ID for tracking")

class QueryResponse(BaseModel):
    success: bool
    answer: str
    from_cache: bool = False
    cache_similarity: Optional[float] = None
    processing_time: float
    timestamp: str

class DetailedQueryResponse(QueryResponse):
    retrieval_details: Optional[Dict] = None

class HealthResponse(BaseModel):
    status: str
    version: str
    index_stats: Dict
    cache_stats: Dict

class BulkQueryRequest(BaseModel):
    queries: List[str] = Field(..., description="List of questions to process", max_items=10)

class BulkQueryResponse(BaseModel):
    results: List[QueryResponse]
    total_time: float
