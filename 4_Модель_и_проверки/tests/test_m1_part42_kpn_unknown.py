"""М-1 часть 42 (исполнитель 15; обязательный список аудитора 5, № 55-58, 64, 65; Е4-16 пп. 1)-4)): «неизвестно» в зачёте иностранного налога
(НК ст. 346 п. 2), переносе удержанного у источника налога (ст. 345 п. 4, ст. 65 п. 2), авансовых платежах (ст. 348 п. 1 пп. 2), ст. 350 п. 2, 4),
признаках участника «Астана Хаб» (ст. 17 п. 1) и сельскохозяйственного кооператива (ст. 16 п. 2).
Каждая функция _3vl сверяется с исходной полным перебором доопределений незаданных фактов."""
from itertools import product

import pytest

from nk.core.tri import UNKNOWN
from nk.kpn import payment as P, status as S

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


def test_346_foreign_credit_excluded_unknown_part42():
    # НК ст. 346 п. 2: зачёт не предоставляется по освобождённым доходам и доходам, уменьшаемым по ст. 255
    assert P.foreign_credit_excluded_3vl(exempt_income=False, reduced_by_255=False) is False
    assert P.foreign_credit_excluded_3vl(exempt_income=True) is True                 # при любом втором факте
    assert P.foreign_credit_excluded_3vl(reduced_by_255=True) is True
    assert P.foreign_credit_excluded_3vl() is UNKNOWN                                # исходная функция дала бы False
    assert P.foreign_credit_excluded_3vl(exempt_income=False) is UNKNOWN
    assert P.foreign_credit_excluded_3vl(False, False, taxed_by_treaty_in_kz=True) is False      # абзац четвёртый: зачёт целиком не снимается
    total = unknown = 0
    for treaty in TF:
        n, u = _check(P.foreign_credit_excluded_3vl, P.foreign_credit_excluded, {'taxed_by_treaty_in_kz': treaty},
                      {'exempt_income': TF, 'reduced_by_255': TF})
        total, unknown = total + n, unknown + u
    assert total == 18 and unknown == 6


def test_345_65_carryover_unknown_part42():
    # НК ст. 345 п. 4, ст. 65 п. 2: срок исковой давности пять лет (пп. 1)) или три года
    assert P.source_withholding_carryover_ok_3vl(4, large=True) is True
    assert P.source_withholding_carryover_ok_3vl(4, large=False) is False
    assert P.source_withholding_carryover_ok_3vl(4) is UNKNOWN                       # исходная функция дала бы False
    assert P.source_withholding_carryover_ok_3vl(3) is True                          # три года: при любом ответе
    assert P.source_withholding_carryover_ok_3vl(5.5) is False                       # больше пяти лет: при любом ответе
    assert P.source_withholding_carryover_ok_3vl(None, large=True) is UNKNOWN
    total = unknown = 0
    for years in (0, 1, 2.9, 3, 3.01, 4, 5, 5.01, 7):
        n, u = _check(P.source_withholding_carryover_ok_3vl, P.source_withholding_carryover_ok, {'years_since_period_end': years}, {'large': TF})
        total, unknown = total + n, unknown + u
    assert total == 27 and unknown == 3                                               # 3,01, 4 и 5 лет без признака


def test_348_new_person_advance_payer_unknown_part42():
    # НК ст. 348 п. 1 пп. 2) ч. 2: «в случае, если реорганизованное ... юридическое лицо исчисляло авансовые платежи»
    assert P.new_person_advance_payer_3vl('spin_off', 1, is_advance_payer=True) is True
    assert P.new_person_advance_payer_3vl('spin_off', 1, is_advance_payer=False) is False
    assert P.new_person_advance_payer_3vl('spin_off', 1) is UNKNOWN                  # исходная функция дала бы True
    assert P.new_person_advance_payer_3vl('split', 3) is False                       # третий год после реорганизации: при любом ответе
    assert P.new_person_advance_payer_3vl('merge', 0) is False                       # не разделение и не выделение
    total = unknown = 0
    for kind, years in product(('split', 'spin_off', 'merge', 'new'), (-1, 0, 1, 2, 3)):
        n, u = _check(P.new_person_advance_payer_3vl, P.new_person_advance_payer, {'reorg_kind': kind, 'years_since_reorg': years},
                      {'is_advance_payer': TF})
        total, unknown = total + n, unknown + u
    assert total == 60 and unknown == 6
    # К-1.7 (развилка Р3.9-К348): в государственном тексте условие относится только к двум последующим периодам
    assert P.new_person_advance_payer_3vl('spin_off', 0, text='kaz') is True          # период реорганизации: без факта
    assert P.new_person_advance_payer_3vl('spin_off', 1, text='kaz') is UNKNOWN
    assert P.new_person_advance_payer_3vl('spin_off', 0, text='rus') is UNKNOWN
    total = unknown = 0
    for kind, years, text in product(('split', 'spin_off', 'merge', 'new'), (-1, 0, 1, 2, 3), ('rus', 'kaz')):
        n, u = _check(P.new_person_advance_payer_3vl, P.new_person_advance_payer, {'reorg_kind': kind, 'years_since_reorg': years, 'text': text},
                      {'is_advance_payer': TF})
        total, unknown = total + n, unknown + u
    assert total == 120 and unknown == 6 + 4          # рус: три периода у двух видов; каз: два последующих периода у двух видов


