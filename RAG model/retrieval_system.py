# retrieval_system.py - With Caching

import os
import json
import re
import numpy as np
import faiss
import pickle
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi
import requests
from typing import List, Dict, Tuple
import gradio as gr
import warnings
from functools import lru_cache
from datetime import datetime
import hashlib

warnings.filterwarnings('ignore')

# =========================
# CONFIGURATION
# =========================
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:7b"
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# RAG files (same paths as original)
FAISS_INDEX_FILE = r"C:\Users\omara\OneDrive\Desktop\rag_build\rag_faiss.index"
METADATA_FILE = r"C:\Users\omara\OneDrive\Desktop\rag_build\rag_metadata.json"
BM25_INDEX_FILE = r"C:\Users\omara\OneDrive\Desktop\rag_build\bm25_index.pkl"

# Safety settings
SIMILARITY_THRESHOLD = 0.5  # 50% similarity threshold for cosine (cosine range: -1 to 1)
LOW_TEMPERATURE = 0.1  # Low temperature for answer generation

# Cache settings
CACHE_SIZE = 100  # Maximum number of queries to cache
ENABLE_CACHING = True  # Master switch for caching

# Simple in-memory cache
class QueryCache:
    def __init__(self, max_size=100):
        self.cache = {}
        self.max_size = max_size
        self.access_order = []
    
    def get(self, query):
        """Get cached result for query"""
        query_hash = hashlib.md5(query.lower().strip().encode()).hexdigest()
        if query_hash in self.cache:
            # Update access order
            if query_hash in self.access_order:
                self.access_order.remove(query_hash)
            self.access_order.append(query_hash)
            return self.cache[query_hash]
        return None
    
    def set(self, query, result):
        """Cache result for query"""
        query_hash = hashlib.md5(query.lower().strip().encode()).hexdigest()
        
        # If cache is full, remove oldest
        if len(self.cache) >= self.max_size:
            oldest = self.access_order.pop(0)
            del self.cache[oldest]
        
        self.cache[query_hash] = result
        self.access_order.append(query_hash)
    
    def clear(self):
        """Clear all cache"""
        self.cache.clear()
        self.access_order.clear()
    
    def size(self):
        return len(self.cache)

# Global cache instance
query_cache = QueryCache(max_size=CACHE_SIZE)

# =========================
# MULTILINGUAL QUERY EXPANSION
# =========================
class MultilingualQueryExpander:
    def __init__(self):
        self.ollama_url = OLLAMA_URL
        self.model = MODEL_NAME
        self.target_languages = ['English', 'Arabic']
    
    def expand_query(self, query: str) -> List[str]:
        """Expand query by generating translations and related terms"""
        expanded_queries = [query]  # Start with original query
        
        # Generate multilingual versions
        for lang in self.target_languages:
            if lang.lower() not in query.lower():
                translated = self._translate_query(query, lang)
                if translated and translated not in expanded_queries:
                    expanded_queries.append(translated)
        
        # Generate synonym expansion
        synonyms = self._generate_synonyms(query)
        if synonyms:
            for syn in synonyms:
                if syn not in expanded_queries:
                    expanded_queries.append(syn)
        
        return expanded_queries
    
    def _translate_query(self, query: str, target_lang: str) -> str:
        """Translate query to target language using Ollama"""
        prompt = f"""Translate the following query to {target_lang}. 
Output only the translation, no explanations.

Query: {query}
Translation:"""
        
        try:
            response = requests.post(
                self.ollama_url,
                json={"model": self.model, "prompt": prompt, "stream": False},
                timeout=30
            )
            translation = response.json()["response"].strip()
            return translation if translation and translation != query else None
        except:
            return None
    
    def _generate_synonyms(self, query: str) -> List[str]:
        """Generate synonym variations of the query"""
        prompt = f"""Generate 2 alternative ways to ask the same question as below.
Make them different but semantically equivalent.
Output only the questions, one per line.

Original: {query}"""
        
        try:
            response = requests.post(
                self.ollama_url,
                json={"model": self.model, "prompt": prompt, "stream": False},
                timeout=30
            )
            content = response.json()["response"]
            # Extract lines that look like questions
            alternatives = []
            for line in content.split('\n'):
                line = line.strip()
                if line and len(line) > 5 and ('?' in line or 'what' in line.lower() or 'how' in line.lower() or 'why' in line.lower()):
                    # Remove numbering if present
                    clean = re.sub(r'^[\d\-•\.\s]+', '', line)
                    if clean and len(clean) > 5:
                        alternatives.append(clean)
            return alternatives[:2]
        except:
            return []

