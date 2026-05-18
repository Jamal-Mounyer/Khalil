import os
import json
import re
import requests
from tqdm import tqdm
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
import shutil
from datetime import datetime

# =========================
# CONFIGURATION - YOUR EXACT PATH
# =========================
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:7b-instruct-q4_K_M"
EMBEDDING_MODEL_NAME = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"

# YOUR EXACT FOLDER PATHS
DATA_FOLDER = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\data"
FINISHED_DATA_FOLDER = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\finished_data"
BACKUP_FOLDER = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\backups"

# RAG files
FAISS_INDEX_FILE = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\Indexrag_faiss.index"
METADATA_FILE = r"C:\Users\fitersoft\Desktop\rag_build -full\rag_build - full\Indexrag_metadata.json"

# =========================
# 1. TEXT CHUNKING
# =========================
def chunk_text(text, chunk_size=400, overlap=50):
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i:i + chunk_size])
        if len(chunk.strip()) > 50:
            chunks.append(chunk)
    return chunks

# =========================
# 2. GENERATE QUESTIONS WITH OLLAMA
# =========================
def generate_questions(chunk):
    prompt = f"""
You are a system that generates retrieval questions.

Given the Arabic text below, generate exactly 3 high-quality questions in English.

Rules:
- Questions must capture key information from the text
- Questions should be useful for search/retrieval
- Do NOT copy the text directly
- Output ONLY 3 questions
- Format:
1. ...
2. ...
3. ...

Text:
{chunk}
"""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": MODEL_NAME, "prompt": prompt, "stream": False},
            timeout=180
        )
        return response.json()["response"]
    except Exception as e:
        print(f"      Warning: Ollama error: {e}")
        return ""

def clean_questions(response):
    lines = response.split("\n")
    questions = []
    for line in lines:
        line = line.strip()
        if "?" in line:
            line = re.sub(r"^\d+\.\s*", "", line)
            questions.append(line)
    return questions[:3]

