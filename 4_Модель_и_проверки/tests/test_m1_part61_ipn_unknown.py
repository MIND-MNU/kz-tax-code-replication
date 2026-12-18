"""М-1 часть 61 (обязательный список аудитора 5, таблица ipn, строки 7-13): «неизвестно» в доходе от прироста стоимости транспорта (НК ст. 384 п. 1),
прибыли КИК (ст. 399 п. 1-3, ст. 335 п. 2), зачёте иностранного налога (ст. 413 п. 1, ст. 346) и налога КИК (ст. 414), годовом удержании ИПН агентом
(ст. 403, 404, 439 п. 1, 441)."""
from dataclasses import fields
from datetime import date
from itertools import product

import pytest

from nk.core.tri import UNKNOWN
from nk.ipn import property as PR, reductions as R, self_declared as S, worker as W

TF = (True, False)


def _check(fn3, fn, fixed: dict, facts: dict):
    """Полный перебор: каждый факт задан одним из своих значений или UNKNOWN. Вариант _3vl обязан дать известный исход тогда и только тогда, когда
    исходная функция даёт один исход на всех доопределениях незаданных фактов, и этот исход обязан совпасть."""
    names = list(facts)
    n = 0
    for vals in product(*[facts[k] + (UNKNOWN,) for k in names]):
        given = dict(zip(names, vals))
        unknown = [k for k in names if given[k] is UNKNOWN]
        outs = set()
        for comp in product(*[facts[k] for k in unknown]):
            outs.add(fn(**fixed, **dict(given, **dict(zip(unknown, comp)))))
        got = fn3(**fixed, **given)
        if len(outs) == 1:
            assert got is not UNKNOWN and got == next(iter(outs)), (fixed, given, got, outs)
        else:
            assert got is UNKNOWN, (fixed, given, got, outs)
        n += 1
    return n


def test_384_vehicle_gain_unknown_part61():
    # НК ст. 384 п. 1 пп. 1): регистрация в РК, «менее одного года с даты регистрации»; пп. 2): иностранная регистрация, «независимо от срока»
    old, new, sale = date(2024, 1, 10), date(2026, 1, 10), date(2026, 6, 1)
    assert PR.vehicle_gain_3vl(5_000_000, 3_000_000, old, sale) is UNKNOWN             # исходная функция дала бы 0 (регистрация в РК по умолчанию)
    assert PR.vehicle_gain_3vl(5_000_000, 3_000_000, old, sale, registered_in_kz=True) == 0.0
    assert PR.vehicle_gain_3vl(5_000_000, 3_000_000, old, sale, registered_in_kz=False) == 2_000_000
    assert PR.vehicle_gain_3vl(5_000_000, 3_000_000, new, sale) == 2_000_000           # владение менее года: доход при любой регистрации
    assert PR.vehicle_gain_3vl(5_000_000, 3_000_000, registered_in_kz=False) == 2_000_000   # даты не нужны
    assert PR.vehicle_gain_3vl(5_000_000, 3_000_000, registered_in_kz=True) is UNKNOWN      # дата регистрации не задана
    assert PR.vehicle_gain_3vl(3_000_000, 3_000_000) == 0.0                            # прироста нет
    n = 0
    for price, mode in product((3_000_000.0, 5_000_000.0), ('calendar', 'days')):
        n += _check(PR.vehicle_gain_3vl, PR.vehicle_gain, {'price': price, 'cost': 3_000_000.0, 'sale': sale, 'mode': mode},
                    {'reg': (old, new, date(2025, 6, 1), date(2025, 6, 2)), 'registered_in_kz': TF})
    assert n == 4 * 5 * 3


def test_399_cfc_taxable_profit_unknown_part61():
    # НК ст. 399 п. 2 (освобождение), п. 3 («не применяются к ... зарегистрированы в государствах с льготным налогообложением»), ст. 335 п. 2 (две формулы)
    assert R.cfc_taxable_profit_3vl(1_000_000, passive_share=None, preferential_jurisdiction=False) is UNKNOWN    # исходная функция дала бы 1 000 000
    assert R.cfc_taxable_profit_3vl(1_000_000, exempt=True) == 0.0
    assert R.cfc_taxable_profit_3vl(1_000_000, exempt=False, preferential_jurisdiction=False, passive_share=None) == 1_000_000
    assert R.cfc_taxable_profit_3vl(1_000_000, exempt=False, preferential_jurisdiction=False) is UNKNOWN          # формула не задана
    assert R.cfc_taxable_profit_3vl(1_000_000, exempt=False, passive_share=0.3, share=0.5) == pytest.approx(150_000)   # вторая формула: юрисдикция не нужна
    assert R.cfc_taxable_profit_3vl(1_000_000, direct_amounts=400_000, exempt=False, passive_share=None) is UNKNOWN    # 600 000 или 1 000 000
    assert R.cfc_taxable_profit_3vl(1_000_000, exempt=False, passive_share=None) == 1_000_000                     # уменьшений нет: юрисдикция не важна
    assert R.cfc_taxable_profit_3vl(-5.0) == 0.0                                                                  # положительной прибыли нет
    n = 0
    for profit, direct, share, losses in product((-5.0, 0.0, 1_000_000.0), (0.0, 400_000.0), (0.0, 0.5, 1.0), (0.0, 100_000.0)):
        n += _check(R.cfc_taxable_profit_3vl, R.cfc_taxable_profit,
                    {'profit': profit, 'ratio_parts': ((100.0, 1000.0),), 'direct_amounts': direct, 'share': share, 'prior_losses': losses},
                    {'preferential_jurisdiction': TF, 'exempt': TF, 'passive_share': (None, 0.0, 0.3, 1.0)})
    assert n == 36 * 3 * 3 * 5