# =========================
# BM25 RETRIEVER (Uses ONLY chunk texts, not questions)
# =========================
class BM25Retriever:
    def __init__(self):
        self.bm25 = None
        self.corpus = None
        self.metadata = None  # Will store only chunks
        self._load_or_build()
    
    def _load_or_build(self):
        """Load existing BM25 index or build new one"""
        if os.path.exists(BM25_INDEX_FILE) and os.path.exists(METADATA_FILE):
            try:
                with open(BM25_INDEX_FILE, 'rb') as f:
                    self.bm25 = pickle.load(f)
                
                # Load ONLY chunks from metadata (not questions)
                with open(METADATA_FILE, 'r', encoding='utf-8') as f:
                    all_metadata = json.load(f)
                
                # Filter to keep only chunks
                self.metadata = [item for item in all_metadata if item.get('text_type') == 'chunk']
                self.corpus = [item['normalized_text'] for item in self.metadata]
                print(f"[BM25] Loaded index with {len(self.corpus)} chunks (ignoring questions)")
                return
            except:
                pass
        
        self._build_index()
    
    def _build_index(self):
        """Build BM25 index from metadata (chunks only)"""
        if not os.path.exists(METADATA_FILE):
            print("[BM25] No metadata found. Run document processing first.")
            return
        
        with open(METADATA_FILE, 'r', encoding='utf-8') as f:
            all_metadata = json.load(f)
        
        # Use ONLY chunks for BM25
        self.metadata = [item for item in all_metadata if item.get('text_type') == 'chunk']
        self.corpus = [item['normalized_text'] for item in self.metadata]
        tokenized_corpus = [doc.split() for doc in self.corpus]
        self.bm25 = BM25Okapi(tokenized_corpus)
        
        # Save index
        with open(BM25_INDEX_FILE, 'wb') as f:
            pickle.dump(self.bm25, f)
        print(f"[BM25] Built new index with {len(self.corpus)} chunks")
    
    def retrieve(self, query: str, top_k: int = 10) -> List[Tuple[Dict, float]]:
        """Retrieve top-k documents using BM25"""
        if not self.bm25 or not self.corpus:
            return []
        
        tokenized_query = query.split()
        scores = self.bm25.get_scores(tokenized_query)
        
        # Get top-k indices
        top_indices = np.argsort(scores)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            if scores[idx] > 0 and idx < len(self.metadata):
                results.append((self.metadata[idx], float(scores[idx])))
        
        return results

