from lexis.retrieve.search import rrf


def test_rrf_prefers_items_in_both_lists():
    assert rrf([[1, 2, 3], [3, 1, 4]], k=3)[:2] == [1, 3]


def test_rrf_handles_empty_list():
    assert rrf([[], [5, 6]], k=2) == [5, 6]