"""Правки ядра по итогам перепроверки: nk/transition.py (пачка p41). Ожидаемые значения по тексту норм (ссылки в комментариях)."""
from datetime import date

import pytest

from nk import transition as T


# --- _years, held_at_least: закон о правовых актах ст. 14 п. 2; развилка Р-3 ---

def test_years_29_february():
    # закон о правовых актах ст. 14 п. 2: годовой срок от 29.02.2024 истекает 28.02.2025 (в феврале 2025 нет 29-го): 1 год
    assert T._years(date(2024, 2, 29), date(2025, 2, 28)) == 1
    assert T._years(date(2024, 2, 29), date(2025, 2, 27)) == 0
    # в високосном 2028 году годовщина 29.02.2028: на 28.02.2028 три полных года, на 29.02.2028 четыре
    assert T._years(date(2024, 2, 29), date(2028, 2, 28)) == 3
    assert T._years(date(2024, 2, 29), date(2028, 2, 29)) == 4
    # сохранение: обычная годовщина
    assert T._years(date(2025, 1, 1), date(2026, 1, 1)) == 1 and T._years(date(2025, 1, 2), date(2026, 1, 1)) == 0


def test_years_mode_r3():
    # Р-3: А (calendar) годовщина 01.03.2024, на 29.02.2024 лет 0; Б (days): 01.03.2023-29.02.2024 = 365 дней, 1 год
    assert T._years(date(2023, 3, 1), date(2024, 2, 29)) == 0
    assert T._years(date(2023, 3, 1), date(2024, 2, 29), 'days') == 1
    with pytest.raises(ValueError):
        T._years(date(2023, 3, 1), date(2024, 2, 29), 'Days')


def test_held_at_least_29_february():
    # ст. 841 пп. 1), закон о правовых актах ст. 14 п. 2: регистрация 29.02.2024, один год истекает 28.02.2025
    assert T.held_at_least(date(2024, 2, 29), date(2025, 2, 28), 1) is True
    assert T.held_at_least(date(2024, 2, 29), date(2025, 2, 27), 1) is False
    assert T.held_at_least(date(2023, 3, 1), date(2024, 2, 29), 1, 'days') is True


# --- _before_start: защита переключателя boundary; suspended: область действия (НК ст. 848 п. 1) ---

def test_before_start_boundary_values():
    # Р2-4-20: 31.12.2025 «до 1 января 2026 года» при любом варианте; 01.01.2026: А «после», Б «до»
    assert T._before_start(date(2025, 12, 31), 'A') is True
    assert T._before_start(date(2026, 1, 1), 'A') is False and T._before_start(date(2026, 1, 1), 'B') is True
    for bad in ('Б', 'В', 'C', 'b'):
        with pytest.raises(ValueError):
            T._before_start(date(2025, 12, 31), bad)


def test_suspended_scope():
    # ст. 841-843: приостановка до 1 января 2028 года; ст. 848 п. 1: Кодекс действует с 01.01.2026
    assert T.suspended(date(2026, 1, 1)) is True and T.suspended(date(2027, 12, 31)) is True
    assert T.suspended(date(2028, 1, 1)) is False
    with pytest.raises(ValueError):
        T.suspended(date(2025, 12, 31))


# --- housing_exempt: НК ст. 841 пп. 1) (редакция ст. 382 п. 5 пп. 1)) ---

def test_housing_exempt_p41():
    # boundary вне ('A', 'B'): ValueError (карточка 5/housing_exempt, строка 1)
    assert T.housing_exempt(date(2026, 1, 1), date(2027, 1, 2), 'A') is False   # регистрация с 01.01.2026 (А): два года не прошли
    with pytest.raises(ValueError):
        T.housing_exempt(date(2026, 1, 1), date(2027, 1, 2), 'C')
    # строка карточки «29.02.2024 - 28.02.2025»: продажа 2025 года вне области Кодекса (ст. 848 п. 1, правка suspended): ValueError
    with pytest.raises(ValueError):
        T.housing_exempt(date(2024, 2, 29), date(2025, 2, 28))
    # Р-3: регистрация 01.03.2026, продажа 29.02.2028: основная норма (с 2028), два года: А годовщина 01.03.2028, False; Б 730 дней, True
    assert T.housing_exempt(date(2026, 3, 1), date(2028, 2, 29)) is False
    assert T.housing_exempt(date(2026, 3, 1), date(2028, 2, 29), mode='days') is True
    # ст. 841 пп. 1) «расположенных на территории Республики Казахстан»: жильё за рубежом, 01.03.2025-01.03.2026 (год есть)
    assert T.housing_exempt(date(2025, 3, 1), date(2026, 3, 1)) is True
    assert T.housing_exempt(date(2025, 3, 1), date(2026, 3, 1), in_kz=False) is False
    # сохранение: Н2-4-36
    assert T.housing_exempt(date(2025, 12, 31), date(2027, 1, 1)) is True and T.housing_exempt(date(2026, 1, 1), date(2027, 1, 1)) is False