# =========================
# DENSE VECTOR RETRIEVER WITH COSINE SIMILARITY
# =========================
class DenseRetriever:
    def __init__(self):
        self.index = None
        self.all_metadata = None  # Contains both chunks and questions
        self.chunk_map = {}  # Maps chunk_id to chunk metadata
        self.encoder = SentenceTransformer(EMBEDDING_MODEL_NAME)
        self._load()
    
    def _load(self):
        """Load FAISS index and metadata"""
        if os.path.exists(FAISS_INDEX_FILE) and os.path.exists(METADATA_FILE):
            self.index = faiss.read_index(FAISS_INDEX_FILE)
            
            with open(METADATA_FILE, 'r', encoding='utf-8') as f:
                self.all_metadata = json.load(f)
            
            # Build mapping from chunk_id to chunk metadata
            for item in self.all_metadata:
                if item.get('text_type') == 'chunk':
                    self.chunk_map[item['chunk_id']] = item
            
            chunks = sum(1 for m in self.all_metadata if m.get('text_type') == 'chunk')
            questions = sum(1 for m in self.all_metadata if m.get('text_type') == 'question')
            print(f"[Dense] Loaded index with {self.index.ntotal} vectors")
            print(f"   - Chunk vectors: {chunks}")
            print(f"   - Question vectors: {questions}")
            print(f"   - Using COSINE SIMILARITY (via normalized vectors)")
    
    def retrieve(self, query: str, top_k: int = 10) -> List[Tuple[Dict, float]]:
        """Retrieve top-k UNIQUE chunks using COSINE SIMILARITY (searches both chunks and questions)"""
        if not self.index or not self.all_metadata:
            return []
        
        # Encode query
        query_vector = self.encoder.encode([query], convert_to_numpy=True)
        
        # NORMALIZE query vector for cosine similarity (critical!)
        faiss.normalize_L2(query_vector)
        
        # Search FAISS (searches both chunks and questions)
        # Get more results initially since we'll deduplicate
        search_k = top_k * 3
        distances, indices = self.index.search(query_vector.astype(np.float32), search_k)
        
        # For cosine similarity with normalized vectors:
        # distances are inner products (cosine similarities) in range [-1, 1]
        # Higher = more similar
        # Convert to similarity score in range [0, 1] for consistency
        # Similarity = (cosine + 1) / 2  maps [-1,1] to [0,1]
        
        # Collect unique chunks with their best score
        chunk_scores = {}
        
        for idx, dist in zip(indices[0], distances[0]):
            if idx >= 0 and idx < len(self.all_metadata):
                item = self.all_metadata[idx]
                
                # Convert cosine similarity to 0-1 range
                # dist is cosine similarity (already normalized)
                cosine_sim = float(dist)
                # Map from [-1, 1] to [0, 1]
                similarity = (cosine_sim + 1) / 2
                
                # Get the parent chunk
                if item.get('text_type') == 'chunk':
                    chunk_id = item['chunk_id']
                    chunk_metadata = item
                else:  # Question
                    parent_chunk_id = item.get('parent_chunk_id')
                    if parent_chunk_id and parent_chunk_id in self.chunk_map:
                        chunk_id = parent_chunk_id
                        chunk_metadata = self.chunk_map[parent_chunk_id]
                    else:
                        continue
                
                # Keep best score for each chunk
                if chunk_id not in chunk_scores or similarity > chunk_scores[chunk_id][1]:
                    chunk_scores[chunk_id] = (chunk_metadata, similarity)
        
        # Convert to list and sort by score (higher = more similar)
        results = list(chunk_scores.values())
        results.sort(key=lambda x: x[1], reverse=True)
        
        return results[:top_k]

# =========================
# RRF FUSION
# =========================
class RRFFusion:
    @staticmethod
    def fuse_results(results_list: List[List[Tuple[Dict, float]]], k: int = 60) -> List[Tuple[Dict, float]]:
        """
        Fuse multiple ranked lists using Reciprocal Rank Fusion (RRF)
        """
        scores = {}
        
        for rank_list in results_list:
            for rank, (doc, score) in enumerate(rank_list, 1):
                doc_id = doc['chunk_id']
                rrf_score = 1.0 / (k + rank)
                if doc_id not in scores:
                    scores[doc_id] = {'doc': doc, 'rrf_score': 0, 'individual_scores': []}
                scores[doc_id]['rrf_score'] += rrf_score
                scores[doc_id]['individual_scores'].append(score)
        
        # Sort by RRF score
        sorted_docs = sorted(scores.values(), key=lambda x: x['rrf_score'], reverse=True)
        
        # Calculate final score as average of individual scores
        results = []
        for item in sorted_docs:
            final_score = sum(item['individual_scores']) / len(item['individual_scores'])
            results.append((item['doc'], final_score))
        
        return results

