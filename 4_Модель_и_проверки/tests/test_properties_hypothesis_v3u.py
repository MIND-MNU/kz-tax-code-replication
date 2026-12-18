"""П-5 часть 7 (исполнитель 5 за исполнителя 7, 10.12.2026): свойства Hypothesis для оставшихся функций реестра развилок
(docs/v3/razvilki_obe_vetvi.csv) в прикладном сценарном коде nk/applied: refund_per_t, scenario (refund_speed),
avg_refund_per_t, vat80_gain_per_t, measure_set, run (scenarios), burden (arenda/model), forms_for (arenda/potok).
Эти функции считают сценарии, а не норму: налоги внутри берутся из ядра nk/ (vat_chain, route_effect, total).
Какой вариант чтения верен, тест не решает: проверяются инварианты каждой ветки и порядок веток."""
import math

from hypothesis import assume, given, settings, strategies as st

from nk.applied.zerno.vat_chain import Chain
from nk.applied.zerno.refund_speed import refund_per_t, scenario, SPLIT, PAYER_SHARE, FARM_SHARE
from nk.applied.zerno.scenarios import (avg_refund_per_t, vat80_gain_per_t, measure_set, run, COMBOS,
                                        REFUND_NOW, REFUND_NEW, CURRENT_SUBSIDY, D_VARIANT)
from nk.applied.zerno.transport import ROUTES
from nk.applied.arenda.model import burden, FORMS
from nk.applied.arenda.potok import forms_for, FORMS_BASE

S = settings(max_examples=60, deadline=None)
S_SLOW = settings(max_examples=15, deadline=None)
RD = st.sampled_from('AB')
price = st.floats(min_value=1_000, max_value=1e6, allow_nan=False, allow_infinity=False)
days = st.floats(min_value=0, max_value=400, allow_nan=False, allow_infinity=False)


def chains():
    return st.builds(Chain, price=price,
                     farm_inputs_gross=st.floats(min_value=0, max_value=5e5, allow_nan=False, allow_infinity=False),
                     proc_other_gross=st.floats(min_value=0, max_value=5e5, allow_nan=False, allow_infinity=False))


@S
@given(c=chains(), rd=RD)
def test_refund_per_t_nonnegative_and_reading_only_in_deal3(c, rd):
    # Сумма к возврату (НК ст. 125, ст. 510) не отрицательна; развилка Р4.1.1-1 (ст. 484 п. 2 пп. 7)) касается только сделки 3 (мука)
    r = refund_per_t(rd, c)
    assert set(r) == {'1', '2', '3'}
    assert all(v >= -1e-6 for v in r.values())
    o = refund_per_t('B' if rd == 'A' else 'A', c)
    assert abs(r['1'] - o['1']) < 1e-6 and abs(r['2'] - o['2']) < 1e-6


@S
@given(c=chains())
def test_refund_per_t_reading_b_not_below_a(c):
    # A: уменьшение 80% по зерну, идущему в муку на экспорт, снижает зачёт и возврат; B: уменьшения нет, возврат не меньше
    assert refund_per_t('B', c)['3'] >= refund_per_t('A', c)['3'] - 1e-6


@S
@given(d=days, rate=st.floats(min_value=0, max_value=1, allow_nan=False), rd=RD)
def test_scenario_zero_without_speedup(d, rate, rd):
    # срок не изменился: экономии и высвобожденного капитала нет
    s = scenario(d, d, rate, rd)
    assert abs(s['экономия_тг_т_среднее']) < 1e-9 and abs(s['высвобождено_капитала_тг']) < 1e-3
    assert all(abs(v) < 1e-9 for v in s['экономия_тг_т_по_сделкам'].values())


@S
@given(a=days, b=days, rate=st.floats(min_value=0, max_value=1, allow_nan=False), rd=RD)
def test_scenario_sign_antisymmetry_and_farm_share(a, b, rate, rd):
    # ускорение (новый срок короче) даёт неотрицательную экономию; обмен сроков меняет знак; хозяйству доля FARM_SHARE среднего
    s, t = scenario(a, b, rate, rd), scenario(b, a, rate, rd)
    if a >= b:
        assert s['экономия_тг_т_среднее'] >= -1e-9 and s['высвобождено_капитала_тг'] >= -1e-3
    assert abs(s['экономия_тг_т_среднее'] + t['экономия_тг_т_среднее']) < 1e-6
    assert abs(s['прирост_цены_хозяйству_тг_т'] - FARM_SHARE * s['экономия_тг_т_среднее']) < 1e-6
    # годовые возвраты от сроков и ставки не зависят
    assert abs(s['возвраты_в_год_тг'] - scenario(0, 0, 0, rd)['возвраты_в_год_тг']) < 1e-3


@S
@given(a=days, b=days, r1=st.floats(min_value=0, max_value=1, allow_nan=False), r2=st.floats(min_value=0, max_value=1, allow_nan=False), rd=RD)
def test_scenario_monotone_in_rate(a, b, r1, r2, rd):
    # при ускорении экономия растёт со ставкой стоимости денег
    assume(a >= b)
    lo, hi = min(r1, r2), max(r1, r2)
    assert scenario(a, b, hi, rd)['экономия_тг_т_среднее'] >= scenario(a, b, lo, rd)['экономия_тг_т_среднее'] - 1e-9


