"""Immutable, offline cosine retrieval over a complete cached Jina snapshot."""

import hashlib
import json
import sqlite3
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from types import MappingProxyType

import numpy as np
from .request_timing import timed

from .privacy import redact_sensitive
from .vector_store import DIMENSION, Jina, NAMESPACES, namespaces_for


def _passage_key(text):
    # Keep the legacy Jina JSON serialization (including spaces) exactly.
    value = [Jina.model, "retrieval.passage", redact_sensitive(text)]
    return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()


def _normalized(value):
    try:
        vector = np.asarray(value, dtype=np.float64)
    except (ValueError, TypeError, OverflowError):
        raise ValueError("Invalid embedding vector") from None
    if vector.shape != (DIMENSION,) or not np.isfinite(vector).all():
        raise ValueError("Embedding dimension/nonfinite mismatch")
    # Scaling prevents overflow/underflow for finite, nonzero input vectors.
    scale = np.max(np.abs(vector))
    if scale == 0:
        raise ValueError("Zero embedding vector")
    vector = vector / scale
    return np.asarray(vector / np.linalg.norm(vector), dtype=np.float32)


_ATOMIC_TYPES = frozenset((str, int, float, bool, bytes, type(None)))


class _CopyPlan:
    """Precompute mutable branches; copy every container when hydrating a hit.

    Corpus records are JSON trees. Scalar fields can be shared safely, while
    dict/list copying can happen in C without deepcopy's per-scalar dispatch and
    memo bookkeeping. Unusual non-JSON fields retain deepcopy's isolation rules.
    The private template is never returned or modified.
    """

    __slots__ = ("_value", "_children", "_plain")

    def __init__(self, value):
        self._value = value
        self._plain = type(value) in (dict, list)
        self._children = ()
        if self._plain:
            items = value.items() if type(value) is dict else enumerate(value)
            self._children = tuple((key, _CopyPlan(child)) for key, child in items
                                   if type(child) not in _ATOMIC_TYPES)

    def copy(self):
        if not self._plain:
            return deepcopy(self._value)
        result = self._value.copy()
        for key, child in self._children:
            result[key] = child.copy()
        return result


class LocalVectorStore:
    """Load once with connect(); each search returns detached local records.

    Construction captures the supplied Snapshot. Neither reconnecting nor cache
    edits reload an active instance; build and connect a new instance to reload.
    """

    def __init__(self, snapshot, root):
        self._snapshot = deepcopy(snapshot)
        self._root = Path(root)
        self._groups = None
        self._copies = None

    @property
    def snapshot(self):
        return deepcopy(self._snapshot)

    def _cached(self, keys):
        directory = self._root / "data/app/cache"
        seed = directory / "jina_cache.json"
        if not seed.exists():
            seed = self._root / "data/processed/notification_experiment_v01/jina_cache.json"
        cached = {}
        if seed.exists():
            try:
                payload = json.loads(seed.read_text(encoding="utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError("Invalid embedding cache")
                cached = {key: payload[key] for key in keys if key in payload}
            except (OSError, ValueError):
                raise ValueError("Unreadable Jina JSON cache; query failed closed") from None
        missing = sorted(keys - cached.keys())
        database = directory / "jina_cache.sqlite3"
        if missing and database.exists():
            try:
                # Read only: never create a database or initialize its schema.
                with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
                    with db:
                        for start in range(0, len(missing), 500):
                            batch = missing[start:start + 500]
                            rows = db.execute("SELECT key, vector FROM embeddings WHERE key IN ("
                                              + ",".join("?" for _ in batch) + ")", batch)
                            for key, vector in rows:
                                cached[key] = json.loads(vector)
            except (sqlite3.Error, ValueError, OSError):
                raise ValueError("Unreadable Jina SQLite cache; query failed closed") from None
        if keys - cached.keys():
            raise ValueError("Incomplete Jina passage cache; query failed closed")
        return cached

    def connect(self):
        """Validate every passage before atomically publishing read-only matrices."""
        if self._groups is None:
            records = self._snapshot.records
            keys = [_passage_key(record["embedding_text"]) for record in records]
            cache = self._cached(set(keys))
            groups, copies = {}, {}
            for namespace in NAMESPACES.values():
                # Sorting before stable score sorting resolves ties at the K cutoff.
                indices = sorted((i for i, record in enumerate(records)
                                  if NAMESPACES[record["source_type"]] == namespace),
                                 key=lambda i: records[i]["chunk_id"])
                matrix = np.empty((len(indices), DIMENSION), dtype=np.float32)
                for row, index in enumerate(indices):
                    matrix[row] = _normalized(cache[keys[index]])
                    # Capture the same metadata contract as the remote adapter.
                    self._snapshot.metadata(records[index])
                # A bytes-backed array cannot have writeability re-enabled.
                matrix = np.frombuffer(matrix.tobytes(), dtype=np.float32).reshape(matrix.shape)
                groups[namespace] = (tuple(records[i] for i in indices), matrix)
                copies[namespace] = tuple(_CopyPlan(records[i]) for i in indices)
            self._copies = MappingProxyType(copies)
            self._groups = MappingProxyType(groups)
        return {"corpus_id": self._snapshot.corpus_id, "dimension": DIMENSION,
                "metric": "cosine", "status": {"ready": True},
                "counts": {ns: len(rows) for ns, (rows, _) in self._groups.items()}}

    def search(self, query_vector, plan, top_k=10):
        """Return the sorted union of top_k per allowed namespace, like PineconeStore."""
        namespaces = namespaces_for(plan)
        if type(top_k) is not int or not 1 <= top_k <= 100:
            raise ValueError("top_k outside demo bounds")
        with timed('vector.normalize_query'):
            query = _normalized(query_vector)
        if self._groups is None:
            raise ValueError("Connect to the complete local snapshot first")
        found = []
        for namespace in namespaces:
            with timed('vector.namespace.' + namespace):
                records, matrix = self._groups[namespace]
                with timed('vector.cosine_scores'):
                    scores = matrix @ query
                with timed('vector.sort_select'):
                    indices = np.argsort(-scores, kind='stable')[:top_k]
                with timed('vector.hydrate'):
                    for index in indices:
                        found.append((self._copies[namespace][index].copy(), float(scores[index])))
        with timed('vector.merge_sort'):
            return sorted(found, key=lambda pair: (-pair[1], pair[0]["chunk_id"]))