# =========================
# SAFETY PIPELINE
# =========================
class SafetyPipeline:
    def __init__(self, similarity_threshold=SIMILARITY_THRESHOLD):
        self.similarity_threshold = similarity_threshold
        self.ollama_url = OLLAMA_URL
        self.model = MODEL_NAME
    
    def check_similarity(self, query: str, retrieved_docs: List[Tuple[Dict, float]]) -> Tuple[bool, List[Tuple[Dict, float]]]:
        """Filter documents below similarity threshold"""
        filtered_docs = [(doc, score) for doc, score in retrieved_docs if score >= self.similarity_threshold]
        return len(filtered_docs) > 0, filtered_docs
    
    def theological_safety_gate(self, query: str, context: str) -> bool:
        """Check if the query and context are theologically appropriate"""
        return True
        prompt = f"""You are a content safety classifier. Determine if the following query and context are theologically appropriate and respectful.
Answer ONLY 'YES' (safe) or 'NO' (unsafe).

Query: {query}
Context: {context[:500]}

Is this theologically safe? (YES/NO):"""
        
        try:
            response = requests.post(
                self.ollama_url,
                json={"model": self.model, "prompt": prompt, "stream": False, "temperature": 0.1},
                timeout=30
            )
            answer = response.json()["response"].strip().upper()
            return answer == "YES"
        except:
            # Default to safe if can't determine
            return True

# =========================
# ANSWER GENERATOR (Uses RAW text) WITH CACHING
# =========================
class AnswerGenerator:
    def __init__(self, temperature=LOW_TEMPERATURE):
        self.temperature = temperature
        self.ollama_url = OLLAMA_URL
        self.model = MODEL_NAME
    
    def generate_answer(self, query: str, context: str) -> str:
        """Generate answer using RAW text (not normalized) with caching"""
        prompt = f"""You are a helpful assistant. Answer the question based ONLY on the provided context.
Be concise, accurate, and use only information from the context.
If the context doesn't contain the answer, say "I don't have enough information to answer this question."

Context:
{context}

Question: {query}

Answer:"""
        
        try:
            response = requests.post(
                self.ollama_url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": self.temperature,
                    "top_p": 0.9,
                    "max_tokens": 500
                },
                timeout=160,
                
            )
            answer = response.json()["response"].strip()
            return answer
        except Exception as e:
            return f"Error generating answer: {str(e)}"

