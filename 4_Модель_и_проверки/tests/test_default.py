import pytest
from nk.core.default import Variable, Conflict, NoRule


def make():
    v = Variable("ставка")
    v.rule("общее", priority=0)(lambda c: 10)
    v.rule("исключение", when=lambda c: c["льгота"], priority=1)(lambda c: 0)
    return v


def test_general():
    assert make()({"льгота": False}) == 10


def test_exception_wins():
    assert make().explain({"льгота": True}) == (0, "исключение")


def test_conflict():
    v = make()
    v.rule("второе", when=lambda c: c["льгота"], priority=1)(lambda c: 5)
    with pytest.raises(Conflict):
        v({"льгота": True})


def test_gap():
    v = Variable("x")
    v.rule("r", when=lambda c: False)(lambda c: 1)
    with pytest.raises(NoRule):
        v({})
