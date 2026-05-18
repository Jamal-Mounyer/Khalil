# cache.py - Persistent Semantic Cache

import os
import pickle
import hashlib
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from config import (
    EMBEDDING_MODEL_NAME,
    CACHE_SIZE,
    SEMANTIC_CACHE_THRESHOLD,
    CACHE_PERSIST_FILE,
)

# =========================
# PERSISTENT SEMANTIC CACHE IMPLEMENTATION
# =========================

class PersistentSemanticCache:
    def __init__(self, max_size=100, similarity_threshold=0.85, persist_file="cache_data.pkl"):
        self.cache = {}  # store: query_hash -> (query_text, answer, query_vector)
        self.max_size = max_size
        self.access_order = []
        self.similarity_threshold = similarity_threshold
        self.encoder = None
        self.persist_file = persist_file
        self._load_from_disk()

    def _get_encoder(self):
        """Lazy initialization of encoder"""
        if self.encoder is None:
            self.encoder = SentenceTransformer(EMBEDDING_MODEL_NAME)
        return self.encoder

    def _get_query_vector(self, query: str):
        """Get vector representation of query"""
        encoder = self._get_encoder()
        query_vector = encoder.encode([query], convert_to_numpy=True)
        faiss.normalize_L2(query_vector)
        return query_vector[0]

    def _compute_similarity(self, vec1, vec2):
        """Compute cosine similarity between two vectors"""
        return np.dot(vec1, vec2)

    def _save_to_disk(self):
        """Save cache to disk"""
        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.persist_file) if os.path.dirname(self.persist_file) else '.', exist_ok=True)

            # Save only what we need (vectors are stored but encoder can't be pickled)
            save_data = {
                'cache': {},
                'access_order': self.access_order,
                'max_size': self.max_size,
                'threshold': self.similarity_threshold
            }

            for k, (query, answer, vector) in self.cache.items():
                # Store vector as numpy array (pickle can handle it)
                save_data['cache'][k] = (query, answer, vector)

            with open(self.persist_file, 'wb') as f:
                pickle.dump(save_data, f)
            print(f"[Cache] Saved to disk: {len(self.cache)} entries")
        except Exception as e:
            print(f"Warning: Could not save cache to disk: {e}")

    def _load_from_disk(self):
        """Load cache from disk"""
        try:
            if os.path.exists(self.persist_file):
                with open(self.persist_file, 'rb') as f:
                    save_data = pickle.load(f)

                self.cache = save_data['cache']
                self.access_order = save_data['access_order']
                self.max_size = save_data['max_size']
                self.similarity_threshold = save_data['threshold']

                print(f"[Cache] Loaded {len(self.cache)} cached queries from disk")
            else:
                print(f"[Cache] No existing cache file found. Starting fresh.")
        except Exception as e:
            print(f"Warning: Could not load cache from disk: {e}")
            self.cache = {}
            self.access_order = []

    def get(self, query):
        """Get cached result for semantically similar query"""
        query_vector = self._get_query_vector(query)

        best_match = None
        best_score = -1
        best_key = None

        # Find the most similar cached query
        for key, (cached_query, cached_answer, cached_vector) in self.cache.items():
            if cached_vector is not None:
                similarity = self._compute_similarity(query_vector, cached_vector)
                if similarity > best_score and similarity >= self.similarity_threshold:
                    best_score = similarity
                    best_match = cached_answer
                    best_key = key

        if best_match is not None:
            # Update access order
            if best_key in self.access_order:
                self.access_order.remove(best_key)
            self.access_order.append(best_key)
            return best_match, best_score

        return None, 0

    def set(self, query, result):
        """Cache result for query and save to disk"""
        query_vector = self._get_query_vector(query)
        query_hash = hashlib.md5(query.lower().strip().encode()).hexdigest()

        # If cache is full, remove oldest
        if len(self.cache) >= self.max_size:
            oldest = self.access_order.pop(0)
            del self.cache[oldest]

        self.cache[query_hash] = (query, result, query_vector)
        self.access_order.append(query_hash)

        # Save to disk after each addition
        self._save_to_disk()

    def clear(self):
        """Clear all cache and delete persistence file"""
        self.cache.clear()
        self.access_order.clear()
        self.encoder = None

        # Delete the persistence file
        if os.path.exists(self.persist_file):
            try:
                os.remove(self.persist_file)
                print(f"[Cache] Deleted cache file: {self.persist_file}")
            except Exception as e:
                print(f"Warning: Could not delete cache file: {e}")

        self._save_to_disk()  # Save empty cache

    def size(self):
        return len(self.cache)

    def get_stats(self):
        """Get cache statistics"""
        return {
            "size": len(self.cache),
            "max_size": self.max_size,
            "threshold": self.similarity_threshold,
            "persist_file": self.persist_file,
            "disk_exists": os.path.exists(self.persist_file)
        }

    def keys(self):
        """Get list of cached query hashes"""
        return list(self.cache.keys())


# Initialize persistent semantic cache
query_cache = PersistentSemanticCache(
    max_size=CACHE_SIZE,
    similarity_threshold=SEMANTIC_CACHE_THRESHOLD,
    persist_file=CACHE_PERSIST_FILE
)


def get_cache_key(query: str) -> str:
    """Generate cache key from query (kept for compatibility)"""
    return hashlib.md5(query.lower().strip().encode()).hexdigest()