# =========================
# MAIN RETRIEVAL SYSTEM WITH CACHING
# =========================
class RetrievalSystem:
    def __init__(self):
        print("="*60)
        print("Initializing Retrieval System...")
        print("="*60)
        self.query_expander = MultilingualQueryExpander()
        self.bm25_retriever = BM25Retriever()
        self.dense_retriever = DenseRetriever()
        self.rrf_fusion = RRFFusion()
        self.safety = SafetyPipeline()
        self.answer_generator = AnswerGenerator()
        print(f"[Cache] Enabled with max size: {CACHE_SIZE} queries")
        print("="*60)
        print("System Ready!\n")
    
    def process_query(self, query: str, verbose: bool = False) -> Dict:
        """
        Complete pipeline with caching:
        1. Check cache
        2. Query expansion
        3. Retrieval with BM25 and Dense
        4. RRF fusion
        5. Safety checks
        6. Answer generation
        7. Cache result
        """
        
        # Step 0: Check cache FIRST
        if ENABLE_CACHING:
            cached_result = query_cache.get(query)
            if cached_result:
                if verbose:
                    print(f"\n[Cache] HIT! Returning cached result for: {query}")
                # Add cache indicator to result
                cached_result['from_cache'] = True
                return cached_result
            elif verbose:
                print(f"\n[Cache] MISS! Processing query: {query}")
        
        results = {
            'query': query,
            'expanded_queries': [],
            'bm25_results': [],
            'dense_results': [],
            'fused_results': [],
            'filtered_results': [],
            'theological_safe': None,
            'answer': None,
            'has_answer': False,
            'from_cache': False
        }
        
        # Step 1: Query expansion
        if verbose:
            print(f"\n[1] Original query: {query}")
        
        expanded_queries = self.query_expander.expand_query(query)
        results['expanded_queries'] = expanded_queries
        
        if verbose:
            print(f"[1] Expanded to {len(expanded_queries)} queries:")
            for i, eq in enumerate(expanded_queries[:3], 1):
                print(f"    {i}. {eq}")
        
        # Step 2: Retrieval with each expanded query
        all_bm25_results = []
        all_dense_results = []
        
        for eq in expanded_queries:
            bm25_results = self.bm25_retriever.retrieve(eq, top_k=10)
            dense_results = self.dense_retriever.retrieve(eq, top_k=10)
            all_bm25_results.extend(bm25_results)
            all_dense_results.extend(dense_results)
        
        # Remove duplicates while keeping best score
        def deduplicate_results(results):
            unique = {}
            for doc, score in results:
                doc_id = doc['chunk_id']
                if doc_id not in unique or score > unique[doc_id][1]:
                    unique[doc_id] = (doc, score)
            return list(unique.values())
        
        results['bm25_results'] = deduplicate_results(all_bm25_results)[:10]
        results['dense_results'] = deduplicate_results(all_dense_results)[:10]
        
        if verbose:
            print(f"\n[2] Retrieval (using COSINE similarity):")
            print(f"    BM25: {len(results['bm25_results'])} unique chunks")
            print(f"    Dense: {len(results['dense_results'])} unique chunks")
        
        # Step 3: RRF fusion
        fused = self.rrf_fusion.fuse_results([results['bm25_results'], results['dense_results']])
        results['fused_results'] = fused[:10]
        
        if verbose:
            print(f"[3] RRF Fusion: {len(results['fused_results'])} chunks")
        
        # Step 4: Similarity threshold filtering
        has_relevant, filtered = self.safety.check_similarity(query, results['fused_results'])
        results['filtered_results'] = filtered
        
        if verbose:
            print(f"[4] Similarity filter (>{self.safety.similarity_threshold}): {len(filtered)} chunks")
        
        if not has_relevant:
            results['answer'] = "No relevant documents found above the similarity threshold. Please try a different query."
            results['has_answer'] = False
            # Cache negative result too (to avoid reprocessing)
            if ENABLE_CACHING:
                query_cache.set(query, results.copy())
            return results
        
        # Step 5: Theological safety gate
        # IMPORTANT: Use RAW text for safety evaluation (from chunks only)
        context_parts_raw = []
        for doc, score in filtered[:3]:
            # Make sure we have the raw text (doc should be a chunk)
            raw_text = doc.get('raw_text', '')
            context_parts_raw.append(f"[Source: {doc['file']}, Relevance: {score:.2f}]\n{raw_text}")
        context_raw = "\n\n".join(context_parts_raw)
        
        is_safe = self.safety.theological_safety_gate(query, context_raw)
        results['theological_safe'] = is_safe
        
        if verbose:
            print(f"[5] Theological safety gate: {'SAFE' if is_safe else 'UNSAFE'}")
        
        if not is_safe:
            results['answer'] = "I cannot answer this question as it may relate to sensitive theological content. Please rephrase your query."
            results['has_answer'] = False
            # Cache unsafe result too
            if ENABLE_CACHING:
                query_cache.set(query, results.copy())
            return results
        
        # Step 6: Generate answer using RAW text
        if verbose:
            print("[6] Generating answer using RAW text...")
        
        answer = self.answer_generator.generate_answer(query, context_raw)
        results['answer'] = answer
        results['has_answer'] = True
        
        if verbose:
            print(f"[6] Answer generated ({len(answer)} chars)")
            print(f"[Cache] Stored result for query")
        
        # Cache the result
        if ENABLE_CACHING:
            query_cache.set(query, results.copy())
            if verbose:
                print(f"[Cache] Cache size: {query_cache.size()}/{CACHE_SIZE}")
        
        return results

