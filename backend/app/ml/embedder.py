import logging
import math
import json
import uuid
import os
from pathlib import Path
from typing import Iterable
from uuid import UUID

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PayloadSchemaType, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

from app.config import settings

logger = logging.getLogger(__name__)
HF_CACHE_DIR = Path(__file__).resolve().parents[2] / ".hf-cache"
HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(HF_CACHE_DIR))
os.environ.setdefault("TRANSFORMERS_CACHE", str(HF_CACHE_DIR))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(HF_CACHE_DIR))
os.environ.setdefault("SENTENCE_TRANSFORMERS_HOME", str(HF_CACHE_DIR))


class VectorEmbedder:
    def __init__(self):
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.qdrant_available = False
        self._qdrant_warning_logged = False
        self._local_benchmark_cache = None
        try:
            self.model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
            self.loaded = True
        except Exception as exc:
            logger.warning("Embedding model unavailable in offline mode; using deterministic fallback vectors. %s", exc)
            self.model = None
            self.loaded = False

        try:
            self.qdrant = QdrantClient(
                url=settings.QDRANT_URL,
                api_key=settings.QDRANT_API_KEY,
                check_compatibility=False,
            )
        except Exception as exc:
            logger.error("Error connecting to Qdrant: %s", exc)
            self.qdrant = None

    def _ensure_qdrant_available(self) -> bool:
        if not self.qdrant:
            return False

        if self.qdrant_available:
            return True

        try:
            self.qdrant.get_collections()
            self.qdrant_available = True
            return True
        except Exception as exc:
            if not self._qdrant_warning_logged:
                logger.warning("Qdrant unavailable, using empty benchmark fallback. %s", exc)
                self._qdrant_warning_logged = True
            self.qdrant_available = False
            return False

    def embed_text(self, text: str) -> list[float]:
        if not self.loaded:
            return self._fallback_embed_text(text)
        return self.model.encode(text).tolist()

    def _fallback_embed_text(self, text: str) -> list[float]:
        values = [0.0] * 384
        if not text:
            return values

        for index, char in enumerate(text.lower()):
            slot = (ord(char) + index) % 384
            values[slot] += 1.0

        norm = math.sqrt(sum(value * value for value in values))
        if norm == 0:
            return values
        return [value / norm for value in values]

    def search_similar(self, text: str, clause_type: str, limit: int = 3) -> list[dict]:
        if not self._ensure_qdrant_available():
            return self._search_local_benchmarks(text, clause_type, limit)

        embedding = self.embed_text(text)

        try:
            from qdrant_client.http import models as rest
            query_filter = rest.Filter(
                must=[
                    rest.FieldCondition(
                        key="clause_type",
                        match=rest.MatchValue(value=clause_type),
                    )
                ]
            )

            if hasattr(self.qdrant, "search"):
                search_result = self.qdrant.search(
                    collection_name=self.collection_name,
                    query_vector=embedding,
                    query_filter=query_filter,
                    limit=limit,
                )
            else:
                query_response = self.qdrant.query_points(
                    collection_name=self.collection_name,
                    query=embedding,
                    query_filter=query_filter,
                    limit=limit,
                )
                search_result = getattr(query_response, "points", query_response)

            return [{"score": hit.score, "payload": hit.payload} for hit in search_result]
        except Exception as exc:
            logger.error("Error during qdrant search: %s", exc)
            return self._search_local_benchmarks(text, clause_type, limit)

    def _load_local_benchmarks(self) -> list[dict]:
        if self._local_benchmark_cache is not None:
            return self._local_benchmark_cache

        seed_path = Path(__file__).resolve().parents[2] / "ml_training" / "data" / "processed" / "benchmark_seed_cuad.json"
        if not seed_path.exists():
            self._local_benchmark_cache = []
            return self._local_benchmark_cache

        try:
            self._local_benchmark_cache = json.loads(seed_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Unable to load local benchmark seed fallback: %s", exc)
            self._local_benchmark_cache = []
        return self._local_benchmark_cache

    def _search_local_benchmarks(self, text: str, clause_type: str, limit: int = 3) -> list[dict]:
        candidates = [
            record
            for record in self._load_local_benchmarks()
            if record.get("clause_type") == clause_type
        ]
        if not candidates:
            return []

        query_tokens = set(self._tokenize_for_overlap(text))
        ranked = []
        for record in candidates:
            benchmark_text = record.get("benchmark_text") or record.get("text") or ""
            benchmark_tokens = set(self._tokenize_for_overlap(benchmark_text))
            if not benchmark_tokens:
                continue
            overlap = len(query_tokens & benchmark_tokens)
            union = len(query_tokens | benchmark_tokens) or 1
            score = overlap / union
            ranked.append(
                {
                    "score": round(score, 4),
                    "payload": {
                        "record_id": record.get("id"),
                        "clause_type": record.get("clause_type"),
                        "benchmark_text": benchmark_text,
                        "source": record.get("source", "local_seed_fallback"),
                        "tags": record.get("tags", []),
                        "contract_filename": record.get("contract_filename"),
                    },
                }
            )

        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked[:limit]

    def _tokenize_for_overlap(self, text: str) -> list[str]:
        cleaned = "".join(char.lower() if char.isalnum() else " " for char in text)
        return [token for token in cleaned.split() if len(token) > 2]

    def health_check(self) -> bool:
        return self._ensure_qdrant_available()

    def collection_exists(self) -> bool:
        if not self.qdrant:
            return False

        try:
            collections = self.qdrant.get_collections().collections
            return any(collection.name == self.collection_name for collection in collections)
        except Exception as exc:
            logger.error("Unable to inspect Qdrant collections: %s", exc)
            return False

    def ensure_collection(self, recreate: bool = False):
        if not self.qdrant:
            raise RuntimeError("Qdrant client is not configured")

        exists = self.collection_exists()

        if exists and recreate:
            self.qdrant.delete_collection(collection_name=self.collection_name)
            exists = False

        if exists:
            return

        self.qdrant.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE),
        )
        self._ensure_payload_indexes()

    def _ensure_payload_indexes(self):
        if not self.qdrant:
            raise RuntimeError("Qdrant client is not configured")

        self.qdrant.create_payload_index(
            collection_name=self.collection_name,
            field_name="clause_type",
            field_schema=PayloadSchemaType.KEYWORD,
            wait=True,
        )

    def count_points(self) -> int:
        if not self.qdrant:
            raise RuntimeError("Qdrant client is not configured")

        count_response = self.qdrant.count(
            collection_name=self.collection_name,
            exact=True,
        )
        return int(count_response.count)

    def get_collection_info(self) -> dict:
        if not self.qdrant:
            raise RuntimeError("Qdrant client is not configured")

        info = self.qdrant.get_collection(collection_name=self.collection_name)
        return {
            "collection_name": self.collection_name,
            "status": getattr(info, "status", None),
            "vectors_count": getattr(info, "vectors_count", None),
            "points_count": getattr(info, "points_count", None),
        }

    def _build_point(self, record: dict) -> PointStruct:
        text = record["text"]
        record_id = str(record.get("id") or uuid.uuid4())
        try:
            point_id = str(UUID(record_id))
        except Exception:
            point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, record_id))
        payload = {
            "record_id": record_id,
            "clause_type": record["clause_type"],
            "benchmark_text": record.get("benchmark_text", text),
            "source": record.get("source", "seed"),
            "tags": record.get("tags", []),
            "contract_filename": record.get("contract_filename"),
        }
        return PointStruct(
            id=point_id,
            vector=self.embed_text(text),
            payload=payload,
        )

    def _batched_points(self, records: Iterable[dict], batch_size: int) -> Iterable[list[PointStruct]]:
        batch = []
        for record in records:
            batch.append(self._build_point(record))
            if len(batch) >= batch_size:
                yield batch
                batch = []

        if batch:
            yield batch

    def upsert_benchmarks(
        self,
        records: list[dict],
        batch_size: int = 128,
        recreate: bool = False,
    ) -> int:
        if not self.qdrant:
            raise RuntimeError("Qdrant client is not configured")

        self.ensure_collection(recreate=recreate)

        if not records:
            return 0

        inserted = 0
        for points in self._batched_points(records, batch_size=batch_size):
            self.qdrant.upsert(
                collection_name=self.collection_name,
                points=points,
                wait=True,
            )
            inserted += len(points)

        return inserted


vector_embedder = VectorEmbedder()
