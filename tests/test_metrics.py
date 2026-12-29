import math

import pytest

from rag import metrics, stats
from rag.pipeline import cap_per_doc
from rag.retrieve import Passage, rrf, tokenize

F1 = ("A", (100, 200))
F2 = ("B", (0, 50))


def P(doc, s, e, tok=100):
    return (doc, s, e, tok)


def test_perfect_ranking():
    m = metrics.score_query([P("A", 90, 210), P("B", 0, 60)], [F1, F2])
    assert m["recall@1"] == 0.5 and m["recall@5"] == 1.0
    assert m["all@5"] == 1.0 and m["mrr@10"] == 1.0
    assert m["ndcg@10"] == pytest.approx(1.0)


def test_duplicate_passage_earns_no_gain():
    ranked = [P("A", 90, 210), P("A", 80, 205), P("B", 0, 60)]
    m = metrics.score_query(ranked, [F1, F2])
    ideal = 1 + 1 / math.log2(3)
    assert m["ndcg@10"] == pytest.approx((1 + 1 / math.log2(4)) / ideal)


def test_wrong_doc_and_partial_cover():
    m = metrics.score_query([P("B", 100, 200), P("A", 100, 140)], [F1])
    assert m["recall@10"] == 0.0 and m["mrr@10"] == 0.0
    assert m["doc_recall@10"] == 1.0


def test_token_budget_stops_before_overflow():
    ranked = [P("X", 0, 1, 1500), P("A", 100, 200, 600)]
    m = metrics.score_query(ranked, [F1])
    assert m["recall@1024tok"] == 0.0
    assert m["recall@2048tok"] == 0.0  # 1500 + 600 > 2048
    assert m["recall@10"] == 1.0


def test_repeated_evidence_is_deduplicated():
    m = metrics.score_query([P("A", 100, 200)], [F1, F1])
    assert m["recall@1"] == 1.0


def test_doc_ndcg_rolls_up_chunks():
    ranked = [P("x", 0, 1), P("x", 1, 2), P("y", 0, 1)]
    m = metrics.doc_ndcg(ranked, {"y"})
    assert m["mrr@10"] == 0.5
    assert m["ndcg@10"] == pytest.approx(1 / math.log2(3))


def test_rrf_order_and_ties():
    fused = rrf([[1, 2, 3], [3, 1]], k=60)
    assert [c for c, _ in fused] == [1, 3, 2]
    assert rrf([[5], [4]])[0][0] == 4  # tie broken by id


def _p(cid, doc):
    return Passage(cid, doc, "", None, None, 0, 1, 1, "")


def test_cap_per_doc_moves_overflow_back():
    ps = [_p(1, "a"), _p(2, "a"), _p(3, "a"), _p(4, "b")]
    assert [p.chunk_id for p in cap_per_doc(ps, 2)] == [1, 2, 4, 3]


def test_tokenize_drops_stopwords():
    assert tokenize("Who is the CEO of OpenAI?") == ["ceo", "openai"]


def test_mcnemar_exact():
    a = [1] * 10 + [0] * 10
    b = [1] * 10 + [1] * 10
    r = stats.mcnemar(a, b)
    assert (r["only_a"], r["only_b"]) == (0, 10)
    assert r["p"] == pytest.approx(2 / 2 ** 10)
    assert stats.mcnemar([1, 0], [1, 0])["p"] == 1.0


def test_paired_bootstrap_sign_and_null():
    a = [0.0] * 200
    b = [1.0] * 100 + [0.0] * 100
    r = stats.paired_bootstrap(a, b, n=2000)
    assert r["diff"] == pytest.approx(0.5) and r["p"] < 0.01
    assert r["lo"] > 0
    same = stats.paired_bootstrap(a, a, n=2000)
    assert same["diff"] == 0 and same["p"] == 1.0


def test_bootstrap_ci_contains_mean():
    m, lo, hi = stats.bootstrap_ci([0, 1] * 50)
    assert lo < m == 0.5 < hi


def test_weighted_rrf_prefers_heavier_list():
    fused = rrf([[1, 2], [2, 1]], k=60, weights=[2.0, 1.0])
    assert fused[0][0] == 1


def test_embedder_prefix_and_model_for():
    from rag.embed import Embedder, model_for
    assert model_for("multihop/fixed+embgemma") == "embeddinggemma"
    assert model_for("multihop/fixed") == "nomic-embed-text"
    e = Embedder.__new__(Embedder)
    e.model = "embeddinggemma"
    assert e._prefixed(["x"], "query") == ["task: search result | query: x"]
    e.model = "nomic-embed-text"
    assert e._prefixed(["x"], "document") == ["search_document: x"]
