"""М-1 часть 41 (исполнитель 15; обязательный список аудитора 5, № 52-54, 59-61): «неизвестно» в выгодах, не признаваемых доходом (НК ст. 238 п. 1-2),
и в ставках КПН по видам деятельности (ст. 357 п. 2-3, ст. 15 п. 1, 4, ст. 16 п. 2).
Каждая функция _3vl сверяется с исходной полным перебором доопределений незаданных фактов."""
from itertools import product

import pytest

from nk.core.tri import UNKNOWN
from nk.kpn import non_income as N, rates as R

TF = (True, False)


def _check(fn3, fn, fixed: dict, facts: dict, adapt=None):
    """Полный перебор: каждый факт задан одним из своих значений или UNKNOWN. Вариант _3vl обязан дать известный исход тогда и только тогда, когда
    исходная функция даёт один исход на всех доопределениях незаданных фактов, и этот исход обязан совпасть. Возвращает (число сочетаний, число UNKNOWN)."""
    names = list(facts)
    n = unk = 0
    for vals in product(*[facts[k] + (UNKNOWN,) for k in names]):
        given = dict(zip(names, vals))
        unknown = [k for k in names if given[k] is UNKNOWN]
        outs = set()
        for comp in product(*[facts[k] for k in unknown]):
            kw = dict(given, **dict(zip(unknown, comp)))
            outs.add(fn(**fixed, **(adapt(kw) if adapt else kw)))
        got = fn3(**fixed, **given)
        if len(outs) == 1:
            assert got is not UNKNOWN and got == next(iter(outs)), (fixed, given, got, outs)
        else:
            assert got is UNKNOWN, (fixed, given, got, outs)
            unk += 1
        n += 1
    return n, unk


def _no_limit(kw):
    """«Установлено, что предела нет»: False в варианте _3vl, None в исходной функции."""
    return {k: (None if (k in ('limit', 'original_cost') and v is False) else v) for k, v in kw.items()}


def test_238_not_income_unknown_part41():
    # НК ст. 238 п. 1 пп. 11): устранение недостатков по гарантии не доход, «если условиями сделки предусмотрено предоставление гарантии качества»
    assert N.not_income_3vl('238/1/11', 1_000_000, condition_met=True) == 0.0
    assert N.not_income_3vl('238/1/11', 1_000_000, condition_met=False) == 1_000_000
    assert N.not_income_3vl('238/1/11', 1_000_000) is UNKNOWN                     # исходная функция дала бы 0
    assert N.not_income_3vl('238/1/1', 1_000_000) == 0.0                          # вид без оговорки: факты не нужны
    # Е4-22 п. 1: пп. 2), 6), 10) п. 1 несут предел или условие в самом тексте: без фактов исход не известен
    assert N.not_income_3vl('238/1/10', 1_000_000) is UNKNOWN                     # до правки 0.0
    assert N.not_income_3vl('238/1/10', 1_000_000, condition_met=True, limit=400_000) == 600_000
    assert N.not_income_3vl('238/1/10', 1_000_000, condition_met=True) is UNKNOWN # предел (сумма уменьшения стоимостного баланса) не задан
    assert N.not_income_3vl('238/1/10', 1_000_000, condition_met=True, limit=False) == 0.0
    assert N.not_income_3vl('238/1/2', 1_000_000) is UNKNOWN and N.not_income_3vl('238/1/2', 1_000_000, True, 800_000) == 200_000
    assert N.not_income_3vl('238/1/6', 216_260) is UNKNOWN                        # не задано, превышает ли единица 5 МРП
    assert N.not_income_3vl('238/1/6', 216_260, condition_met=False) == 216_260 and N.not_income_3vl('238/1/6', 216_250, condition_met=True) == 0.0
    assert N.not_income_3vl('238/1/14', 1_000_000) == 0.0                         # вне модели
    assert N.not_income_3vl('238/1/19', 1_000_000, year=2029) == 1_000_000        # срок подпункта истёк: вся сумма при любых фактах
    assert N.not_income_3vl('238/1/19', 1_000_000, year=2028) is UNKNOWN
    # К-1.1: НК ст. 848 п. 2 пп. 4): «подпункт 18) пункта 1 статьи 238 ... действуют до 1 января 2030 года»
    assert N.not_income_3vl('238/1/18', 1_000_000, year=2030) == 1_000_000        # срок истёк: вся сумма при любых фактах
    assert N.not_income_3vl('238/1/18', 1_000_000, year=2029) is UNKNOWN          # действует: условие перечня не задано
    assert N.not_income_3vl('238/1/11', 0.0) == 0.0
    assert N.not_income_3vl('238/1/11', None, condition_met=True) is UNKNOWN
    # п. 2 пп. 3): инвестиционные доходы «в пределах средств, направленных на увеличение резерва»
    assert N.not_income_3vl('238/2/3', 1_000_000, condition_met=True, limit=600_000) == 400_000
    assert N.not_income_3vl('238/2/3', 1_000_000, condition_met=True) is UNKNOWN          # предел не задан: исходная функция дала бы 0
    assert N.not_income_3vl('238/2/3', 1_000_000, condition_met=True, limit=False) == 0.0
    assert N.not_income_3vl('238/2/3', 1_000_000, condition_met=False) == 1_000_000       # условие не выполнено: предел не нужен
    with pytest.raises(KeyError):
        N.not_income_3vl('238/3/1', 1.0)
    total = unknown = 0
    for key, amount, year in product(sorted(N.NON_INCOME_KPN), (0.0, 1_000.0), (2026, 2029, 2030)):
        fixed = {'key': key, 'amount': amount, 'year': year}
        if key in N.LIMIT_KEYS_238:      # предел назван в тексте подпункта: это факт
            n, u = _check(N.not_income_3vl, N.not_income, fixed, {'condition_met': TF, 'limit': (False, 0.0, 400.0, 1_000.0)}, adapt=_no_limit)
        else:                            # предела в тексте подпункта нет: неизвестным бывает только условие
            n, u = _check(N.not_income_3vl, N.not_income, fixed, {'condition_met': TF})
            assert N.not_income_3vl(key, amount, True, 400.0, year) == N.not_income(key, amount, True, 400.0, year)
        total, unknown = total + n, unknown + u
    assert total == (33 * 4 * 3 + 5 * 4 * 15) // 2 * 3 and unknown > 0      # Е4-22 п. 1: видов с пределом в тексте пять (добавлены пп. 2), 10) п. 1)