@settings(max_examples=4, deadline=None)
@given(rd=RD)
def test_avg_refund_per_t_formula_and_order(rd):
    # среднее с долей плательщиков и долями сделок; чтение B не ниже A
    r = refund_per_t(rd)
    assert abs(avg_refund_per_t(rd) - PAYER_SHARE * sum(r[k] * SPLIT[k] for k in r)) < 1e-6
    assert avg_refund_per_t('B') >= avg_refund_per_t('A') - 1e-6 >= -1e-6


@settings(max_examples=6, deadline=None)
@given(v=st.sampled_from([None, 'full', 'control']))
def test_vat80_gain_per_t_order(v):
    # мера D: «full» (снять уменьшение 80% ст. 484 п. 5) не меньше «control» (минус дополнительный зачёт ст. 490 п. 4), обе не отрицательны
    full, ctrl = vat80_gain_per_t('full'), vat80_gain_per_t('control')
    assert full >= ctrl >= 0
    assert vat80_gain_per_t(v) == (full if (v or D_VARIANT) == 'full' else ctrl)


@S
@given(route=st.sampled_from(ROUTES), combo=st.sampled_from(COMBOS), rd=RD, extra=st.booleans(),
       dv=st.sampled_from([None, 'full', 'control']), dd=st.sampled_from([None, True, False]))
def test_measure_set_letters(route, combo, rd, extra, dv, dd):
    # каждая буква включает только свою меру; без буквы мера нулевая
    m = measure_set(route, combo, rd, extra, dv, dd)
    assert m.refund_days_now == REFUND_NOW
    assert m.refund_days_new == (REFUND_NEW if 'A' in combo else REFUND_NOW)
    if 'B' in combo:
        assert m.freight_subsidy_tg == (0.0 if route.subsidised else CURRENT_SUBSIDY)
    else:
        assert m.freight_subsidy_tg == 0.0
    assert m.vat_gain_tg_t == (vat80_gain_per_t(dv) if 'D' in combo else 0.0)
    assert (m.terminal_saving_tg >= 0) and ('C' in combo or m.terminal_saving_tg == 0.0)
    assert m.vat_refund_tg_t == avg_refund_per_t(rd)
    assert m.subsidy_extra_only == extra


@S_SLOW
@given(el=st.floats(min_value=0, max_value=5, allow_nan=False), rd=RD, kpn=st.sampled_from(['none', 'exporter_profit', 'farm_agri']),
       extra=st.booleans(), com=st.floats(min_value=0, max_value=0.5, allow_nan=False), dv=st.sampled_from(['full', 'control']),
       dd=st.booleans())
def test_run_invariants(el, rd, kpn, extra, com, dv, dd):
    rows = run(el, rd, kpn, extra, com, None, dv, dd)   # позиционно: elasticity, reading, kpn_recipient, extra_only, cost_of_money, shares, d_variant, d_deductible
    assert len(rows) == len(ROUTES) * len(COMBOS)
    by = {(r['маршрут'], r['меры']): r for r in rows}
    for route in ROUTES:
        room = max(0.0, route.capacity_t - route.base_t)
        base = by[(route.name, 'текущая практика')]
        # текущая практика: пул и дополнительные тонны нулевые
        assert abs(base['пул_тг_т']) < 1e-9 and abs(base['доп_т']) < 1e-9
        for c in COMBOS:
            r = by[(route.name, c or 'текущая практика')]
            assert -1e-9 <= r['доп_т'] <= room + 1e-6
            assert r['пул_тг_т'] >= -1e-9
            # добавление меры к сочетанию не уменьшает пул и дополнительные тонны
            for c2 in COMBOS:
                if set(c) < set(c2):
                    r2 = by[(route.name, c2)]
                    assert r2['пул_тг_т'] >= r['пул_тг_т'] - 1e-6
                    assert r2['доп_т'] >= r['доп_т'] - 1e-6


@S
@given(form=st.sampled_from(FORMS), V=st.floats(min_value=1e6, max_value=3e8, allow_nan=False),
       rent=st.floats(min_value=1e5, max_value=1e8, allow_nan=False), n=st.integers(1, 10), ipp=st.sampled_from('AB'))
def test_burden_vat_reading_and_sum(form, V, rent, n, ipp):
    # Р (vat_reading): B не начисляет НДС с аренды жилья; A начисляет только ОУР при обороте выше порога (ст. 476 п. 1 пп. 2), ст. 101)
    a, b = burden(form, V, rent, n, ipp, 'A'), burden(form, V, rent, n, ipp, 'B')
    assert b['vat'] == 0.0 and a['vat'] >= 0.0
    if form not in ('ip_gen', 'too_gen'):
        assert a['vat'] == 0.0
    if a['vat'] > 0:
        assert abs(a['vat'] - a['rent_total'] * 16 / 116) < 1e-3
    for x in (a, b):
        if math.isnan(x['total']):
            continue
        assert abs(x['total'] - (x['income_tax_and_social'] + x['property'] + x['vat'])) < 1e-3
        assert x['property'] >= 0 and abs(x['rent_total'] - rent * n) < 1e-6


