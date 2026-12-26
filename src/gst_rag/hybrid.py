"""Bounded keyword/dense candidate fusion; no provider calls or score mixing."""

import math


HYBRID_MODES = {"hybrid", "hybrid_jina", "hybrid_local"}
PINECONE_MODES = {"pinecone", "hybrid"}
DENSE_MODES = {"jina", "pinecone", "local"} | HYBRID_MODES
RETRIEVERS = {"bm25"} | DENSE_MODES
CANDIDATE_LIMIT = 40
RRF_K = 60


def keyword_candidates(records, scores, limit=CANDIDATE_LIMIT):
    """Exclude zero-overlap chunks rather than assigning arbitrary keyword ranks."""
    if len(records) != len(scores) or not all(math.isfinite(s) for s in scores):
        raise ValueError("Invalid keyword scores")
    indexes = sorted((i for i, score in enumerate(scores) if score > 0),
                     key=lambda i: (-scores[i], records[i]["chunk_id"]))
    return [records[i] for i in indexes[:limit]]


def reciprocal_rank_fusion(keyword, dense, *, k=RRF_K, limit=CANDIDATE_LIMIT):
    """Equal-weight RRF, 1-based ranks, stable ties, one vote per branch/chunk.

    RRF values are ranking scores, never probabilities of answer correctness.
    Inputs must already be access-filtered and hydrated from the active corpus.
    """
    if type(k) is not int or k < 1 or type(limit) is not int or limit < 1:
        raise ValueError("Invalid fusion bounds")
    records, ranks = {}, {}
    counts = {}
    for branch, candidates in (("keyword", keyword), ("dense", dense)):
        seen = set()
        for record in candidates:
            chunk_id = record["chunk_id"]
            if chunk_id in seen:
                continue
            seen.add(chunk_id)
            rank = len(seen)
            records.setdefault(chunk_id, record)
            ranks.setdefault(chunk_id, {})[branch] = rank
        counts[branch] = len(seen)
    scores = {chunk_id: sum(1 / (k + rank) for rank in branches.values())
              for chunk_id, branches in ranks.items()}
    ordered = sorted(records, key=lambda chunk_id: (
        -scores[chunk_id], min(ranks[chunk_id].values()), chunk_id))[:limit]
    return [records[chunk_id] for chunk_id in ordered], {
        "method": "reciprocal_rank_fusion", "rank_constant": k,
        "candidate_limit": limit, "keyword_candidates": counts["keyword"],
        "dense_candidates": counts["dense"], "union_candidates": len(records),
        "fused_candidates": len(ordered),
        "ranked": [{"chunk_id": chunk_id, "keyword_rank": ranks[chunk_id].get("keyword"),
                    "dense_rank": ranks[chunk_id].get("dense"), "rrf_score": scores[chunk_id]}
                   for chunk_id in ordered],
    }
