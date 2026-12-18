"""Тесты НК ст. 332."""
import pytest
from nk.kpn2 import cfc_status as c


def test_treaty_and_rate():
    assert c.treaty_exclusion(True, 0.16) and not c.treaty_exclusion(True, 0.15) and not c.treaty_exclusion(False, 0.30)
    assert c.nominal_rate([0.10, 0.05]) == pytest.approx(0.15) and c.nominal_rate([], progressive_top=0.35) == 0.35
    assert c.nominal_rate([0.1], progressive_top=0.35) == pytest.approx(0.45)        # К-1.14: было 0,35 (ставка второго уровня отбрасывалась)


def test_k1_14_nominal_rate_scale_and_levels():
    """К-1.14. НК ст. 332 п. 3 пп. 15) ч. 2 (sources/nk/st_0332.txt, строка 60): «если в налоговом законодательстве иностранного государства установлена
    прогрессивная шкала ставок налогообложения, то в качестве номинальной ставки налога на прибыль принимается верхний уровень ставки налога на прибыль»;
    ч. 3 (строка 61): «В случае если система налогообложения иностранного государства предусматривает несколько налоговых уровней, включая национальные,
    федеральные, кантональные, местные, региональные, муниципальные, коммунальные, провинциальные, штатовские, префектурные и прочие территориальные налоги
    на прибыль, то номинальная ставка налога на прибыль рассчитывается как сумма соответствующих ставок налогов на прибыль». Государственный текст
    (sources/nk2025_kaz.txt, строки 5801-5802): «мөлшерлемесінің жоғарғы деңгейі пайда салығының номиналды мөлшерлемесі ретінде қабылданады»,
    «пайда салығының номиналды мөлшерлемесі пайда салығының тиісті мөлшерлемелерінің сомасы ретінде есептеледі». Шкала на одном уровне и ставка
    другого уровня: сумма верхней ставки шкалы и ставок остальных уровней."""
    assert c.nominal_rate([0.05], progressive_top=0.30) == pytest.approx(0.35)          # было 0,30
    assert c.nominal_rate([], progressive_top=0.30) == 0.30 and c.nominal_rate([0.30]) == 0.30
    assert c.nominal_rate([0.05, 0.02], progressive_top=0.10) == pytest.approx(0.17)
    # следствие для исключения по п. 1 пп. 1) (порог 75% от 20% = 15%): шкала до 0,12 и местный налог 0,05
    assert not c.treaty_exclusion(True, 0.12) and c.treaty_exclusion(True, c.nominal_rate([0.05], progressive_top=0.12))


def test_ownership():
    assert c.constructive_ownership(0.10, 0.10, 0.05) == pytest.approx(0.25)
    assert c.controlled_person(True, 0, False) and c.controlled_person(False, 0.51, False) and not c.controlled_person(False, 0.50, False) and c.controlled_person(False, 0, True)


def test_effective_rate():
    assert c.effective_rate_one_period(30, 20, 400) == pytest.approx(0.05)
    assert c.effective_rate_one_period(10, 20, 0) is None
    assert c.effective_rate([(30, 20, 400), (10, 10, 100), (0, 0, -50)]) == pytest.approx((0.05 + 0.10) / 2)
    assert c.effective_rate([(1, 1, -1)]) is None
    assert c.effective_rate([(10, 10, 100)] * 4) == pytest.approx(0.1)


def test_status():
    assert c.total_income_for_threshold(1000, 300) == 700 and c.total_income_for_threshold(1000, 300, False) == 1000
    assert c.small_exclusion(True, 195 * 4325 - 1) and not c.small_exclusion(True, 195 * 4325) and not c.small_exclusion(False, 1)
    base = dict(legal_entity_or_other_form=True, treaty_excluded=False, resident_share_constructive=0.25, resident_controls=False, effective_rate_value=0.09, haven_registered=False)
    assert c.is_cfc(**base)
    assert not c.is_cfc(**{**base, 'resident_share_constructive': 0.24})
    assert c.is_cfc(**{**base, 'resident_share_constructive': 0.0, 'resident_controls': True})
    assert not c.is_cfc(**{**base, 'effective_rate_value': 0.10})
    assert c.is_cfc(**{**base, 'effective_rate_value': 0.50, 'haven_registered': True})
    assert not c.is_cfc(**{**base, 'treaty_excluded': True}) and not c.is_cfc(**{**base, 'legal_entity_or_other_form': False})
    assert not c.is_cfc(**{**base, 'loss_in_approved_statements': True}) and not c.is_cfc(**{**base, 'small_not_haven': True})
    assert c.pe_of_cfc(True, None) and c.pe_of_cfc(False, 0.09) and not c.pe_of_cfc(False, 0.10) and not c.pe_of_cfc(True, None, small_not_haven=True)
    assert not c.pe_of_cfc(True, None, loss=True) and not c.pe_of_cfc(True, None, created_by_cfc_like_person=False)


def test_passive():
    assert c.passive_income({'dividends': 100, 'royalty': 50, 'other': 999}, 1000) == 150
    assert c.is_main_activity(501, 1000) and not c.is_main_activity(500, 1000) and not c.is_main_activity(1, 0)
    assert c.passive_share(150, 1000) == 0.15 and c.passive_share(150, 1000, haven_registered=True) is None and c.passive_share(1, 0) is None


def test_consolidated_group_member():
    from nk.kpn2.cfc_status import consolidated_group_member as g
    assert g(False, True)
    assert not g(True, True) and not g(False, False)
    assert not g(False, True, indirectly_via_other_resident=True)
    assert not g(False, True, is_other_resident_directly_owned=True)



def test_close_relatives_and_person():
    from nk.kpn2.cfc_status import is_close_relative, is_person_art332
    assert is_close_relative('spouse_sibling') and is_close_relative('dependant')
    assert not is_close_relative('cousin')
    assert is_person_art332(True, False, False) and not is_person_art332(False, False, False)


def test_consolidated_rate_inputs_b2_10():
    from nk.kpn2 import cfc_status as c
    assert c.effective_rate_one_period(25_000_000, 25_000_000, 100_000_000) == 0.25
    p, t = c.consolidated_rate_inputs(100_000_000, 25_000_000, subsidiaries_profit=90_000_000, subsidiaries_current_tax=25_000_000)
    assert (p, t) == (10_000_000, 0)
    assert c.effective_rate_one_period(t, t, p) == 0
    # внутригрупповая прибыль уменьшает исключаемую сумму; условие «учитывает» не выполнено: без пересчёта
    assert c.consolidated_rate_inputs(100, 25, 90, 10, 5, 20) == (100 - 80 - 5, 5)
    assert c.consolidated_rate_inputs(100, 25, 90, profit_includes_them=False, tax_includes_them=False) == (100, 25)


def test_effective_rate_fork_g2_29():
    from nk.kpn2 import cfc_status as c
    per = [(0, 0, -5), (24, 24, 100), (0, 0, 100)]   # 2026 прибыль есть, налог 0 (ставка 0%)
    assert c.effective_rate([(0, 0, -5), (24, 24, 100), (0, 0, 0)]) == pytest.approx(0.24)   # 2026 прибыли нет: один период
    assert c.effective_rate(per) == 0.12
    assert c.effective_rate(per, reading='B') == pytest.approx(0.08)
    assert c.is_cfc(True, False, 0.3, False, c.effective_rate(per, reading='B'), False) and not c.is_cfc(True, False, 0.3, False, c.effective_rate(per), False)
