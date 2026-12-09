import math

import pytest

from lexis.eval.metrics import hit_at_k, ndcg_at_k, reciprocal_rank


def test_reciprocal_rank_at_rank_3():
    assert reciprocal_rank(["a", "b", "c"], {"c"}) == pytest.approx(1 / 3)


def test_hit_at_k_boundary():
    assert hit_at_k(["a", "b", "c"], {"c"}, 2) == 0.0
    assert hit_at_k(["a", "b", "c"], {"c"}, 3) == 1.0


def test_nothing_relevant_retrieved():
    ranked = ["a", "b"]
    assert reciprocal_rank(ranked, {"z"}) == 0.0
    assert hit_at_k(ranked, {"z"}, 2) == 0.0
    assert ndcg_at_k(ranked, {"z"}, 2) == 0.0


def test_ndcg_perfect_ranking():
    assert ndcg_at_k(["a", "b", "x"], {"a", "b"}, 3) == pytest.approx(1.0)


def test_ndcg_single_relevant_at_rank_2():
    assert ndcg_at_k(["x", "a"], {"a"}, 2) == pytest.approx(1 / math.log2(3))


def test_no_relevant_items_defined_as_zero():
    assert ndcg_at_k(["a"], set(), 1) == 0.0