def test_413_foreign_tax_credit_unknown_part61():
    # НК ст. 413 п. 1: зачёт «в порядке, определенном статьей 346 ... при наличии документа»; ст. 346 п. 3: наименьшая из трёх сумм
    assert S.foreign_tax_credit_3vl(150_000, 100_000) is UNKNOWN                       # исходная функция дала бы 100 000
    assert S.foreign_tax_credit_3vl(150_000, 100_000, True, None, False, False) == 100_000
    assert S.foreign_tax_credit_3vl(150_000, 100_000, True, UNKNOWN, False, False) is UNKNOWN    # предел по договору не задан: от 0 до 100 000
    assert S.foreign_tax_credit_3vl(150_000, 100_000, True, 60_000, False, False) == 60_000
    assert S.foreign_tax_credit_3vl(150_000, 100_000, False) == 0.0                    # документа нет: остальное не нужно
    assert S.foreign_tax_credit_3vl(150_000, 100_000, exempt_income=True) == 0.0
    assert S.foreign_tax_credit_3vl(150_000, 0.0) == 0.0                               # ИПН в РК с дохода нулевой
    n = 0
    for paid, kz in product((0.0, 150_000.0), (0.0, 100_000.0, 200_000.0)):
        n += _check(S.foreign_tax_credit_3vl, S.foreign_tax_credit, {'foreign_tax_paid': paid, 'ipn_kz_on_foreign_income': kz},
                    {'has_document': TF, 'due_abroad_by_treaty': (None, 0.0, 60_000.0, 10.0 ** 9), 'exempt_income': TF, 'reduced_by_255': TF})
    assert n == 6 * 3 * 5 * 3 * 3


def _pp2(d_income, kz_rate_pct, effective_rate_pct, dividends, applies_413_p2, documents):
    """Исходная функция пп. 2) вместе с условием п. 2 (копии документов). С К-1.9 (исполнитель 15) условие п. 2 проверяет сама исходная функция."""
    return S.cfc_kz_withholding_credit(d_income, kz_rate_pct, effective_rate_pct, dividends, applies_413_p2, documents)


def test_414_cfc_kz_credit_unknown_part61():
    # НК ст. 414 п. 1 пп. 2): Нв = Д х (Ск - Сэ)/100 %; 1 000 000 x (8 - 5) / 100 = 30 000
    assert S.cfc_kz_withholding_credit_3vl(1_000_000, 8, 5) is UNKNOWN                 # исходная функция дала бы 30 000
    assert S.cfc_kz_withholding_credit_3vl(1_000_000, 8, 5, False, True, True) == pytest.approx(30_000)
    assert S.cfc_kz_withholding_credit_3vl(1_000_000, 8, 5, False, True, True) == S.cfc_kz_withholding_credit(1_000_000, 8, 5, False, True)
    assert S.cfc_kz_withholding_credit_3vl(1_000_000, 8, 5, False, True, False) == 0.0     # п. 2: без копий документов пп. 2) не применяется
    assert S.cfc_kz_withholding_credit(1_000_000, 8, 5, False, True, False) == 0.0         # К-1.9: исходная функция теперь даёт то же
    assert S.cfc_kz_withholding_credit_3vl(1_000_000, 8, 5, dividends=True) == 0.0
    assert S.cfc_kz_withholding_credit_3vl(1_000_000, 12, 5) == 0.0                    # Ск 10% и более: 0 при любых фактах
    assert S.cfc_kz_withholding_credit_3vl(1_000_000, 5, 8) == 0.0                     # Ск не больше Сэ
    # пп. 1): сумма удержанного КПН при ставке менее 10%, если резидент не применяет ст. 413 п. 2
    assert S.cfc_kz_withholding_credit_pp1_3vl(80_000, 8) is UNKNOWN                   # исходная функция дала бы 80 000
    assert S.cfc_kz_withholding_credit_pp1_3vl(80_000, 8, False, False, True) == 80_000
    assert S.cfc_kz_withholding_credit_pp1_3vl(80_000, 8, documents=False) == 0.0
    assert S.cfc_kz_withholding_credit_pp1_3vl(80_000, 8, applies_413_p2=True) == 0.0
    assert S.cfc_kz_withholding_credit_pp1_3vl(80_000, 10) == 0.0
    # сборка: «в одном из следующих порядков»
    assert S.cfc_kz_credit_414_3vl(80_000, 1_000_000, 8, 5, False, documents=True) is UNKNOWN    # 80 000 или 30 000; исходная функция дала бы 80 000
    assert S.cfc_kz_credit_414_3vl(80_000, 1_000_000, 8, 5, False, False, True) == 80_000
    assert S.cfc_kz_credit_414_3vl(80_000, 1_000_000, 8, 5, False, True, True) == pytest.approx(30_000)
    assert S.cfc_kz_credit_414_3vl(30_000, 1_000_000, 8, 5, False, documents=True) == pytest.approx(30_000)   # оба порядка дают одну сумму
    assert S.cfc_kz_credit_414_3vl(80_000, 1_000_000, 12, 5) == 0.0
    facts = {'dividends': TF, 'applies_413_p2': TF, 'documents': TF}
    n = 0
    for d, ck, ce in product((0.0, 1_000_000.0), (5, 8, 10, 12), (5, 9)):
        n += _check(S.cfc_kz_withholding_credit_3vl, _pp2, {'d_income': d, 'kz_rate_pct': ck, 'effective_rate_pct': ce}, facts)
        for w in (0.0, 30_000.0, 80_000.0):
            n += _check(S.cfc_kz_credit_414_3vl, S.cfc_kz_credit_414,
                        {'kpn_withheld': w, 'd_income': d, 'kz_rate_pct': ck, 'effective_rate_pct': ce}, facts)
    for w, ck in product((0.0, 80_000.0), (8, 10)):
        n += _check(S.cfc_kz_withholding_credit_pp1_3vl, S.cfc_kz_withholding_credit_pp1, {'kpn_withheld': w, 'kz_rate_pct': ck}, facts)
    assert n == (16 + 48 + 4) * 27


