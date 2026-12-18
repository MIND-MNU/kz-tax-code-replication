"""Пункт 11.9: предельные ставки и обрывы (nk/analysis/predelnye.py)."""
import pandas as pd
import pytest
from nk.analysis import nagruzka as ng, predelnye as pr


def _subj(sid):
    h, s = ng.load_population()
    return next(x for x in s.itertuples() if x.subject_id == sid)


def test_bump_subject_forces_regime():
    r = _subj(1065)      # ИП упрощёнка на пределе 600 000 МРП
    assert r.type == 'ip_simplified' and r.turnover == 600000 * 4325
    assert pr.bump_subject(r, 1.0).type == 'ip_general'
    assert pr.bump_subject(r, 0.0).type == 'ip_simplified'


def test_simplified_limit_cliff():
    r = _subj(1065)
    a, b = ng.subject_row(r), ng.subject_row(pr.bump_subject(r, 1.0))
    assert b['total_direct'] - a['total_direct'] > 1e8     # Н3.2-7: +1 тг стоит более 100 млн


def test_self_employed_cliff():
    r = _subj(1713)
    a, b = ng.subject_row(r), ng.subject_row(pr.bump_subject(r, 1.0))
    assert a['unit_type'] == 'self_employed' and b['unit_type'] == 'ip_simplified'
    assert b['total_direct'] - a['total_direct'] > 2_000_000   # Н3.2-5


def test_household_has_no_cliff():
    h, _ = ng.load_population()
    g = h[h.hh_id == 5]
    base = ng.household_row(5, g)
    g2 = pr.bump_household(g, 1.0)
    if g2 is not None:
        assert ng.household_row(5, g2)['total_direct'] - base['total_direct'] < 1.0


def test_non_earning_households_have_kind():
    h, s = ng.load_population()
    g = h[h.hh_id == 3006]
    kind = pr.pick_kind(g)
    assert kind == 'dividends_year'
    a = ng.household_row(3006, g)
    b = ng.household_row(3006, pr.bump_kind(g, kind, 4325.0))
    assert abs((b['total_direct'] - a['total_direct']) / 4325.0 - 0.15) < 1e-6
    pen = h[h.pension_year > 0]
    assert pr.pick_kind(pen[~pen.hh_id.isin(pen[pen.status.isin(pr.EARN)].hh_id)].head(1)) in ('pension_year', 'dividends_year', 'property_gain')


def test_foreign_account_not_income_b3_56():
    """Б3-56 п. 4: остаток на иностранном счёте не доход; hh 1803 берёт курсовую разницу, 1858 и 1951 без дохода."""
    h, s = ng.load_population()
    assert 'foreign_account_amount' not in pr.NON_EARN_KINDS
    assert pr.pick_kind(h[h.hh_id == 1803]) == 'fx_gain_year'
    assert pr.pick_kind(h[h.hh_id == 1858]) is None and pr.pick_kind(h[h.hh_id == 1951]) is None
    assert 'ст. 431' in pr.INCOME_NORMS['pension_year'] and 'ст. 434' in pr.INCOME_NORMS['scholarship_year']


def test_members_marginal_b3_69():
    """Б3-69: 929 домохозяйств с двумя и более работающими (806 + 123); скрытые обрывы у второго члена: 2010, 2055, 2091 (самозанятый ровно 300 МРП в месяц)."""
    from nk.analysis import predelnye as pr
    d = pr.run_members()
    s = pr.members_summary(d)
    # было gap_gt_1pp 597, gap_gt_5pp 437; по правке w_run person_burden читает натуральный доход работника (НК ст. 372 п. 2 пп. 2)) и доходы ст. 382 п. 3 пп. 6), 7), ст. 397: 598 и 436
    assert s['households'] == 929 and s['gap_gt_1pp'] == 598 and s['gap_gt_5pp'] == 436 and s['hidden_cliffs'] == [2010, 2055, 2091]
    x = d[(d.id == 2010) & (d.pos == 1) & (d.step == '1_tg')].iloc[0]
    assert round(x.delta_tax) == 2_069_700


def test_n3_2_7_numbers_from_core_in_all_texts():
    """Г4-62 п. 6: нагрузка субъекта 1065 до и после +1 тг считается ядром и стоит в отчётах, находке и сертификате."""
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    r = _subj(1065)
    # W1-A: было: ядро облагало экспорт по 16 %, тексты (отчёты, находка, сертификат) записаны с этим расчётом; он остаётся вариантом vat_export='unconfirmed'.
    # По норме (экспорт по нулевой ставке, НК ст. 467 п. 1, ст. 503 п. 4) 172 459 173 -> 339 378 731, скачок 166 919 558.
    # Узкий перепрогон 10.12.2026: запись Н3.2-7 дополнена строкой «Обновление», сертификат переписан на 339 378 731 (вариант 401 571 696 оставлен).
    a, b = ng.subject_row(r, vat_export='unconfirmed'), ng.subject_row(pr.bump_subject(r, 1.0), vat_export='unconfirmed')
    lo, hi_u = round(a['total_direct']), round(b['total_direct'])
    assert (lo, hi_u, hi_u - lo) == (172459173, 401571696, 229112523)
    a2, b2 = ng.subject_row(r), ng.subject_row(pr.bump_subject(r, 1.0))
    hi = round(b2['total_direct'])
    assert (round(a2['total_direct']), hi, hi - lo) == (172459173, 339378731, 166919558)
    fmt = lambda v: f'{v:,}'.replace(',', ' ')
    pct = lambda v, t: f'{v / t * 100:.1f}'.replace('.', ',')
    for rel in ('reports/v3/byremya.md', 'reports/v3/itog.md', 'docs/v3/nahodki.md'):
        t = (root / rel).read_text(encoding='utf-8')
        assert fmt(lo) in t and (fmt(hi) in t or fmt(hi_u) in t), rel
        assert '167 273 227' not in t and '396 385 750' not in t, rel
    t = (root / 'docs/v3/nahodki.md').read_text(encoding='utf-8')
    assert f'{fmt(lo)} тг ({pct(lo, r.turnover)}%)' in t and f'{fmt(hi)} тг ({pct(hi, r.turnover + 1)}%)' in t
    assert f'было {fmt(hi_u - lo)}, стало {fmt(hi - lo)}' in t
    lean = (root / 'lean/Certificates/nahodki/N3_2_7.lean').read_text(encoding='utf-8')
    assert f'def do_predela : Nat := {lo}' in lean and f'def posle_predela : Nat := {hi}' in lean
    assert f'def posle_predela_nepodtv : Nat := {hi_u}' in lean
    assert 'взяты из реестра' not in lean