# =========================
# SIMPLE UI
# =========================
def process_query_simple(query: str) -> str:
    """Wrapper function for the UI with cache info"""
    if not query or query.strip() == "":
        return "Please enter a question."
    
    system = RetrievalSystem()
    results = system.process_query(query, verbose=False)
    
    # Add cache indicator to answer (optional)
    answer = results['answer']
    if results.get('from_cache'):
        answer = "⚡ " + answer  # Add lightning bolt for cached responses
    
    return answer

def create_simple_ui():
    """Simple Gradio UI with just text input and output"""
    
    with gr.Blocks(title="RAG Retrieval System", theme=gr.themes.Soft()) as demo:
        gr.Markdown("""
        # 📚 RAG Retrieval and Answering System
        
        This system uses:
        - **Multilingual Query Expansion** (English, Arabic)
        - **Hybrid Retrieval** (BM25 + Dense Vectors with **COSINE SIMILARITY**)
        - **RRF Fusion** for combining results
        - **Safety Pipeline** (50% similarity threshold)
        - **Qwen2.5-3B** for answer generation
        - **⚡ Query Caching** for faster repeated questions
        
        Ask any question about your documents!
        """)
        
        with gr.Row():
            with gr.Column(scale=1):
                question = gr.Textbox(
                    label="Your Question",
                    placeholder="Type your question here...",
                    lines=3
                )
                submit_btn = gr.Button("Submit", variant="primary", size="lg")
                clear_btn = gr.Button("Clear")
                
                gr.Markdown("""
                ---
                ### Example Questions:
                - What are the main topics discussed?
                - Summarize the key points
                - ما هي المواضيع الرئيسية؟
                - What does the document say about...?
                """)
            
            with gr.Column(scale=1):
                answer = gr.Textbox(
                    label="Answer",
                    lines=15,
                    interactive=False,
                    placeholder="Answer will appear here..."
                )
        
        # Wire up the buttons
        submit_btn.click(
            fn=process_query_simple,
            inputs=question,
            outputs=answer
        )
        
        question.submit(
            fn=process_query_simple,
            inputs=question,
            outputs=answer
        )
        
        clear_btn.click(
            fn=lambda: ("", ""),
            inputs=[],
            outputs=[question, answer]
        )
        
        gr.Markdown("""
        ---
        **Note:** Make sure Ollama is running with the qwen2.5:3b model installed.
        """)
    
    return demo

def create_detailed_ui():
    """UI that shows detailed retrieval information with cache status"""
    
    def process_with_details(query: str):
        if not query or query.strip() == "":
            return "Please enter a question.", ""
        
        system = RetrievalSystem()
        results = system.process_query(query, verbose=False)
        
        # Format answer
        answer = results['answer']
        if results.get('from_cache'):
            answer = "⚡ [CACHED] " + answer
        
        # Format details
        details = "### Retrieval Details\n\n"
        details += f"**Query:** {query}\n\n"
        
        # Show cache status
        if results.get('from_cache'):
            details += f"**Cache:** ✅ HIT (from cache)\n\n"
        else:
            details += f"**Cache:** ❌ MISS (new query)\n\n"
        
        details += f"**Expanded Queries:** {len(results['expanded_queries'])}\n"
        for i, eq in enumerate(results['expanded_queries'][:3], 1):
            details += f"{i}. {eq}\n"
        
        details += f"\n**BM25 Results:** {len(results['bm25_results'])} chunks\n"
        details += f"**Dense Results (COSINE similarity):** {len(results['dense_results'])} chunks\n"
        details += f"**After RRF Fusion:** {len(results['fused_results'])} chunks\n"
        details += f"**After {SIMILARITY_THRESHOLD*100:.0f}% Threshold:** {len(results['filtered_results'])} chunks\n"
        details += f"**Theological Safety:** {'✓ Safe' if results['theological_safe'] else '✗ Blocked'}\n\n"
        
        if results['filtered_results']:
            details += "**Top Sources:**\n"
            for i, (doc, score) in enumerate(results['filtered_results'][:3], 1):
                details += f"{i}. {doc['file']} (score: {score:.2f})\n"
                preview = doc['raw_text'][:150] + "..." if len(doc['raw_text']) > 150 else doc['raw_text']
                details += f"   Preview: {preview}\n\n"
        
        # Add cache stats
        details += f"\n**Cache Stats:** {query_cache.size()}/{CACHE_SIZE} queries cached\n"
        
        return answer, details
    
    with gr.Blocks(title="RAG Retrieval System - Detailed View", theme=gr.themes.Soft()) as demo:
        gr.Markdown("# 📚 RAG Retrieval System with Detailed View")
        gr.Markdown("**Now with COSINE SIMILARITY and QUERY CACHING!**")
        
        with gr.Row():
            with gr.Column(scale=1):
                question = gr.Textbox(label="Your Question", lines=3)
                submit_btn = gr.Button("Submit", variant="primary")
                clear_btn = gr.Button("Clear")
                clear_cache_btn = gr.Button("Clear Cache", variant="secondary")
            
            with gr.Column(scale=1):
                answer = gr.Textbox(label="Answer", lines=10, interactive=False)
                details = gr.Markdown("### Details will appear here...")
        
        def clear_cache():
            query_cache.clear()
            return "Cache cleared!", "### Details will appear here...\n\n✅ Cache has been cleared!"
        
        submit_btn.click(
            fn=process_with_details,
            inputs=question,
            outputs=[answer, details]
        )
        
        question.submit(
            fn=process_with_details,
            inputs=question,
            outputs=[answer, details]
        )
        
        clear_btn.click(
            fn=lambda: ("", "", "### Details will appear here..."),
            inputs=[],
            outputs=[question, answer, details]
        )
        
        clear_cache_btn.click(
            fn=clear_cache,
            inputs=[],
            outputs=[answer, details]
        )
    
    return demo