def test_441_withhold_year_unknown_part61():
    # НК ст. 403: 30 МРП за месяц, за год не более 360 МРП; ст. 404 п. 1: 882 МРП или 5000 МРП; пример строки 13 списка: 266 700 и 422 400 за год
    year = [400_000.0] * 12
    full = W.withhold_year_3vl(year, base_applied=True, social_group=None)
    assert full == W.withhold_year(year) and sum(m.ipn_withheld for m in full) == pytest.approx(266_700)
    assert sum(m.ipn_withheld for m in W.withhold_year_3vl(year, base_applied=False, social_group=None)) == pytest.approx(422_400)
    part = W.withhold_year_3vl(year, social_group=None)                                # заявление не задано
    assert all(m.ipn_withheld is UNKNOWN and m.taxable_cum is UNKNOWN and m.net is UNKNOWN for m in part)
    assert all(m.gross == 400_000 and m.opv == 40_000 and m.vosms == 8_000 for m in part)   # от вычетов не зависят
    assert all(m.ipn_withheld is UNKNOWN for m in W.withhold_year_3vl(year, base_applied=True))   # основание социального вычета не задано
    low = W.withhold_year_3vl([100_000.0] * 12, base_applied=True)                     # 100 000 - 10 000 - 2 000 меньше 30 МРП (129 750): налога нет при любом основании
    assert all(m.ipn_withheld == 0.0 and m.taxable_cum == 0.0 and m.deductions_cum is UNKNOWN for m in low)
    names = [f.name for f in fields(W.MonthResult)]
    n = 0
    for gross, mode, red in product(([400_000.0] * 12, [100_000.0] * 12, [0.0, 2_000_000.0, 150_000.0], []), ('cumulative', 'monthly'),
                                    (None, [400_000.0, 50_000.0])):
        for applied, group in product(TF + (UNKNOWN,), (None, 'other', 'inv12', UNKNOWN)):
            runs = [W.withhold_year(gross, base_applied=a, social_group=g, base_mode=mode, monthly_reductions=red)
                    for a in (TF if applied is UNKNOWN else (applied,)) for g in ((None, 'other', 'inv12') if group is UNKNOWN else (group,))]
            got = W.withhold_year_3vl(gross, base_applied=applied, social_group=group, base_mode=mode, monthly_reductions=red)
            assert len(got) == len(gross)
            for i, m in enumerate(got):
                for name in names:
                    outs = {getattr(r[i], name) for r in runs}
                    v = getattr(m, name)
                    if len(outs) == 1:
                        assert v is not UNKNOWN and v == next(iter(outs)), (gross, mode, applied, group, i, name)
                    else:
                        assert v is UNKNOWN, (gross, mode, applied, group, i, name, outs)
            if applied is not UNKNOWN and group is not UNKNOWN:
                assert got == runs[0]                                                  # все факты заданы: совпадает с исходной функцией
            n += 1
    assert n == 4 * 2 * 2 * 3 * 4
