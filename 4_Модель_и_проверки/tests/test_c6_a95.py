"""С-6, строка A 95 (Р3.9-A95): НК ст. 609 п. 2, объект введён и выбыл в одном месяце, два варианта сложения долей."""
import pytest

from nk.gambling import tax as G


@pytest.mark.parametrize('c, r, overlap, total', [((1, 10), (1, 20), 259500.0, 519000.0),
                                                  ((1, 10), (1, 12), 129750.0, 389250.0),
                                                  ((1, 18), (1, 25), 129750.0, 389250.0)])
def test_a95_same_month_both_branches(c, r, overlap, total):
    assert G.quarter_tax('slot_machine', commission=c, retirement=r) == overlap
    assert G.quarter_tax('slot_machine', commission=c, retirement=r, same_month='overlap') == overlap
    assert G.quarter_tax('slot_machine', commission=c, retirement=r, same_month='sum') == total


def test_a95_other_months_not_affected():
    for sm in ('overlap', 'sum'):
        assert G.quarter_tax('slot_machine', commission=(1, 10), retirement=(2, 20), same_month=sm) == \
               G.quarter_tax('slot_machine', commission=(1, 10), retirement=(2, 20))