def test_housing_exempt_29_february_in_period():
    # ст. 382 п. 5 пп. 1) (с 2028 года), закон о правовых актах ст. 14 п. 2: регистрация 29.02.2028, два года истекают 28.02.2030
    assert T.housing_exempt(date(2028, 2, 29), date(2030, 2, 28)) is True
    assert T.housing_exempt(date(2028, 2, 29), date(2030, 2, 27)) is False
    # то же по ДДУ (регистрация) и для земли
    assert T.housing_ddu_exempt(date(2028, 2, 29), None, date(2030, 2, 28)) is True
    assert T.land_exempt(date(2028, 2, 29), date(2030, 2, 28)) is True and T.land_exempt(date(2028, 2, 29), date(2030, 2, 27)) is False


# --- land_exempt: НК ст. 841 пп. 1) (редакция ст. 382 п. 5 пп. 4)) ---

def test_land_exempt_p41():
    assert T.land_exempt(date(2026, 1, 1), date(2027, 6, 1), True, 'A') is False   # право с 01.01.2026 (А): два года
    with pytest.raises(ValueError):
        T.land_exempt(date(2026, 1, 1), date(2027, 6, 1), True, 'В')            # кириллическая «В»
    # Р-3: право 01.03.2026, продажа 29.02.2028 (основная норма, два года): А False, Б (730 дней) True
    assert T.land_exempt(date(2026, 3, 1), date(2028, 2, 29), True, 'A') is False
    assert T.land_exempt(date(2026, 3, 1), date(2028, 2, 29), True, 'A', 'days') is True
    # участок за пределами РК: освобождения нет
    assert T.land_exempt(date(2025, 6, 1), date(2026, 6, 1), True, 'A') is True
    assert T.land_exempt(date(2025, 6, 1), date(2026, 6, 1), True, 'A', in_kz=False) is False


# --- housing_ddu_exempt: НК ст. 841 пп. 1) (редакция ст. 382 п. 5 пп. 2)) ---

def test_housing_ddu_exempt_p41():
    # регистрация 01.03.2025 (до 2026, один год): продажа 01.03.2026 освобождена; за рубежом нет
    assert T.housing_ddu_exempt(date(2025, 3, 1), None, date(2026, 3, 1)) is True
    assert T.housing_ddu_exempt(date(2025, 3, 1), None, date(2026, 3, 1), in_kz=False) is False
    # ст. 382 п. 5 пп. 2) в основной редакции (продажа 2028 года и позже): договор 01.03.2024, продажа 01.03.2028: три года, освобождено;
    # нежилое помещение по ДДУ в перечень пп. 2) не входит
    assert T.housing_ddu_exempt(None, date(2024, 3, 1), date(2028, 3, 1)) is True
    assert T.housing_ddu_exempt(None, date(2024, 3, 1), date(2028, 3, 1), kind='other') is False
    # приостановка: договор 01.03.2024 (до 2026, два года), продажа 01.03.2026: освобождено; нежилое: нет
    assert T.housing_ddu_exempt(None, date(2024, 3, 1), date(2026, 3, 1)) is True
    assert T.housing_ddu_exempt(None, date(2024, 3, 1), date(2026, 3, 1), kind='other') is False
    with pytest.raises(ValueError):
        T.housing_ddu_exempt(None, date(2024, 3, 1), date(2026, 3, 1), kind='commercial')
    # Р-3: регистрация 01.03.2026 (после, два года), продажа 29.02.2028 (основная норма): А False, Б True
    assert T.housing_ddu_exempt(date(2026, 3, 1), None, date(2028, 2, 29)) is False
    assert T.housing_ddu_exempt(date(2026, 3, 1), None, date(2028, 2, 29), mode='days') is True


# --- real_estate_gain_taxable: НК ст. 842 (редакция ст. 383 п. 1 пп. 1), 2)), ст. 383 п. 1 ---