def test_238_ifrs_value_change_unknown_part41():
    # НК ст. 238 п. 1 пп. 8) абз. 2: «кроме подлежащего получению (полученного) от другого лица»
    assert N.ifrs_value_change_income_3vl(1_000_000, income_from_other_person=False) == 0.0
    assert N.ifrs_value_change_income_3vl(1_000_000, income_from_other_person=True) == 1_000_000
    assert N.ifrs_value_change_income_3vl(1_000_000) is UNKNOWN                                    # исходная функция дала бы 0
    assert N.ifrs_value_change_income_3vl(1_000_000, asset_from_other_person=True) is UNKNOWN      # в русском тексте решает другой факт
    assert N.ifrs_value_change_income_3vl(1_000_000, 'kaz', asset_from_other_person=True) == 0.0
    assert N.ifrs_value_change_income_3vl(1_000_000, 'kaz') is UNKNOWN                             # исходная функция дала бы 1 000 000
    assert N.ifrs_value_change_income_3vl(0.0) == 0.0
    assert N.ifrs_value_change_income_3vl(None, income_from_other_person=False) is UNKNOWN
    with pytest.raises(ValueError):
        N.ifrs_value_change_income_3vl(1.0, 'eng')
    total = unknown = 0
    for text, amount in product(('rus', 'kaz'), (0.0, 1_000_000.0)):
        n, u = _check(N.ifrs_value_change_income_3vl, N.ifrs_value_change_income, {'amount': amount, 'text': text},
                      {'income_from_other_person': TF, 'asset_from_other_person': TF})
        total, unknown = total + n, unknown + u
    assert total == 36 and unknown == 6


def _shares_or_stake(kw):
    """А4-57 п. 3: False в варианте _3vl значит акции (предела стоимости нет), число значит долю участия с этой первоначальной стоимостью."""
    return {'original_cost': None, 'kind': 'shares'} if kw['original_cost'] is False else {'original_cost': kw['original_cost'], 'kind': 'stake'}


