import os
import json
import logging
from typing import List, Dict, Any, Optional
import chromadb
from app.config import settings

logger = logging.getLogger("watchtower.vector_db")

class VectorDBManager:
    def __init__(self):
        os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
        self.client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        
        # 1. User Activity Anomaly Collection
        self.activity_collection = self.client.get_or_create_collection(
            name="user_activity_logs",
            metadata={"description": "IntraCapital Watchtower Anomaly Embeddings"}
        )

        # 2. Venture Intelligence Assets Collection
        self.asset_collection = self.client.get_or_create_collection(
            name="venture_assets",
            metadata={"description": "IntraCapital Enterprise Data Chunks"}
        )

        self.embedder = None
        self._init_embedder()

    def _init_embedder(self):
        try:
            from sentence_transformers import SentenceTransformer
            self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
            logger.info("SentenceTransformer embedding model loaded successfully.")
        except Exception as e:
            logger.warning(f"SentenceTransformer initialization warning: {e}. Fallback embedder will be used.")
            self.embedder = None

    def _get_embedding(self, text: str) -> List[float]:
        if self.embedder:
            try:
                emb = self.embedder.encode(text)
                return emb.tolist()
            except Exception as e:
                logger.error(f"Embedding error: {e}")
        
        import hashlib
        h = hashlib.sha256(text.encode()).digest()
        vec = [float(b) / 255.0 for b in h[:64]]
        while len(vec) < 384:
            vec.extend(vec[:384 - len(vec)])
        return vec

    # --- Watchtower Monitoring Methods ---
    def index_event(self, event_id: str, event_data: Dict[str, Any]):
        try:
            summary_text = (
                f"User: {event_data.get('user_id')} | Action: {event_data.get('action_type')} | "
                f"Element: {event_data.get('element')} | Category: {event_data.get('category')} | "
                f"Payload: {json.dumps(event_data.get('metadata', {}))} | Explanation: {event_data.get('explanation')}"
            )
            embedding = self._get_embedding(summary_text)

            metadata = {
                "user_id": str(event_data.get("user_id", "")),
                "action_type": str(event_data.get("action_type", "")),
                "category": str(event_data.get("category", "")),
                "timestamp": str(event_data.get("timestamp", ""))
            }

            self.activity_collection.upsert(
                ids=[event_id],
                embeddings=[embedding],
                documents=[summary_text],
                metadatas=[metadata]
            )
        except Exception as e:
            logger.error(f"Failed to index event {event_id} in ChromaDB: {e}")

    def find_similar_patterns(self, query_text: str, n_results: int = 3, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        try:
            count = self.activity_collection.count()
            if count == 0:
                return []

            query_embedding = self._get_embedding(query_text)
            where_clause = {"user_id": user_id} if user_id else None

            results = self.activity_collection.query(
                query_embeddings=[query_embedding],
                n_results=min(n_results, count),
                where=where_clause
            )

            similar_events = []
            if results and results.get("documents") and len(results["documents"]) > 0:
                docs = results["documents"][0]
                metas = results["metadatas"][0] if results.get("metadatas") else []
                distances = results["distances"][0] if results.get("distances") else []

                for i in range(len(docs)):
                    similar_events.append({
                        "document": docs[i],
                        "metadata": metas[i] if i < len(metas) else {},
                        "distance": float(distances[i]) if i < len(distances) else 0.0
                    })

            return similar_events
        except Exception as e:
            logger.error(f"Error querying ChromaDB: {e}")
            return []

    # --- Venture Asset Methods ---
    def index_venture_asset(self, asset_id: str, title: str, asset_type: str, content: str):
        try:
            embedding = self._get_embedding(f"{title} {asset_type} {content}")
            self.asset_collection.upsert(
                ids=[asset_id],
                embeddings=[embedding],
                documents=[content],
                metadatas=[{"title": title, "asset_type": asset_type}]
            )
        except Exception as e:
            logger.error(f"Failed to index venture asset {asset_id}: {e}")

    def search_venture_evidence(self, query: str, n_results: int = 3) -> List[Dict[str, Any]]:
        try:
            count = self.asset_collection.count()
            if count == 0:
                return []
            emb = self._get_embedding(query)
            res = self.asset_collection.query(query_embeddings=[emb], n_results=min(n_results, count))
            results = []
            if res and res.get("documents") and len(res["documents"]) > 0:
                for i in range(len(res["documents"][0])):
                    results.append({
                        "document": res["documents"][0][i],
                        "metadata": res["metadatas"][0][i] if res.get("metadatas") else {},
                        "distance": float(res["distances"][0][i]) if res.get("distances") else 0.0
                    })
            return results
        except Exception as e:
            logger.error(f"Asset evidence search error: {e}")
            return []

vector_db = VectorDBManager()