def test_350_advance_after_declaration_unknown_part42():
    # НК ст. 350 п. 2 пп. 1): одна двенадцатая КПН прошлого периода: 1 200 000 / 12 = 100 000
    f = P.advance_after_declaration_3vl
    no = dict(corrected_expected=False, new_person_reorg=False)                     # корректировки нет, лицо не вновь возникшее при реорганизации
    assert f(1_200_000, digital_assets=False, **no) == pytest.approx(100_000)
    assert f(1_200_000, 2_400_000, digital_assets=True, **no) == pytest.approx(200_000)             # пп. 2) абз. 4
    assert f(1_200_000, 2_400_000, **no) is UNKNOWN                                  # цифровые активы не заданы: 100 000 или 200 000
    assert f(1_200_000, 1_200_000, corrected_expected=False) == pytest.approx(100_000)       # все ветви дают одну сумму
    assert f(1_200_000) is UNKNOWN                                                   # корректировка п. 4 не установлена: исходная функция дала бы 100 000
    assert f(1_200_000, corrected_expected=600_000) == pytest.approx(50_000)         # п. 4: при любых остальных фактах
    assert f(1_200_000, corrected_expected=-5.0) == 0.0                              # п. 4: не может иметь отрицательное значение
    assert f(0.0, digital_assets=False, **no) is UNKNOWN                             # пп. 2) абз. 2: нужна предполагаемая сумма
    assert f(0.0, 600_000, corrected_expected=False) == pytest.approx(50_000)        # КПН прошлого периода 0: по предполагаемой сумме при любом ответе
    assert f(1_200_000, digital_assets=True, **no) is UNKNOWN                        # пп. 2) абз. 4 без предполагаемой суммы
    assert f(None, digital_assets=False, **no) is UNKNOWN
    # К-1.3. НК ст. 350 п. 2 пп. 2) абз. 3: «если вновь возникшее юридическое лицо в результате реорганизации путем разделения или выделения является
    # плательщиком авансовых платежей – в налоговом периоде, в котором осуществлена реорганизация путем разделения или выделения, а также в течение
    # двух последующих налоговых периодов»: авансы исходя из предполагаемой суммы: 2 400 000 / 12 = 200 000, а не 1 200 000 / 12 = 100 000
    assert f(1_200_000, 2_400_000, corrected_expected=False, digital_assets=False, new_person_reorg=True) == pytest.approx(200_000)
    assert f(1_200_000, 2_400_000, corrected_expected=False, digital_assets=False) is UNKNOWN       # признак вновь возникшего лица не задан
    assert f(1_200_000, corrected_expected=False, digital_assets=False, new_person_reorg=True) is UNKNOWN       # предполагаемая сумма не задана
    assert f(1_200_000, corrected_expected=False, digital_assets=False) is UNKNOWN   # исходная функция дала бы 100 000
    # развилка Р3.7-7: КПН прошлого периода только с прибыли КИК
    assert f(500_000, 600_000, False, 500_000, False, zero_after_cfc_exclusion=False, new_person_reorg=False) == 0.0
    assert f(500_000, 600_000, False, 500_000, False, zero_after_cfc_exclusion=True, new_person_reorg=False) == pytest.approx(50_000)
    # None в corrected_expected читается как в исходной функции («корректировки нет»), а не как «неизвестно» (правило обязательного списка; замечание
    # исполнителя 1); False оставлено синонимом. Пример исполнителя 1: КПН прошлого периода 0, предполагаемая сумма None, корректировка None, цифровые
    # активы, вариант Б Р3.7-7: исходная функция до К-1.3 давала 0.0, теперь отвечает ValueError (пп. 2) требует предполагаемую сумму); вариант: UNKNOWN
    assert f(1_200_000, corrected_expected=None, digital_assets=False, new_person_reorg=False) == pytest.approx(100_000)
    assert f(1_200_000, 2_400_000, None, 0.0, True, False, False) == f(1_200_000, 2_400_000, False, 0.0, True, False, False) == pytest.approx(200_000)
    assert f(0.0, None, None, 0.0, True, True, False) is UNKNOWN
    with pytest.raises(ValueError):
        P.advance_after_declaration(0.0, None, None, 0.0, True, True)
    assert f(0.0, 600_000, None, 0.0, True, True, False) == P.advance_after_declaration(0.0, 600_000, None, 0.0, True, True) == pytest.approx(50_000)
    # перебор: «корректировки нет» это None здесь и в исходной функции; предполагаемая сумма перебирается по числам
    adapt = None
    facts = {'expected_kpn': (0.0, 600_000.0, 2_400_000.0), 'corrected_expected': (None, 0.0, 6_000_000.0, 12_000_000.0), 'digital_assets': TF,
             'new_person_reorg': TF}
    total = unknown = 0
    for prev, cfc, sw in product((0.0, 1_200_000.0), (0.0, 1_200_000.0, 200_000.0), TF):
        if cfc > prev:
            continue
        n, u = _check(f, P.advance_after_declaration, {'prev_year_kpn': prev, 'prev_year_cfc_kpn': cfc, 'zero_after_cfc_exclusion': sw}, facts,
                      adapt=adapt)
        total, unknown = total + n, unknown + u
    assert total == 8 * 4 * 5 * 3 * 3 and unknown > 0
    # К-1.3: предполагаемая сумма не задана, остальные факты заданы: UNKNOWN ровно там, где исходная функция требует её (ValueError), иначе суммы равны
    for prev, cfc, sw, d, r in product((0.0, 1_200_000.0), (0.0, 1_200_000.0, 200_000.0), TF, TF, TF):
        if cfc > prev:
            continue
        got = f(prev, UNKNOWN, None, cfc, d, sw, r)
        assert f(prev, None, None, cfc, d, sw, r) is got or f(prev, None, None, cfc, d, sw, r) == got      # None в предполагаемой сумме: как UNKNOWN
        try:
            want = P.advance_after_declaration(prev, None, None, cfc, d, sw, r)
        except ValueError:
            assert got is UNKNOWN, (prev, cfc, sw, d, r, got)
        else:
            assert got == want, (prev, cfc, sw, d, r, got, want)


