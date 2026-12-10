import io
from functools import lru_cache

import faiss
import numpy as np
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100


@lru_cache(maxsize=1)
def get_embedding_model():
    return SentenceTransformer(EMBEDDING_MODEL)


def extract_pdf(uploaded_file):
    try:
        reader = PdfReader(io.BytesIO(uploaded_file.getvalue()))
    except Exception as exc:
        raise ValueError(f"Could not read {uploaded_file.name}: {exc}") from exc

    documents = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            documents.append({
                "source": uploaded_file.name,
                "page": page_number,
                "text": text.strip(),
            })
    return documents


def split_text(text):
    words = text.split()
    step = CHUNK_SIZE - CHUNK_OVERLAP
    return [
        " ".join(words[start:start + CHUNK_SIZE]).strip()
        for start in range(0, len(words), step)
        if words[start:start + CHUNK_SIZE]
    ]


def build_vector_store(uploaded_files):
    all_chunks = []
    for uploaded_file in uploaded_files:
        for page in extract_pdf(uploaded_file):
            for chunk in split_text(page["text"]):
                all_chunks.append({
                    "source": page["source"],
                    "page": page["page"],
                    "text": chunk,
                })

    if not all_chunks:
        raise ValueError(
            "No readable PDF text was found. Scanned PDFs need OCR first."
        )

    embeddings = get_embedding_model().encode(
        [item["text"] for item in all_chunks],
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    embeddings = np.asarray(embeddings, dtype=np.float32)
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)
    return index, all_chunks


def retrieve_chunks(question, vector_store, chunks, top_k=4):
    if not question or not question.strip() or vector_store is None or not chunks:
        return []

    query_embedding = get_embedding_model().encode(
        [question],
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    query_embedding = np.asarray(query_embedding, dtype=np.float32)
    count = min(max(1, int(top_k)), len(chunks))
    scores, indices = vector_store.search(query_embedding, count)

    results = []
    for score, chunk_index in zip(scores[0], indices[0]):
        if chunk_index >= 0:
            item = chunks[int(chunk_index)].copy()
            item["score"] = float(score)
            results.append(item)
    return results
