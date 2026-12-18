"""11.42: формулы форм против норм (nk/analysis/formy.py, docs/v3/formy_vs_zakon.md, находки Н3.7-2 ... Н3.7-6)."""
import pytest
from nk.analysis import formy as F
from nk.ipn.other import _two_step
from nk.nds.credit_methods import additional_credit

M = 4325


def test_ip_scale_law_matches_module():
    for x in (0, 1e6, 994_750_000, 1_000_000_000):
        assert F.ip_scale_law(x) == pytest.approx(_two_step(x, 230000 * M, 0.10, 0.15))


def test_ip_scale_form_literal_gives_25_percent():
    """Н3.7-2: облагаемый доход 1 000 000 000: по закону 100 262 500, форма буквально 250 000 000."""
    assert F.ip_scale_law(1_000_000_000) == 100_262_500
    assert F.ip_scale_form_literal(1_000_000_000) == 250_000_000
    assert F.ip_scale_form_literal(1_000_000_000) - F.ip_scale_law(1_000_000_000) == 149_737_500


def test_kpn_floor_form_vs_module():
    """Н3.7-3: КПН 20 при налогооблагаемом доходе 100, удержано у источника 30: модуль -10, форма 0 с переносом 10."""
    from nk.kpn.core import kpn_year, LossBook
    r0 = kpn_year(100, 0, 0, LossBook(), withheld_at_source=30)      # после В3-93: модуль тоже 0 с переносом 10
    assert (r0.kpn, r0.carry) == (0.0, 10.0)
    r1 = kpn_year(0, 0, 0, LossBook(), credits=5, withheld_at_source=3)   # base = 0: не -8
    assert (r1.kpn, r1.carry, r1.credit_unused) == (0.0, 3.0, 5.0)   # В3-95: переносится только удержанное
    r2 = kpn_year(100, 0, 0, LossBook(), credits=50)
    assert (r2.kpn, r2.carry, r2.credit_unused) == (0.0, 0.0, 30.0)   # В3-95: зачёт ст. 346 не переносится
    for b, exp in ((-1, 3.0), (0, 3.0), (1, 2.8)):   # скачка между -1 и 0 нет
        r = kpn_year(b, 0, 0, LossBook(), withheld_at_source=3)
        assert r.kpn == 0.0 and r.carry == pytest.approx(exp)
    r = F.kpn_due_form(100, 0.20, withheld=30)
    assert r == {'due': 0.0, 'carry_withheld': 10.0, 'foreign_credit_unused': 0.0}


def test_kpn_foreign_credit_excess_not_carried():
    r = F.kpn_due_form(100, 0.20, foreign_credit=35)
    assert r['due'] == 0.0 and r['carry_withheld'] == 0.0 and r['foreign_credit_unused'] == 15.0


def test_vat_additional_credit_form_equals_art_490():
    """Н3.7-4 снята: в форме 300.00 импортный НДС (строка 011) входит в 012 и вычитается как 029 В, результат равен ст. 490 п. 4.
    НДСобл 10 000 000, НДСрз 3 000 000, НДСпр 0, НДС импорта 1 000 000: оба способа дают 5 600 000."""
    assert additional_credit(10e6, 3e6, 0) == 5_600_000
    assert F.vat_additional_credit_law(10e6, 3e6, 0) == 5_600_000
    for imp in (0, 1e6, 7.5e6):
        assert F.vat_additional_credit_form(10e6, imp, 3e6, 0) == pytest.approx(5_600_000)
        assert F.vat_additional_credit_form(10e6, imp, 3e6, 2e6) == pytest.approx(F.vat_additional_credit_law(10e6, 3e6, 2e6))


def test_simplified_rate_8_percent_outside_art_726():
    """Н3.7-5: форма 910.01 называет ставку 8%; ст. 726: 4% +-50% = от 2% до 6%."""
    assert not F.simplified_rate_ok_law(0.08)
    assert F.simplified_rate_ok_form(0.08)
    assert F.simplified_rate_ok_law(0.02) and F.simplified_rate_ok_law(0.06)
    assert not F.simplified_rate_ok_law(0.0601)


def test_transport_70_cooperative_has_no_cell():
    """Н3.7-6: сельхозкооператив (ст. 357 п. 2 пп. 2)) вправе уменьшить транспортный налог на 70% (ст. 566 п. 2), в форме 700.00 ячейки G для него нет."""
    assert F.transport_70_law(False, True) and not F.transport_70_form_category(False, True)
    from nk.transport.tax import AGRI_REDUCTION
    assert AGRI_REDUCTION == 0.70


FORMS = 'sources/forms/formy_nalogovoy_otchetnosti_rus.txt'


def _forms_text():
    with open(FORMS, encoding='utf-8') as f:
        return f.read()


