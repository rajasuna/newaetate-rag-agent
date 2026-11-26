import os
import re
import math
from collections import Counter
from typing import List, Dict, Any

class KnowledgeBaseRAG:
    """
    Enterprise RAG (Retrieval-Augmented Generation) Index.
    Ingests markdown/text SOPs, segments them into semantic chunks,
    and performs vector/keyword-hybrid cosine similarity retrieval.
    """
    def __init__(self, kb_dir: str = None):
        if kb_dir is None:
            kb_dir = os.path.join(os.path.dirname(__file__), "data", "knowledge_base")
        self.kb_dir = kb_dir
        self.chunks: List[Dict[str, Any]] = []
        self.vocabulary = set()
        self.idf: Dict[str, float] = {}
        self.chunk_vectors: List[Dict[str, float]] = []
        self.index_documents()

    def _tokenize(self, text: str) -> List[str]:
        tokens = re.findall(r'\b[a-zA-Z0-9_\-]{2,}\b', text.lower())
        # Basic stop words filter
        stop_words = {
            'the', 'and', 'for', 'with', 'that', 'this', 'from', 'are', 'was',
            'were', 'will', 'have', 'has', 'had', 'been', 'each', 'into', 'which'
        }
        return [t for t in tokens if t not in stop_words]

    def index_documents(self):
        """Reads all markdown files in kb_dir and breaks them into logical chunks."""
        self.chunks = []
        if not os.path.exists(self.kb_dir):
            return

        for filename in sorted(os.listdir(self.kb_dir)):
            if filename.endswith(('.md', '.txt')):
                filepath = os.path.join(self.kb_dir, filename)
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Split by markdown headers (## or #)
                sections = re.split(r'\n(?=#{1,3}\s)', content)
                for section in sections:
                    lines = section.strip().split('\n')
                    if not lines:
                        continue
                    header = lines[0].strip('# ').strip()
                    body = "\n".join(lines[1:]).strip() if len(lines) > 1 else header

                    if len(body) < 20 and header == body:
                        continue

                    chunk_id = f"{filename}::{header}"
                    self.chunks.append({
                        "id": chunk_id,
                        "source": filename,
                        "title": header,
                        "content": section.strip(),
                        "text_for_search": f"{filename} {header} {body}"
                    })

        self._build_vector_index()

    def _build_vector_index(self):
        """Builds TF-IDF vector representations for cosine similarity matching."""
        num_chunks = len(self.chunks)
        if num_chunks == 0:
            return

        doc_frequencies = Counter()
        chunk_token_counts = []

        for chunk in self.chunks:
            tokens = self._tokenize(chunk["text_for_search"])
            token_counts = Counter(tokens)
            chunk_token_counts.append(token_counts)
            for token in token_counts:
                doc_frequencies[token] += 1
                self.vocabulary.add(token)

        # Compute IDF
        self.idf = {
            token: math.log((num_chunks + 1) / (df + 1)) + 1.0
            for token, df in doc_frequencies.items()
        }

        # Compute TF-IDF vectors
        self.chunk_vectors = []
        for token_counts in chunk_token_counts:
            vec = {}
            total_tokens = sum(token_counts.values()) or 1
            for token, count in token_counts.items():
                tf = count / total_tokens
                vec[token] = tf * self.idf.get(token, 1.0)

            # Normalize vector
            norm = math.sqrt(sum(v ** 2 for v in vec.values())) or 1.0
            vec = {k: v / norm for k, v in vec.items()}
            self.chunk_vectors.append(vec)

    def retrieve(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Retrieves top_k most relevant chunks matching the query."""
        if not self.chunks or not self.chunk_vectors:
            return []

        q_tokens = self._tokenize(query)
        if not q_tokens:
            return []

        q_counts = Counter(q_tokens)
        q_vec = {}
        total_q = sum(q_counts.values()) or 1
        for token, count in q_counts.items():
            if token in self.idf:
                tf = count / total_q
                q_vec[token] = tf * self.idf[token]

        q_norm = math.sqrt(sum(v ** 2 for v in q_vec.values())) or 1.0
        q_vec = {k: v / q_norm for k, v in q_vec.items()}

        scores = []
        for i, doc_vec in enumerate(self.chunk_vectors):
            # Cosine similarity dot product
            score = sum(q_vec.get(token, 0.0) * val for token, val in doc_vec.items())

            # Substring exact match boost
            for token in q_tokens:
                if token in self.chunks[i]["text_for_search"].lower():
                    score += 0.15

            scores.append((score, i))

        scores.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, idx in scores[:top_k]:
            if score > 0.05:  # Relevance threshold
                results.append({
                    "id": self.chunks[idx]["id"],
                    "source": self.chunks[idx]["source"],
                    "title": self.chunks[idx]["title"],
                    "content": self.chunks[idx]["content"],
                    "relevance_score": round(score, 3)
                })

        return results

# Singleton instance
rag_index = KnowledgeBaseRAG()

if __name__ == "__main__":
    print(f"Indexed {len(rag_index.chunks)} chunks from knowledge base.")
    sample_query = "What is the return window for headphones and laptops?"
    res = rag_index.retrieve(sample_query)
    for r in res:
        print(f"[{r['relevance_score']}] {r['source']} -> {r['title']}")