def test_238_distribution_to_participant_unknown_part41():
    # НК ст. 238 п. 1 пп. 2): доля участия: в пределах оплаченного капитала, «но не более первоначальной стоимости такой доли участия»
    assert N.distribution_to_participant_3vl(1_000_000, 800_000, original_cost=False) == (800_000, 200_000)      # акции: предела стоимости нет
    assert N.distribution_to_participant_3vl(1_000_000, 800_000, original_cost=500_000) == (500_000, 500_000)
    assert N.distribution_to_participant_3vl(1_000_000, 800_000) is UNKNOWN            # исходная функция дала бы (800 000, 200 000)
    assert N.distribution_to_participant_3vl(0.0, 800_000) == (0.0, 0.0)               # распределять нечего
    assert N.distribution_to_participant_3vl(1_000_000, 0.0) == (0.0, 1_000_000)       # оплаченного капитала нет: всё превышение
    assert N.distribution_to_participant_3vl(None, 800_000, original_cost=False) is UNKNOWN
    total = unknown = 0
    for value, paid in product((0.0, 500_000.0, 1_000_000.0), (0.0, 800_000.0, 2_000_000.0)):
        n, u = _check(N.distribution_to_participant_3vl, N.distribution_to_participant, {'value': value, 'paid_in_capital_share': paid},
                      {'original_cost': (False, 0.0, 300_000.0, 900_000.0, 5_000_000.0)}, adapt=_shares_or_stake)
        total, unknown = total + n, unknown + u
    assert total == 54 and unknown == 4


def test_357_16_coop_rates_unknown_part41():
    # НК ст. 357 п. 2 пп. 2), 5), ст. 16 п. 2: кооператив, налогооблагаемый доход 1 000 000: 6% при земле, иначе 20%
    assert R.kpn_by_activity_3vl(1_000_000, 'agri_coop', coop_has_land=True) == pytest.approx(60_000)
    assert R.kpn_by_activity_3vl(1_000_000, 'agri_coop', coop_has_land=False, coop_beekeeping=False) == pytest.approx(200_000)
    assert R.kpn_by_activity_3vl(1_000_000, 'agri_coop', coop_has_land=False, coop_beekeeping=True) == pytest.approx(60_000)
    assert R.kpn_by_activity_3vl(1_000_000, 'agri_coop') is UNKNOWN                    # исходная функция дала бы 60 000
    assert R.kpn_by_activity_3vl(1_000_000, 'agri_coop', coop_has_land=False) is UNKNOWN
    assert R.kpn_by_activity_3vl(1_000_000, 'agri_coop', coop_beekeeping=True) == pytest.approx(60_000)
    assert R.kpn_by_activity_3vl(1_000_000, 'other') == pytest.approx(200_000)         # не кооператив: факты не нужны
    assert R.kpn_by_activity_3vl(-5.0, 'agri_coop') == 0.0
    assert R.kpn_by_activity_3vl(None, 'agri_coop', coop_has_land=True) is UNKNOWN
    # ст. 357 п. 3: субсидии кооперативу 1 000 000
    assert R.agri_with_subsidies_3vl(0, 1_000_000, 'agri_coop', coop_has_land=True) == pytest.approx(60_000)
    assert R.agri_with_subsidies_3vl(0, 1_000_000, 'agri_coop') is UNKNOWN             # исходная функция дала бы 60 000
    assert R.agri_with_subsidies_3vl(0, 1_000_000, 'agri') == pytest.approx(30_000)
    assert R.agri_with_subsidies_3vl(0, 0, 'agri_coop') == 0.0
    with pytest.raises(ValueError):
        R.agri_with_subsidies_3vl(1.0, 1.0, 'other')
    facts = {'coop_has_land': TF, 'coop_beekeeping': TF}
    total = unknown = 0
    for activity, taxable, year in product(('agri', 'agri_coop', 'social', 'bank', 'other'), (-1.0, 0.0, 1_000_000.0), (2026, 2027)):
        n, u = _check(R.kpn_by_activity_3vl, R.kpn_by_activity, {'taxable': taxable, 'activity': activity, 'year': year}, facts)
        total, unknown = total + n, unknown + u
    assert total == 270 and unknown == 2 * 3          # кооператив с положительным доходом: (нет, ?), (?, нет), (?, ?)
    total = unknown = 0
    for activity, ta, sub in product(('agri', 'agri_coop'), (0.0, 2_000_000.0), (0.0, 1_000_000.0)):
        n, u = _check(R.agri_with_subsidies_3vl, R.agri_with_subsidies, {'taxable_agri': ta, 'subsidy_part': sub, 'activity': activity}, facts)
        total, unknown = total + n, unknown + u
    assert total == 72 and unknown == 9


