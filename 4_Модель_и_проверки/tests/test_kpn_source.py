from datetime import date
import pytest
from nk.kpn import source as S


def test_source_tax():
    assert S.source_tax('remuneration', 1000) == 150 and S.source_tax('winnings', 1000) == 150
    assert S.source_tax('remuneration', 1000, exemption=11) == 0
    assert S.source_tax('remuneration', -5) == 0
    with pytest.raises(ValueError):
        S.source_tax('dividends', 1)
    with pytest.raises(KeyError):
        S.source_tax('winnings', 1, exemption=20)
    assert len(S.SOURCE_EXEMPT) == 19
    assert S.source_tax('remuneration', 1_000_000_000, exemption=19) == 0
    assert S.source_tax('remuneration', 1_000_000_000, exemption=19, year=2027) == 150_000_000


def test_deadlines_and_refund():
    assert S.transfer_deadline(date(2026, 1, 31)) == date(2026, 2, 25)
    assert S.return_deadline(date(2026, 3, 31)) == date(2026, 5, 15) and S.return_deadline(date(2026, 12, 31)) == date(2027, 2, 15)
    assert S.must_withhold()
    assert S.depository_receipts_refund(100, True) == 100 and S.depository_receipts_refund(100, False) == 0 and S.depository_receipts_refund(100, True, False) == 0