@S
@given(form=st.sampled_from(FORMS), cur=st.booleans(), rd=RD, ipp=st.sampled_from('AB'), vat=st.booleans())
def test_forms_for_branches(form, cur, rd, ipp, vat):
    # Р3.4-3: форма 200 ежеквартально (4 раза) только ИП по варианту A; базовые формы сохраняются; 701 только при current
    f = forms_for(form, cur, rd, ipp, vat)
    for k, v in FORMS_BASE[form].items():
        assert f[k] >= v
    ip = form in ('ip_simpl', 'ip_gen')
    assert f.get('200', 0) == (4 if ip and rd == 'A' else 0)
    assert f.get('701', 0) == (1 if cur else 0)
    assert f.get('300', 0) == (4 if vat and form in ('ip_gen', 'too_gen') else 0)
    if ip:
        assert f.get('700', 0) == (1 if ipp == 'B' else 0)
    assert all(isinstance(v, int) and v > 0 for v in f.values())


# Четыре функции реестра, у которых эвристика docs/v3/razvilki_obe_vetvi.csv альтернативную ветку не видит (вызовы позиционные).
from datetime import date, timedelta
from nk.analysis.forma_150 import three_years, carry_out_law
from nk.analysis.povedenie import mechanism
from nk.eaeu.vat import import_date_by_transport
from nk.nonres.withholding import _voluntary_event, resident_voluntary_payment

inc = st.floats(min_value=0, max_value=1e9, allow_nan=False, allow_infinity=False)
dates = st.dates(min_value=date(2026, 1, 1), max_value=date(2030, 12, 31))


@S
@given(i=st.lists(inc, min_size=3, max_size=3), prior=inc)
def test_three_years_readings_order(i, prior):
    # 150.01.060 против НК ст. 339 п. 1 ч. 1: в годы с доходом чтение B переносит весь прежний убыток (не меньше закона),
    # чтение A переносит только 056 = 0 (не больше закона); налог: B не выше закона, закон не выше A; первый год одинаков
    law, a, b = three_years(i, prior, 'law'), three_years(i, prior, 'A'), three_years(i, prior, 'B')
    assert law['tax'][0] == a['tax'][0] == b['tax'][0]
    for k in range(3):
        assert b['carry'][k] >= law['carry'][k] - 1e-6 >= a['carry'][k] - 1e-6
    assert sum(b['tax']) <= sum(law['tax']) + 1e-6 <= sum(a['tax']) + 2e-6
    assert law['carry'][0] == carry_out_law(0.0, 0.0, prior, i[0])


@S
@given(v=st.text(max_size=20), base=st.sampled_from(['ИП упрощёнка', 'ТОО ОУР', 'ИП ОУР', 'самозанятый']))
def test_mechanism_classes(v, base):
    m = mechanism(v, base)
    assert m in {'дробление', 'без изменения', 'зарплата и дивиденды ТОО', 'смена режима или формы'}
    assert mechanism(base, base) == 'без изменения'
    assert mechanism(v + ' дробление', base) == 'дробление'


@S
@given(mode=st.sampled_from(['air_sea', 'road', 'rail', 'pipeline_line', 'post']), d=dates, bad=st.text(max_size=8))
def test_import_date_by_transport(mode, d, bad):
    # НК ст. 516 п. 2 ч. 5: дата ввоза равна дате события своего вида транспорта; неизвестный вид отклоняется
    assert import_date_by_transport(mode, d) == d
    assume(bad not in ('air_sea', 'road', 'rail', 'pipeline_line', 'post'))
    try:
        import_date_by_transport(bad, d)
        assert False
    except ValueError:
        pass


@S
@given(auth=dates, lag=st.integers(0, 120), tax=inc)
def test_voluntary_event_readings(auth, lag, tax):
    # Р2-3-9 (НК ст. 687 п. 14): A от получения сведений органом (п. 6), B от получения резидентом (п. 7); без даты B отклоняется
    res = auth + timedelta(days=lag)
    assert _voluntary_event(auth, 'A', res) == auth
    assert _voluntary_event(auth, 'B', res) == res
    try:
        _voluntary_event(auth, 'B', None)
        assert False
    except ValueError:
        pass
    pa, pb = resident_voluntary_payment(auth, tax, 'A', res), resident_voluntary_payment(auth, tax, 'B', res)
    # срок не раньше события и не позже 25 дней после конца месяца события; при дате резидента не раньше даты органа (так задан вход) срок B не раньше A
    assert auth < pa['deadline'] <= auth + timedelta(days=31 + 25)
    assert pb['deadline'] >= pa['deadline']
    assert pa['deductible'] == pb['deductible'] == 0.0