# =========================
# 3. NORMALIZE ARABIC TEXT
# =========================
def normalize_arabic(text):
    text = re.sub(r"[\u064B-\u065F]", "", text)
    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"ة", "ه", text)
    text = re.sub(r"ي", "ى", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

# =========================
# 4. MOVE FILE TO FINISHED FOLDER
# =========================
def move_to_finished(filepath, filename):
    destination = os.path.join(FINISHED_DATA_FOLDER, filename)
    
    if os.path.exists(destination):
        name, ext = os.path.splitext(filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        destination = os.path.join(FINISHED_DATA_FOLDER, f"{name}_{timestamp}{ext}")
    
    shutil.move(filepath, destination)
    return destination

# =========================
# 5. CHECK IF RAG SYSTEM EXISTS
# =========================
def rag_system_exists():
    return os.path.exists(FAISS_INDEX_FILE) and os.path.exists(METADATA_FILE)

# =========================
# 6. LOAD EXISTING RAG SYSTEM
# =========================
def load_existing_rag():
    print("[LOADING] Existing RAG system...")
    index = faiss.read_index(FAISS_INDEX_FILE)
    
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        metadata = json.load(f)
    
    print(f"   [OK] Loaded {index.ntotal} existing chunks")
    print(f"   [OK] Loaded {len(metadata)} metadata entries")
    
    return index, metadata

# =========================
# 7. PROCESS DOCUMENTS - WITH COSINE SIMILARITY
# =========================
def process_documents():
    print("\n[CHECKING] For documents...")
    
    # Check if data folder exists
    if not os.path.exists(DATA_FOLDER):
        print(f"   [ERROR] Data folder not found: {DATA_FOLDER}")
        return [], [], []
    
    # Get all text files - handle Arabic names properly
    all_files = os.listdir(DATA_FOLDER)
    print(f"   All files in data folder: {all_files}")
    
    txt_files = []
    for f in all_files:
        if f.lower().endswith('.txt'):
            txt_files.append(f)
    
    print(f"   Found {len(txt_files)} .txt file(s) in data folder")
    
    if not txt_files:
        print(f"\n   No .txt files found in: {DATA_FOLDER}")
        print(f"   Files found: {all_files}")
        return [], [], []
    
    # Show found files
    for f in txt_files:
        filepath = os.path.join(DATA_FOLDER, f)
        try:
            size = os.path.getsize(filepath)
            print(f"      - {f} ({size} bytes)")
        except:
            print(f"      - {f} (size unknown)")
    
    # Load embedding model
    print("\n   Loading embedding model...")
    embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    print("   [OK] Model loaded")
    
    all_embeddings = []
    all_metadata = []
    processed_files = []
    
    for filename in txt_files:
        filepath = os.path.join(DATA_FOLDER, filename)
        
        print(f"\n   [PROCESSING] {filename}")
        
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read()
        except UnicodeDecodeError:
            try:
                with open(filepath, "r", encoding="utf-8-sig") as f:
                    text = f.read()
            except:
                with open(filepath, "r", encoding="cp1256") as f:
                    text = f.read()
        
        print(f"      Characters: {len(text)}")
        
        chunks = chunk_text(text)
        print(f"      Chunks: {len(chunks)}")
        
        for i, chunk in enumerate(chunks):
            # Generate questions
            try:
                print(f"         [QUESTIONS] Chunk {i+1}/{len(chunks)}...", end=" ", flush=True)
                q_response = generate_questions(chunk)
                questions = clean_questions(q_response)
                print(f"[OK] {len(questions)} questions", end=" ", flush=True)
            except Exception as e:
                print(f"[FAIL]", end=" ", flush=True)
                questions = []
            
            # Normalize chunk
            normalized_chunk = normalize_arabic(chunk)
            
            # Prepare all texts to embed (chunk + questions)
            all_texts = [normalized_chunk] + questions
            print(f" [EMBED {len(all_texts)} texts]...", end=" ", flush=True)
            
            # Generate embeddings for ALL texts
            all_embeddings_vec = embedding_model.encode(all_texts, convert_to_numpy=True)
            
            # NORMALIZE vectors for cosine similarity (CRITICAL!)
            faiss.normalize_L2(all_embeddings_vec)
            
            print(f"[OK] (normalized for cosine)", flush=True)
            
            # Store EACH embedding separately in FAISS
            for j, embedding_vec in enumerate(all_embeddings_vec):
                if j == 0:
                    # This is the chunk
                    text_type = "chunk"
                    text_content = normalized_chunk
                    original_text = chunk
                    stored_questions = questions  # Store questions with chunk
                else:
                    # This is a question
                    text_type = f"question"
                    text_content = questions[j-1]
                    original_text = questions[j-1]
                    stored_questions = []  # Questions don't need their own questions
                
                all_embeddings.append(embedding_vec)
                all_metadata.append({
                    "file": filename,
                    "chunk_id": f"{filename}_chunk{i}_{text_type}_{j}",
                    "parent_chunk_id": f"{filename}_chunk{i}" if j > 0 else None,
                    "text_type": text_type,
                    "raw_text": original_text,
                    "normalized_text": text_content,
                    "questions": stored_questions if j == 0 else [],  # Only chunk stores questions
                    "chunk_index": i,
                    "question_index": j if j > 0 else None,
                    "processed_date": datetime.now().isoformat()
                })
            
            print(f"         → Stored {len(all_embeddings_vec)} normalized vectors (1 chunk + {len(questions)} questions) for cosine similarity")
        
        # Move to finished folder
        try:
            move_to_finished(filepath, filename)
            print(f"      [MOVED] To finished_data")
            processed_files.append(filename)
        except Exception as e:
            print(f"      [WARNING] Could not move file: {e}")
    
    print(f"\n   [OK] Processed {len(all_embeddings)} total vectors")
    print(f"   - Chunk vectors: {sum(1 for m in all_metadata if m['text_type'] == 'chunk')}")
    print(f"   - Question vectors: {sum(1 for m in all_metadata if m['text_type'] == 'question')}")
    print(f"   - Similarity method: COSINE (vectors normalized)")
    
    return all_embeddings, all_metadata, processed_files

# =========================
# 8. CREATE BACKUP
# =========================
def create_backup():
    os.makedirs(BACKUP_FOLDER, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    backup_index = os.path.join(BACKUP_FOLDER, f"rag_faiss_backup_{timestamp}.index")
    backup_metadata = os.path.join(BACKUP_FOLDER, f"rag_metadata_backup_{timestamp}.json")
    
    shutil.copy2(FAISS_INDEX_FILE, backup_index)
    shutil.copy2(METADATA_FILE, backup_metadata)
    
    print(f"   [BACKUP] Created")

# =========================
# 9. SAVE RAG SYSTEM - USING INNER PRODUCT FOR COSINE
# =========================
def save_rag_system(embeddings, metadata, mode="create"):
    if not embeddings:
        return False
    
    dim = embeddings[0].shape[0]
    
    if mode == "create":
        print("\n[CREATING] New FAISS index with COSINE SIMILARITY...")
        # Use IndexFlatIP (Inner Product) for cosine similarity with normalized vectors
        index = faiss.IndexFlatIP(dim)
        index.add(np.array(embeddings, dtype=np.float32))
        faiss.write_index(index, FAISS_INDEX_FILE)
        
        with open(METADATA_FILE, "w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        print(f"   [OK] Created index with {index.ntotal} vectors")
        print(f"   - Index type: IndexFlatIP (Inner Product = Cosine for normalized vectors)")
        chunks_count = sum(1 for m in metadata if m['text_type'] == 'chunk')
        questions_count = sum(1 for m in metadata if m['text_type'] == 'question')
        print(f"   - Chunk vectors: {chunks_count}")
        print(f"   - Question vectors: {questions_count}")
        
    else:  # update
        print("\n[UPDATING] Existing FAISS index with COSINE SIMILARITY...")
        existing_index = faiss.read_index(FAISS_INDEX_FILE)
        existing_index.add(np.array(embeddings, dtype=np.float32))
        faiss.write_index(existing_index, FAISS_INDEX_FILE)
        
        with open(METADATA_FILE, "r", encoding="utf-8") as f:
            existing_metadata = json.load(f)
        
        updated_metadata = existing_metadata + metadata
        with open(METADATA_FILE, "w", encoding="utf-8") as f:
            json.dump(updated_metadata, f, ensure_ascii=False, indent=2)
        
        print(f"   [OK] Updated index: now {existing_index.ntotal} total vectors")
        chunks_count = sum(1 for m in updated_metadata if m['text_type'] == 'chunk')
        questions_count = sum(1 for m in updated_metadata if m['text_type'] == 'question')
        print(f"   - Total chunks: {chunks_count}")
        print(f"   - Total question vectors: {questions_count}")
    
    return True

# =========================
# 10. VERIFY SYSTEM
# =========================
def verify_system():
    if not rag_system_exists():
        return False
    
    index = faiss.read_index(FAISS_INDEX_FILE)
    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        metadata = json.load(f)
    
    if index.ntotal == len(metadata):
        chunks = sum(1 for m in metadata if m['text_type'] == 'chunk')
        questions = sum(1 for m in metadata if m['text_type'] == 'question')
        print(f"\n[VERIFICATION] OK: {index.ntotal} total vectors")
        print(f"   - Chunks: {chunks}")
        print(f"   - Question vectors: {questions}")
        print(f"   - Index type: {type(index).__name__} (Cosine similarity ready)")
        return True
    else:
        print(f"\n[VERIFICATION] WARNING: Index has {index.ntotal}, Metadata has {len(metadata)}")
        return False

# =========================
# 11. MAIN
# =========================
def main():
    print("="*60)
    print("RAG SYSTEM MANAGER (WITH COSINE SIMILARITY)")
    print("="*60)
    print(f"Data folder: {DATA_FOLDER}")
    print(f"Finished folder: {FINISHED_DATA_FOLDER}")
    print(f"Backup folder: {BACKUP_FOLDER}\n")
    
    # Check if data folder exists
    if not os.path.exists(DATA_FOLDER):
        print(f"[ERROR] Data folder not found: {DATA_FOLDER}")
        print(f"\nPlease create this folder and add .txt files")
        return
    
    # List all files in data folder
    all_files = os.listdir(DATA_FOLDER)
    print(f"Contents of data folder: {all_files}")
    
    txt_files = [f for f in all_files if f.endswith('.txt')]
    
    if not txt_files:
        print(f"\n[ERROR] No .txt files found!")
        return
    
    print(f"\n[OK] Found {len(txt_files)} file(s) to process")
    for f in txt_files:
        print(f"   - {f}")
    
    print("\n" + "="*60)
    
    try:
        # Check if first run or update
        is_first_run = not rag_system_exists()
        
        if is_first_run:
            print("[FIRST RUN] Creating new RAG system with COSINE SIMILARITY")
            print("   - Vectors will be normalized")
            print("   - Using IndexFlatIP (Inner Product = Cosine)")
        else:
            print("[UPDATE] Adding to existing RAG system with COSINE SIMILARITY")
            print("   - Will add new chunk and question embeddings")
            create_backup()
        
        # Process documents
        embeddings, metadata, processed_files = process_documents()
        
        if not embeddings:
            print("[ERROR] No documents were processed!")
            return
        
        # Save system
        mode = "create" if is_first_run else "update"
        save_rag_system(embeddings, metadata, mode)
        verify_system()
        
        print("\n" + "="*60)
        print("OPERATION COMPLETE!")
        print("="*60)
        print(f"   Files processed: {len(processed_files)}")
        print(f"   New vectors added: {len(embeddings)}")
        print(f"      - Chunk vectors: {sum(1 for m in metadata if m['text_type'] == 'chunk')}")
        print(f"      - Question vectors: {sum(1 for m in metadata if m['text_type'] == 'question')}")
        print(f"\n   Similarity: COSINE (vectors normalized, IndexFlatIP)")
        print(f"\n   Processed files moved to: {FINISHED_DATA_FOLDER}")
        print("="*60)
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()