def test_n37_8_form_300_09_does_not_exist():
    """Н3.7-8: слово «300.09» в приказе встречается в одной строке (п. 53 пп. 3), четыре раза), приложения 300.09 нет."""
    t = _forms_text()
    lines = [ln for ln in t.splitlines() if '300.09' in ln]
    assert len(lines) == 1 and lines[0].count('300.09') == 4
    assert 'Приложение 300.09' not in t and 'форме 300.09' not in t
    assert 'Пояснение по заполнению формы 300.08' in t


def test_n37_8_numbers():
    r = F.vat_refund_rows_form_literal(row_ii=12_000_000, row_iii=2_000_000, row_iv=3_000_000, row_v=0)
    assert r['total_literal'] == 17_000_000
    assert r['row_ii_net'] == 7_000_000
    assert r['total_sense'] == 12_000_000


def test_n37_9_code13_wording_not_in_code():
    """Н3.7-9: «впервые введённым» в ст. 582, 592, 736 нет; «по созданию новых производств» только в ст. 736 п. 3 пп. 1) (соглашение об инвестициях)."""
    for n in (582, 592, 736):
        with open(f'sources/nk/st_0{n}.txt', encoding='utf-8') as f:
            s = f.read()
        assert 'впервые введенн' not in s
        assert ('по созданию новых производств' in s) == (n == 736)
    assert 'по созданию новых производств' in _forms_text()
    with open('sources/nk/st_0736.txt', encoding='utf-8') as f:
        assert 'Налогообложение лиц, заключивших соглашение об инвестициях' in f.readline()


def test_n37_10_rate_fork():
    base = 100_000_000
    a, b = F.property_rate_individual_business('A'), F.property_rate_individual_business('B')
    assert base * a == 500_000 and base * b == 1_500_000
    assert round((base * b - base * a) / 4325) == 231
    with open('sources/nk/st_0592.txt', encoding='utf-8') as f:
        s = f.read()
    assert 'физическ' not in s.split('6. Юридические лица, определенные')[0]


def test_n37_12_group_disposal_double_deduction():
    """Н3.7-12: группа II, баланс на начало 3 000 000, все активы проданы за 1 000 000: баланс на конец 2 000 000; А: 500 000 (25%) + 2 000 000 = 2 500 000; Б: 2 000 000."""
    a = F.group_disposal_deduction(3_000_000, 1_000_000, 'II', 'A')
    b = F.group_disposal_deduction(3_000_000, 1_000_000, 'II', 'B')
    assert a['balance_end'] == 2_000_000 and a['depreciation'] == 500_000 and a['total_deduction'] == 2_500_000
    assert a['excess_over_balance'] == 500_000 and a['next_opening'] == 0
    assert b['total_deduction'] == 2_000_000 and b['excess_over_balance'] == 0
    assert a['total_deduction'] - b['total_deduction'] == 500_000
    assert (a['total_deduction'] - b['total_deduction']) * 0.20 == 100_000   # КПН 20%


def test_n37_13_form_100_02_typos():
    t = _forms_text()
    assert 'в строке 100.02.0011 II' in t
    assert 'пунктом 2 280 Налогового кодекса' in t
    assert 'двойной норме амортизации в соответствии с пунктом 1 статьи 280' in t
    assert 'двойной норме амортизации в соответствии с пунктом 4 статьи 280' in t


def test_n37_7_opvr_for_self_in_200_00():
    """Н3.7-7 (дополнение): строка 200.00.014 «ОПВР в свою пользу» есть в форме 200.00; в Соцкодексе ст. 248 п. 4 пп. 1) для ИП названы только ОПВ."""
    t = _forms_text()
    assert 'строки 200.00.014 I, 200.00.014 II и 200.00.014 III предназначены для отражения суммы обязательных пенсионных взносов работодателя' in t
    with open('sources/social/st_0248.txt', encoding='utf-8') as f:
        s = f.read()
    p4 = s.split('4. Уплата обязательных пенсионных взносов')[1].split('5. Обязательные профессиональные')[0]
    assert 'работодателя' not in p4
    assert round(850_000 * 0.035 * 12) == 357_000 and round(357_000 / 4325, 1) == 82.5


def test_n37_14_form_200_04_two_bases():
    """Н3.7-14: п. 27 и п. 28 пояснения к форме 200.04 называют разные статьи; ст. 722 это упрощёнка, ст. 755 п. 1 это контракты (СРП)."""
    t = _forms_text()
    assert 'форма 200.04) (далее – форма 200.04) предназначено для исчисления социального налога налогоплательщиками, работающими по контрактам, заключенным с Республикой Казахстан в установленном законодательством порядке в соответствии с пунктом 1 статьи 755' in t
    assert 'в соответствии с пунктом 1 статьи 722 Налогового кодекса (далее – контракты)' in t
    with open('sources/nk/st_0722.txt', encoding='utf-8') as f:
        assert 'упрощенной декларации' in f.read()
    with open('sources/nk/st_0755.txt', encoding='utf-8') as f:
        assert 'соглашении (контракте) о разделе продукции' in f.read()