def test_17_astana_hub_participant_unknown_part42():
    # НК ст. 17 п. 1: зарегистрирован, СГД 1 000 000, доход от приоритетных видов 950 000 (95%)
    f = S.astana_hub_participant_3vl
    assert f(True, 1_000_000, 950_000, own_production_goods=True) is True
    assert f(True, 1_000_000, 950_000, own_production_goods=False) is False
    assert f(True, 1_000_000, 950_000) is UNKNOWN                                    # исходная функция дала бы True
    assert f(True, 1_000_000, 850_000) is False                                      # 85%: при любом ответе
    assert f(False, 1_000_000, 950_000) is False
    assert f(UNKNOWN, 1_000_000, 950_000, own_production_goods=True) is UNKNOWN
    assert f(True, 1_000_000, 950_000, own_production_goods=True, year=2029) is False            # ст. 848 п. 2 пп. 3)
    assert f(True, None, 950_000, own_production_goods=True) is UNKNOWN
    assert f(True, None, 950_000, own_production_goods=False) is False
    total = unknown = 0
    for ti, pi, lo, year in product((0.0, 1_000_000.0), (0.0, 850_000.0, 900_000.0), (0.0, 60_000.0), (2026, 2028, 2029)):
        n, u = _check(f, S.astana_hub_participant, {'total_income': ti, 'priority_ict_income': pi, 'linked_other_income': lo, 'year': year},
                      {'registered_in_fund': TF, 'own_production_goods': TF})
        total, unknown = total + n, unknown + u
    assert total == 324 and unknown > 0


def test_16_agri_coop_provisions_unknown_part42():
    # НК ст. 16 п. 2: земля или пчеловодство
    f = S.agri_coop_provisions_apply_3vl
    assert f(True) is True and f(beekeeping=True) is True
    assert f(False, False) is False
    assert f(False) is UNKNOWN                                                       # исходная функция дала бы False
    assert f() is UNKNOWN
    n, u = _check(f, S.agri_coop_provisions_apply, {}, {'has_land_rights': TF, 'beekeeping': TF})
    assert (n, u) == (9, 3)