def test_15_357_social_org_kpn_unknown_part41():
    # Пример докстринга social_org_kpn: СГД 100 млн, соцдоход 85 млн, депозиты 6 млн (91%), налогооблагаемый 20 млн, из них социальный 10 млн
    kw = dict(taxable=20_000_000, social_part=10_000_000, art15_p3_income=6_000_000)
    assert R.social_org_kpn_3vl(gross_income=100_000_000, social_gross=85_000_000, **kw) == pytest.approx(2_500_000)
    assert R.social_org_kpn_3vl(gross_income=100_000_000, social_gross=85_000_000, reading='B', **kw) == pytest.approx(1_000_000)
    assert R.social_org_kpn_3vl(gross_income=100_000_000, social_gross=80_000_000, **kw) == pytest.approx(4_000_000)      # 86%: общая ставка
    assert R.social_org_kpn_3vl(**kw) is UNKNOWN                                   # СГД не задан: исходная функция посчитала бы долю от налогооблагаемого дохода
    assert R.social_org_kpn_3vl(gross_income=100_000_000, **kw) is UNKNOWN         # доход от видов деятельности п. 2 не задан
    assert R.social_org_kpn_3vl(social_gross=85_000_000, **kw) is UNKNOWN
    assert R.social_org_kpn_3vl(excise_income=1.0, **kw) == pytest.approx(4_000_000)              # ст. 15 п. 4: подакцизные товары исключают признание
    assert R.social_org_kpn(excise_income=1.0, **kw) == pytest.approx(4_000_000)                  # К-1.2: исходная функция без СГД теперь даёт то же
    for g, sg in ((None, None), (100e6, None), (100e6, 85e6)):                                    # К-1.2: при подакцизном доходе исход один при любых СГД
        assert R.social_org_kpn(20e6, 20e6, gross_income=g, social_gross=sg, excise_income=1.0) == R.social_org_kpn_3vl(20e6, 20e6, excise_income=1.0)
    assert R.social_org_kpn_3vl(20_000_000, 10_000_000, social_gross=0.0) == pytest.approx(4_000_000)    # доходов п. 2 и п. 3 нет: не признаётся
    assert R.social_org_kpn_3vl(0.0, 0.0) == 0.0                                   # налогооблагаемого дохода нет
    assert R.social_org_kpn_3vl(20_000_000, 0.0) == pytest.approx(4_000_000)       # вариант А, социальной части нет: 20% при любом признании
    assert R.social_org_kpn_3vl(20_000_000, 0.0, reading='B') is UNKNOWN
    assert R.social_org_kpn_3vl(None, 0.0, gross_income=1.0, social_gross=1.0) is UNKNOWN
    with pytest.raises(ValueError):
        R.social_org_kpn_3vl(1.0, 1.0, reading='C')
    # перебор: наборы доопределений СГД и дохода п. 2 содержат и признание, и непризнание, когда оба возможны
    total = unknown = 0
    for taxable, social_part, reading, year, p3, excise in product((0.0, 20e6), (0.0, 10e6, 20e6), ('A', 'B'), (2026, 2027), (0.0, 6e6), (0.0, 1.0)):
        if social_part > taxable:
            continue
        fixed = dict(taxable=taxable, social_part=social_part, year=year, reading=reading, art15_p3_income=p3, excise_income=excise)
        for g, s in product((0.0, 50e6, 100e6, UNKNOWN), (0.0, 40e6, 85e6, UNKNOWN)):
            if g is not UNKNOWN and s is not UNKNOWN and s + p3 > g:
                continue                                    # доходы п. 2 и п. 3 входят в СГД
            g_set = (g,) if g is not UNKNOWN else (0.0, 1.0, 6e6, 46e6, 91e6, 50e6, 100e6, 10e9) + (() if s is UNKNOWN else (s + p3,))
            outs = set()
            for gg in g_set:
                s_set = (s,) if s is not UNKNOWN else (0.0, max(gg - p3, 0.0), 0.5 * gg)
                for ss in s_set:
                    if ss + p3 <= gg or (g is not UNKNOWN and s is not UNKNOWN):
                        outs.add(R.social_org_kpn(gross_income=gg, social_gross=ss, **fixed))
            if not outs:
                continue                                    # заданный СГД меньше доходов п. 3: согласованных доопределений нет
            got = R.social_org_kpn_3vl(gross_income=g, social_gross=s, **fixed)
            if len(outs) == 1:
                assert got is not UNKNOWN and got == next(iter(outs)), (fixed, g, s, got, outs)
            else:
                assert got is UNKNOWN, (fixed, g, s, got, outs)
                unknown += 1
            total += 1
    assert total > 500 and unknown > 0
