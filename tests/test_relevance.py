from lexis.eval.relevance import is_relevant


def test_match():
    assert is_relevant("This Agreement is governed by the laws of Delaware.", "governed by the laws of Delaware")


def test_no_match():
    assert not is_relevant("Payment is due in 30 days.", "governed by the laws of Delaware")


def test_case_and_punctuation_ignored():
    assert is_relevant("GOVERNED,  by the LAWS of Delaware!", "governed by the laws of delaware")


def test_empty_snippet_is_never_relevant():
    assert not is_relevant("anything", "")