def test_real_estate_gain_switch_values():
    f = T.real_estate_gain_taxable
    # регистрация 01.01.2026 (А: «после», два года), продажа 02.01.2027: доход
    assert f(date(2026, 1, 1), date(2027, 1, 2), 'housing', 'A') is True
    with pytest.raises(ValueError):
        f(date(2026, 1, 1), date(2027, 1, 2), 'housing', 'C')
    # Р3.9-185: ДДУ 01.03.2023, регистрация 15.02.2026, продажа 01.06.2026: А освобождение по сроку от договора (дохода нет)
    assert f(date(2026, 2, 15), date(2026, 6, 1), 'housing', 'A', date(2023, 3, 1), 'A') is False
    with pytest.raises(ValueError):
        f(date(2026, 2, 15), date(2026, 6, 1), 'housing', 'A', date(2023, 3, 1), 'C')
    # вид вне перечня: ValueError (а не «земля» с освобождением по сроку)
    assert f(date(2024, 1, 1), date(2026, 6, 1), 'housing') is False    # до 2026, один год: дохода нет
    with pytest.raises(ValueError):
        f(date(2024, 1, 1), date(2026, 6, 1), 'commercial')


def test_real_estate_gain_conditions():
    f = T.real_estate_gain_taxable
    # ст. 842 пп. 2): назначение не сохранялось до реализации: участок по ст. 383 п. 1 пп. 3), доход при любом сроке
    assert f(date(2025, 6, 1), date(2026, 6, 1), 'land') is False                    # до 2026, один год: дохода нет
    assert f(date(2025, 6, 1), date(2026, 6, 1), 'land', purpose_ok=False) is True
    # Р-9: участок под парковочные места три года во владении: А дохода нет, Б доход
    assert f(date(2023, 6, 1), date(2026, 6, 1), 'land', parking_land=True) is False
    assert f(date(2023, 6, 1), date(2026, 6, 1), 'land', parking_land=True, parking_land_variant='B') is True
    # ст. 383 п. 1 пп. 4): квартира за пределами РК 3,4 года во владении: доход независимо от срока
    assert f(date(2023, 1, 1), date(2026, 6, 1)) is False
    assert f(date(2023, 1, 1), date(2026, 6, 1), in_kz=False) is True
    # ст. 383 п. 1 ч. 3: квартира получена 01.03.2026 дарением при расторжении брака, совместная собственность с 2020 года: срок с 2020
    assert f(date(2026, 3, 1), date(2026, 9, 1)) is True
    assert f(date(2026, 3, 1), date(2026, 9, 1), spouses_joint_reg=date(2020, 5, 1)) is False
    # Р-3: регистрация 01.03.2026, продажа 29.02.2028 (основная норма, два года): А доход (годовщина 01.03.2028), Б 730 дней, дохода нет
    assert f(date(2026, 3, 1), date(2028, 2, 29)) is True
    assert f(date(2026, 3, 1), date(2028, 2, 29), mode='days') is False


# --- investment_contract_terms_survive: НК ст. 837-839 ---

def test_investment_contract_terms_p41():
    f = T.investment_contract_terms_survive
    s, e = date(2020, 6, 1), date(2030, 12, 31)
    # ст. 837 п. 2: гарантия стабильности по соглашению об инвестиционных обязательствах без слов «до истечения срока действия»
    assert f(s, date(2027, 1, 1), e, False, False, 'obligations_agreement') == {'stability': True, 'preferences': False, 'vat_import_exemption': False}
    assert f(s, date(2031, 1, 1), e, False, False, 'obligations_agreement') == {'stability': True, 'preferences': False, 'vat_import_exemption': False}
    # срок по Предпринимательскому кодексу передаёт вызывающий
    assert f(s, date(2031, 1, 1), e, False, False, 'obligations_agreement', obligations_guarantee_end=date(2030, 12, 31))['stability'] is False
    # соглашение подписано с 01.01.2026: не сохраняется
    assert f(date(2026, 2, 1), date(2027, 1, 1), e, instrument='obligations_agreement')['stability'] is False
    # ст. 839: «за исключением инвестиционного приоритетного проекта и инвестиционного стратегического проекта»
    vat = {'stability': False, 'preferences': False, 'vat_import_exemption': True}
    none = {'stability': False, 'preferences': False, 'vat_import_exemption': False}
    assert f(s, date(2027, 1, 1), e, False, False, 'investment_contract_vat') == vat
    assert f(s, date(2027, 1, 1), e, True, False, 'investment_contract_vat') == none
    assert f(s, date(2027, 1, 1), e, False, False, 'investment_contract_vat', strategic_project=True) == none
    # без instrument: vat_import_only (инвестконтракт ст. 839) сохраняет только освобождение
    assert f(s, date(2027, 1, 1), e, False, True, None) == vat
    assert f(s, date(2027, 1, 1), e, False, True, None, strategic_project=True) == none
    # приоритетный проект с 2018 года (ст. 837 п. 1 пп. 2)): преференции и стабильность, освобождения ст. 839 нет
    assert f(s, date(2027, 1, 1), e, True, True, None) == {'stability': True, 'preferences': True, 'vat_import_exemption': False}
    assert f(s, date(2027, 1, 1), e, False, False, None) == {'stability': True, 'preferences': True, 'vat_import_exemption': False}