def test_n37_15_form_100_10_xii_off_by_one():
    t = _forms_text()
    assert 'Государственный фонд социального страхования, относимая на вычеты в соответствии с подпунктом 2) пункта 6 статьи 258' in t
    assert 'относимая на вычеты в соответствии с подпунктом 3) пункта 6 статьи 258' in t
    with open('sources/nk/st_0258.txt', encoding='utf-8') as f:
        s = f.read().split('6. Вычету подлежат расходы налогоплательщика')[1][:400]
    assert s.index('1) отчислениям в ГФСС') < s.index('2) отчислениям в фонд социального медицинского страхования') < s.index('3) обязательным пенсионным взносам работодателя')
    assert round(20_000_000 * 0.035) == 700_000


def test_n37_16_17_missing_references():
    """Н3.7-16, Н3.7-17: проверка существования ссылок приказа на НК (nk/analysis/formy_otsylki.py)."""
    from nk.analysis import formy_otsylki as FO
    assert FO.check('5', None, '355') == 'нет пункта' and FO.check('7', None, '355') == 'нет пункта'
    assert FO.check('4', None, '297') == 'нет пункта'
    assert FO.check('8', None, '339') == 'нет пункта'
    assert FO.check('4', None, '303') == 'нет пункта'
    assert FO.check('5', None, '329') == 'нет пункта' and FO.check('2', None, '329') == 'есть'
    assert FO.check('5', '4', '335') == 'есть' and FO.check('8', None, '335') == 'есть' and FO.check('11', None, '335') == 'есть'
    assert FO.check('1-3', None, '346') == 'есть'
    assert round(2_000_000 / 4325) == 462
    inc, облагаемые, exp = 10_000_000, 2_000_000, 8_000_000
    assert (облагаемые - exp * облагаемые / inc) * 0.2 == 80_000


def test_n31_1_form_300_00_031_reads_449():
    """Н3.1-1 (дополнение): форма 300.00.031 ссылается на пп. 3) п. 1 ст. 449; ст. 510 п. 3 ссылается на ст. 439 (ИПН у источника)."""
    assert 'подпункте 3) пункта 1 статьи 449 Налогового кодекса' in _forms_text()
    with open('sources/nk/st_0510.txt', encoding='utf-8') as f:
        assert 'подпункте 3) пункта 1 статьи 439' in f.read()
    with open('sources/nk/st_0449.txt', encoding='utf-8') as f:
        assert 'оборот в виде остатков товаров при снятии налогоплательщика с регистрационного учета' in f.read()
    with open('sources/nk/st_0439.txt', encoding='utf-8') as f:
        assert 'индивидуальн' not in f.readline() and 'облагаемого дохода физического лица' in open('sources/nk/st_0439.txt', encoding='utf-8').readline()
    assert round(10_000_000 * 0.16) == 1_600_000


def test_formy_all_nk_refs_exist_and_n37_19_form_220():
    """11.31 (В3-10): все ссылки на статьи НК в приказе (1 481) существуют; форма 220.00 п. 21 ссылается на ст. 357 (КПН) вместо ст. 363 пп. 4) (Н3.7-19)."""
    from nk.analysis.formy_otsylki_vse import run, title
    rows = run()
    assert len(rows) >= 1400
    assert all(r['итог'] != 'нет статьи' for r in rows)
    assert title('357').startswith('Статья 357. Ставки налога') and 'индивидуального' not in open('sources/nk/st_0357.txt', encoding='utf-8').read().split('\n')[1]
    assert any(r['статья'] == '357' and r['строка_файла'] == 3471 for r in rows)


def test_n37_22_wrong_subject_refs_in_forms():
    """Н3.7-22: в приказе ссылки на ст. 662, 294, 644 по предмету не те (пошлина, долгосрочные контракты, радиочастотный спектр)."""
    from nk.analysis.formy_otsylki_vse import title
    assert 'пошлин' in open('sources/nk/st_0662.txt', encoding='utf-8').read().lower()
    assert 'долгосрочн' in open('sources/nk/st_0294.txt', encoding='utf-8').read().lower()
    assert 'радиочастотн' in open('sources/nk/st_0644.txt', encoding='utf-8').read().lower()
    assert 'двенадцати месяцев' in open('sources/nk/st_0679.txt', encoding='utf-8').read()
    assert title('20').startswith('Статья 20. Государство с льготным налогообложением')
    forms = open('sources/forms/formy_nalogovoy_otchetnosti_rus.txt', encoding='utf-8').read()
    assert 'двухлетнего периода со дня выплаты аванса' in forms
