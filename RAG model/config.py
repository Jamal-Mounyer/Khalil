# config.py - Configuration constants

# =========================
# CONFIGURATION
# =========================
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3:8b"
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"

# RAG files
FAISS_INDEX_FILE = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\Indexrag_faiss.index"
METADATA_FILE = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\Indexrag_metadata.json"
BM25_INDEX_FILE = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\Indexbm25_index.pkl"
BM25_HASH_FILE = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\Index\bm25_hash.txt"  # Track metadata changes

# Safety settings
SIMILARITY_THRESHOLD = 0.6
LOW_TEMPERATURE = 0.0

# Cache settings
CACHE_SIZE = 1000
ENABLE_CACHING = True
CACHE_PERSIST_FILE = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\cache_data.pkl"  # File to save cache
SEMANTIC_CACHE_THRESHOLD = 0.85  # 85% similarity threshold for semantic cache