# --- snr_transition: НК ст. 840 ---

def test_snr_transition_notified_but_conditions_unmet():
    f = T.snr_transition
    # ст. 840 п. 1 снимает с учёта ИП только «не представившие ... уведомление»; уведомление подано, условия ст. 723 не выполнены:
    # п. 3 (не представившие уведомление «в соответствии с пунктом 2»): общеустановленный порядок
    assert f('патент', True, True, False, False) == 'general'
    assert f('патент', True, True, False, True) == 'simplified'
    # КФХ (п. 3: «кроме ... применяющих специальный налоговый режим для крестьянских или фермерских хозяйств»): свой режим
    assert f('кфх', True, False, True, False) == 'farm'
    # сохранение: не подал уведомление, патент: самозанятый; прочие: общеустановленный
    assert f('патент', False, True) == 'self_employed' and f('розничный', False) == 'general'


def test_snr_transition_farm_two_regimes():
    # ст. 716 п. 3: КФХ указывает в уведомлении два режима (КФХ и упрощённая декларация)
    f = T.snr_transition
    assert f('розничный', True, False, True, True, notice_both_regimes=True) == 'farm+simplified'
    assert f('розничный', True, False, True, True) == 'simplified'
    with pytest.raises(ValueError):
        f('розничный', True, False, False, True, notice_both_regimes=True)


def test_snr_transition_dates():
    f = T.snr_transition
    # ст. 840 п. 2 ч. 2: дата прекращения прежнего режима и начала упрощённой декларации: дата введения Кодекса, 01.01.2026
    assert f('розничный', True, False, False, True, with_dates=True) == {'regime': 'simplified', 'start': date(2026, 1, 1), 'ip_deregistered': None}
    # п. 1 ч. 2: дата снятия с учёта ИП: 01.01.2026; ч. 3: начало режима самозанятых: дата первого чека
    assert f('патент', False, True, False, True, with_dates=True, first_check=date(2026, 3, 5)) == \
        {'regime': 'self_employed', 'start': date(2026, 3, 5), 'ip_deregistered': date(2026, 1, 1)}
    # места без сети: месяц первого платёжного документа (ст. 720 п. 3)
    assert f('патент', False, True, False, True, with_dates=True, no_telecom=True, first_payment_doc_month=date(2026, 4, 20)) == \
        {'regime': 'self_employed', 'start': date(2026, 4, 1), 'ip_deregistered': date(2026, 1, 1)}
    # ни чека, ни платёжного документа: снят с учёта ИП, самозанятым ещё не является
    assert f('патент', False, True, False, True, with_dates=True) == {'regime': None, 'start': None, 'ip_deregistered': date(2026, 1, 1)}
    # без with_dates прежний ответ строкой
    assert f('патент', False, True, False, True) == 'self_employed'


# --- insurer_2026_adjustments: НК ст. 844 ---

def test_insurer_2026_p41():
    f = T.insurer_2026_adjustments
    # п. 2 «вправе отнести на вычеты»: право не использовано, вычет 0
    assert f(pos_profit_diff=20)['deduction'] == 20
    assert f(pos_profit_diff=20, deduction_claimed=False)['deduction'] == 0
    # п. 1, 3: круг лиц: страховая, перестраховочная, ЭКА; иная организация (банк): доходов по ст. 844 нет
    assert f(ifrs17_retained_earnings_increase=100)['income'] == 100
    assert f(ifrs17_retained_earnings_increase=100, payer='other')['income'] == 0
    assert f(neg_profit_diff=30, payer='eca')['income'] == 30 and f(neg_profit_diff=30, payer='reinsurer')['income'] == 30
    assert f(neg_profit_diff=30, payer='other')['income'] == 0
    with pytest.raises(ValueError):
        f(neg_profit_diff=30, payer='bank')
    # п. 3 ч. 2: ЭКА: разница по отчётности Нацбанка -30, по отчётности органа торговой деятельности -40: доход 40
    assert f(neg_profit_diff=30, payer='eca', trade_neg_profit_diff=40)['income'] == 40
    with pytest.raises(ValueError):
        f(neg_profit_diff=30, trade_neg_profit_diff=40)
    # diff_reading вне ('A', 'B') и без diffs_by_year: ValueError
    assert f(neg_profit_diff=30, diff_reading='A')['income'] == 30
    with pytest.raises(ValueError):
        f(neg_profit_diff=30, diff_reading='C')
    # сохранение
    assert f(100, 20, 30, 10) == {'income': 130, 'deduction': 30, 'net': 100}
