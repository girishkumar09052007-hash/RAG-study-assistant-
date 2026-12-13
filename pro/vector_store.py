"""
Vector Store Module
Handles batch embedding generation, hybrid semantic + keyword search, and local persistence.
"""

import os
import re
import pickle
from typing import List, Dict, Optional, Union
import numpy as np
from sentence_transformers import SentenceTransformer


class VectorStore:
    """Manage vector embeddings, document metadata, and similarity search"""

    def __init__(
        self,
        collection_name: str = "syllabus_docs",
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        persist_directory: str = "./vector_db",
    ):
        """
        Initialize vector store.

        Args:
            collection_name: Name of collection
            embedding_model: Sentence transformer model name
            persist_directory: Directory to persist database
        """
        self.collection_name = collection_name
        self.embedding_model_name = embedding_model
        self.persist_directory = persist_directory

        print(f"Loading embedding model: {embedding_model}")
        self.embedding_model = SentenceTransformer(embedding_model)

        os.makedirs(persist_directory, exist_ok=True)
        self.db_path = os.path.join(persist_directory, f"{collection_name}.pkl")

        if os.path.exists(self.db_path):
            self._load_collection()
            print(f"✓ Loaded existing collection: {collection_name} ({len(self.documents)} chunks)")
        else:
            self.embeddings: List[List[float]] = []
            self.documents: List[str] = []
            self.metadatas: List[Dict] = []
            self.ids: List[str] = []
            print(f"✓ Created new collection: {collection_name}")

    def _save_collection(self) -> None:
        """Save collection to disk atomically."""
        data = {
            "embeddings": self.embeddings,
            "documents": self.documents,
            "metadatas": self.metadatas,
            "ids": self.ids,
        }
        tmp_path = f"{self.db_path}.tmp"
        with open(tmp_path, "wb") as f:
            pickle.dump(data, f)
        os.replace(tmp_path, self.db_path)

    def _load_collection(self) -> None:
        """Load collection from disk."""
        try:
            with open(self.db_path, "rb") as f:
                data = pickle.load(f)
            self.embeddings = data.get("embeddings", [])
            self.documents = data.get("documents", [])
            self.metadatas = data.get("metadatas", [])
            self.ids = data.get("ids", [])
        except Exception as e:
            print(f"⚠ Failed to load {self.db_path}, starting fresh: {e}")
            self.embeddings = []
            self.documents = []
            self.metadatas = []
            self.ids = []

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text string."""
        embedding = self.embedding_model.encode(text, convert_to_numpy=True, show_progress_bar=False)
        return embedding.tolist()

    def _remove_indices(self, indices_to_remove: set) -> None:
        """Remove entries at given indices in-place."""
        if not indices_to_remove:
            return
        self.embeddings = [v for i, v in enumerate(self.embeddings) if i not in indices_to_remove]
        self.documents = [v for i, v in enumerate(self.documents) if i not in indices_to_remove]
        self.metadatas = [v for i, v in enumerate(self.metadatas) if i not in indices_to_remove]
        self.ids = [v for i, v in enumerate(self.ids) if i not in indices_to_remove]

    def add_documents(
        self,
        chunks: Union[List[Dict[str, any]], List[str]],
        metadatas: Optional[List[Dict[str, any]]] = None,
        replace_source: bool = True,
    ) -> int:
        """
        Add document chunks to vector store.

        Supports both `add_documents(chunks)` (list of dicts with 'text' and 'metadata')
        and `add_documents(texts, metadatas)`.

        Returns:
            Number of chunks added.
        """
        if not chunks:
            print("⚠ No chunks to add")
            return 0

        if metadatas is not None:
            normalized_chunks = []
            for idx, (text, meta) in enumerate(zip(chunks, metadatas)):
                meta_copy = dict(meta or {})
                if "chunk_id" not in meta_copy:
                    src = meta_copy.get("source", "doc")
                    page = meta_copy.get("page", 1)
                    meta_copy["chunk_id"] = f"{src}_p{page}_c{idx}"
                normalized_chunks.append({"text": text, "metadata": meta_copy})
            chunks = normalized_chunks

        valid_chunks = [c for c in chunks if isinstance(c, dict) and str(c.get("text", "")).strip()]
        if not valid_chunks:
            print("⚠ No valid non-empty chunks to add")
            return 0

        if replace_source:
            incoming_sources = {
                c.get("metadata", {}).get("source")
                for c in valid_chunks
                if c.get("metadata", {}).get("source")
            }
            if incoming_sources:
                to_remove = {
                    i
                    for i, meta in enumerate(self.metadatas)
                    if meta.get("source") in incoming_sources
                }
                if to_remove:
                    self._remove_indices(to_remove)

        texts = [c["text"] for c in valid_chunks]
        chunk_metadatas = [dict(c.get("metadata", {})) for c in valid_chunks]
        ids = [
            m.get("chunk_id") or f"{m.get('source', 'doc')}_c{len(self.documents) + i}"
            for i, m in enumerate(chunk_metadatas)
        ]

        print(f"Generating embeddings for {len(texts)} chunks...")
        emb_array = self.embedding_model.encode(
            texts, batch_size=32, convert_to_numpy=True, show_progress_bar=False
        )
        embeddings = emb_array.tolist()

        self.embeddings.extend(embeddings)
        self.documents.extend(texts)
        self.metadatas.extend(chunk_metadatas)
        self.ids.extend(ids)

        self._save_collection()
        print(f"✓ Added {len(texts)} chunks to vector database")
        return len(texts)

    @staticmethod
    def _tokenize(text: str) -> set:
        return set(re.findall(r"[a-z0-9]+", text.lower()))

    def search(
        self,
        query: str,
        top_k: int = 3,
        source_filter: Optional[str] = None,
    ) -> List[Dict[str, any]]:
        """
        Search for similar documents using vectorized cosine similarity + keyword overlap boost.

        Args:
            query: Search query
            top_k: Number of results to return
            source_filter: Optional source filename to restrict search

        Returns:
            List of matching documents with metadata and native float scores
        """
        if not self.embeddings or not query or not query.strip():
            return []

        if source_filter and source_filter.lower() != "all":
            candidate_indices = [
                i for i, m in enumerate(self.metadatas) if m.get("source") == source_filter
            ]
        else:
            candidate_indices = list(range(len(self.documents)))

        if not candidate_indices:
            return []

        query_emb = np.asarray(self.generate_embedding(query), dtype=np.float32)
        query_norm = float(np.linalg.norm(query_emb))
        if query_norm == 0.0:
            return []

        cand_matrix = np.asarray([self.embeddings[i] for i in candidate_indices], dtype=np.float32)
        cand_norms = np.linalg.norm(cand_matrix, axis=1)
        denom = cand_norms * query_norm
        cosine_scores = np.where(denom > 0, (cand_matrix @ query_emb) / denom, 0.0)

        query_tokens = self._tokenize(query)
        scored_results = []
        for pos, doc_idx in enumerate(candidate_indices):
            cos_sim = float(cosine_scores[pos])
            lex_boost = 0.0
            if query_tokens:
                doc_tokens = self._tokenize(self.documents[doc_idx])
                if doc_tokens:
                    overlap = len(query_tokens & doc_tokens) / len(query_tokens)
                    lex_boost = 0.08 * overlap

            combined = max(0.0, min(1.0, cos_sim + lex_boost))
            scored_results.append((doc_idx, combined, cos_sim))

        scored_results.sort(key=lambda x: x[1], reverse=True)
        top_results = scored_results[: max(1, int(top_k))]

        formatted_results = []
        for doc_idx, score, cos_sim in top_results:
            formatted_results.append({
                "text": self.documents[doc_idx],
                "metadata": self.metadatas[doc_idx],
                "distance": float(1.0 - max(0.0, min(1.0, cos_sim))),
                "relevance_score": float(score),
            })

        return formatted_results

    def get_source_chunks(self, source_name: str, limit: int = 8) -> List[Dict[str, any]]:
        """Return representative chunks from a specific source document."""
        matches = [
            {
                "text": self.documents[i],
                "metadata": self.metadatas[i],
                "distance": 0.0,
                "relevance_score": 1.0,
            }
            for i, m in enumerate(self.metadatas)
            if m.get("source") == source_name
        ]
        if len(matches) <= limit:
            return matches
        step = len(matches) / limit
        return [matches[int(i * step)] for i in range(limit)]

    def get_sources(self) -> List[Dict[str, any]]:
        """Return indexed sources with chunk counts and page counts."""
        summary: Dict[str, Dict[str, any]] = {}
        for meta in self.metadatas:
            src = meta.get("source", "Unknown")
            if src not in summary:
                summary[src] = {
                    "source": src,
                    "chunks": 0,
                    "pages": set(),
                    "is_sample": src.startswith("sample_"),
                    "topic": meta.get("topic"),
                }
            summary[src]["chunks"] += 1
            if meta.get("page") is not None:
                summary[src]["pages"].add(meta["page"])

        sources_list = []
        for src, info in summary.items():
            sources_list.append({
                "source": info["source"],
                "chunks": int(info["chunks"]),
                "pages": len(info["pages"]),
                "is_sample": bool(info["is_sample"]),
                "topic": info["topic"],
            })
        sources_list.sort(key=lambda x: (x["is_sample"], x["source"].lower()))
        return sources_list

    def delete_source(self, source_name: str) -> int:
        """Delete all chunks belonging to a specific source document."""
        to_remove = {
            i for i, meta in enumerate(self.metadatas) if meta.get("source") == source_name
        }
        if not to_remove:
            return 0
        self._remove_indices(to_remove)
        if self.documents:
            self._save_collection()
        elif os.path.exists(self.db_path):
            os.remove(self.db_path)
        print(f"✓ Removed {len(to_remove)} chunks for source: {source_name}")
        return len(to_remove)

    def get_stats(self) -> Dict[str, any]:
        """Get vector store statistics."""
        sources = self.get_sources()
        return {
            "collection_name": self.collection_name,
            "total_chunks": int(len(self.documents)),
            "total_sources": int(len(sources)),
            "embedding_model": int(self.embedding_model.get_sentence_embedding_dimension()),
            "embedding_model_name": self.embedding_model_name,
            "persist_directory": self.persist_directory,
        }

    def clear_collection(self) -> None:
        """Clear all documents from collection."""
        self.embeddings = []
        self.documents = []
        self.metadatas = []
        self.ids = []

        if os.path.exists(self.db_path):
            os.remove(self.db_path)

        print(f"✓ Cleared collection: {self.collection_name}")


if __name__ == "__main__":
    vs = VectorStore()
    print(f"Vector Store initialized: {vs.get_stats()}")