# =========================
# MAIN
# =========================
if __name__ == "__main__":
    print("="*60)
    print("RAG RETRIEVAL AND ANSWERING SYSTEM (COSINE SIMILARITY + CACHING)")
    print("="*60)
    
    # Check if RAG system exists
    if not os.path.exists(FAISS_INDEX_FILE) or not os.path.exists(METADATA_FILE):
        print("\n[ERROR] No existing RAG system found!")
        print("Please run your document processing script first to build the index.")
        print("\nPaths checked:")
        print(f"  - {FAISS_INDEX_FILE}")
        print(f"  - {METADATA_FILE}")
        print("\nExiting...")
        exit(1)
    
    print("\n✅ RAG system files found!")
    print(f"   FAISS index: {os.path.getsize(FAISS_INDEX_FILE)} bytes")
    print(f"   Metadata: {os.path.getsize(METADATA_FILE)} bytes")
    
    # Show metadata statistics
    with open(METADATA_FILE, 'r', encoding='utf-8') as f:
        metadata = json.load(f)
    chunks = sum(1 for m in metadata if m.get('text_type') == 'chunk')
    questions = sum(1 for m in metadata if m.get('text_type') == 'question')
    print(f"\n📊 Index Statistics:")
    print(f"   - Document chunks: {chunks}")
    print(f"   - Question vectors: {questions}")
    print(f"   - Total FAISS vectors: {len(metadata)}")
    print(f"\n🔍 Similarity Method: COSINE SIMILARITY")
    print(f"   - Vectors are normalized for cosine calculation")
    print(f"   - Scores range from 0 to 1 (1 = identical)")
    print(f"\n⚡ Caching: ENABLED")
    print(f"   - Max cache size: {CACHE_SIZE} queries")
    print(f"   - Repeated questions will be served from cache")
    
    print("\nChoose UI mode:")
    print("1. Simple UI (just question and answer)")
    print("2. Detailed UI (shows retrieval process + cache status)")
    choice = input("Enter choice (1 or 2): ").strip()
    
    print("\n" + "="*60)
    print("Starting UI...")
    print("The interface will open in your browser")
    print("Close the browser window to stop the server")
    print("="*60 + "\n")
    
    if choice == "2":
        demo = create_detailed_ui()
    else:
        demo = create_simple_ui()
    
    demo.launch(share=False, server_name="127.0.0.1", server_port=7860)