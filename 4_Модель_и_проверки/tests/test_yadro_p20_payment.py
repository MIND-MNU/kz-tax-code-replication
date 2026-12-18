"""Правки ядра по сплошной перепроверке, пачка p20: nk/kpn/payment.py (НК ст. 346, 348-350)."""
import pytest

from nk.kpn import payment as P


# --- new_person_advance_payer (НК ст. 348 п. 1 пп. 2), 4)-6), п. 2) ---

def test_new_person_reorg_kind_out_of_list():
    # Перечень видов: опечатка 'spinoff' не должна молча давать «не плательщик»
    assert P.new_person_advance_payer('spin_off', 0, True, 'rus') is True
    with pytest.raises(ValueError):
        P.new_person_advance_payer('spinoff', 0, True, 'rus')
    assert P.new_person_advance_payer('merge', 0) is False          # иной вид реорганизации: ч. 2 пп. 2) не применяется
    assert P.new_person_advance_payer('new', 0) is False


def test_new_person_digital_assets_348_p2():
    # НК ст. 348 п. 2: на лиц в сфере цифровых активов исключения пп. 1)-9) п. 1 не распространяются: условие
    # «если реорганизованное ... исчисляло авансовые платежи» не снимает обязанность
    assert P.new_person_advance_payer('split', 1, False, 'rus') is False
    assert P.new_person_advance_payer('split', 1, False, 'rus', digital_assets=True) is True


def test_new_person_hub_participant_348_p1_pp6():
    # НК ст. 348 п. 1 пп. 6): участник «Астана Хаб» не плательщик авансов (до 01.01.2029, ст. 848 п. 2 пп. 3))
    assert P.new_person_advance_payer('split', 1, True, 'rus') is True
    assert P.new_person_advance_payer('split', 1, True, 'rus', hub_participant=True) is False
    assert P.new_person_advance_payer('split', 1, True, 'rus', hub_participant=True, year=2029) is True
    # п. 2 сильнее пп. 6)
    assert P.new_person_advance_payer('split', 1, True, 'rus', hub_participant=True, digital_assets=True) is True


def test_new_person_exempt_category_348_p1_pp4_pp5():
    # НК ст. 348 п. 1 пп. 4) (НКО по ст. 329 п. 1, ст. 330) и пп. 5) (организации лиц с инвалидностью по ст. 331)
    assert P.new_person_advance_payer('split', 1, True, 'rus', exempt_category=True) is False
    assert P.new_person_advance_payer('spin_off', 0, True, 'kaz', exempt_category=True) is False


# --- advance_payer (НК ст. 348, ст. 349 п. 1, ст. 329, ст. 331) ---
# Порог НК ст. 348 п. 1 пп. 1) на 2026 год: 600 000 x МРП 2024 года 3 692 = 2 215 200 000

def test_advance_payer_sgd_year_348_p1_pp1():
    # НК ст. 348 п. 1 пп. 1): СГД «за налоговый период, предшествующий предыдущему»: для 2026 года это 2024 год
    assert P.advance_payer(3_000_000_000, 3692) is True
    assert P.advance_payer(3_000_000_000, 3692, sgd_year=2024) is True
    with pytest.raises(ValueError):
        P.advance_payer(3_000_000_000, 3692, sgd_year=2025)          # СГД предыдущего (2025) периода: не та величина


def test_advance_payer_p3_excluded_income():
    # НК ст. 348 п. 3 пп. 1)-3): 2 300 000 000 - 200 000 000 = 2 100 000 000 <= 2 215 200 000: не плательщик
    assert P.advance_payer(2_300_000_000, 3692) is True
    assert P.advance_payer(2_300_000_000, 3692, sgd_excluded_p3=200_000_000) is False


def test_advance_payer_spin_off_348_p1_pp2_ch2():
    # НК ст. 348 п. 1 пп. 2) ч. 2: выделенное из плательщика авансов лицо плательщик в периоде реорганизации и двух последующих
    assert P.advance_payer(3_000_000_000, 3692, True, False, False, False, 2026) is False
    assert P.advance_payer(3_000_000_000, 3692, True, False, False, False, 2026, reorg_kind='spin_off', years_since_reorg=0) is True
    assert P.advance_payer(3_000_000_000, 3692, True, reorg_kind='spin_off', years_since_reorg=1, reorg_parent_advance_payer=False) is False
    assert P.advance_payer(3_000_000_000, 3692, True, reorg_kind='merge', years_since_reorg=0) is False


def test_advance_payer_first_quarter_349_p1():
    # НК ст. 349 п. 1: за I квартал платят только бывшие плательщиками авансов в предыдущем периоде
    assert P.advance_payer(3_000_000_000, 3692, quarter=1) is True
    assert P.advance_payer(3_000_000_000, 3692, quarter=1, prev_period_advance_payer=False) is False
    assert P.advance_payer(3_000_000_000, 3692, quarter=2, prev_period_advance_payer=False) is True
    with pytest.raises(ValueError):
        P.advance_payer(3_000_000_000, 3692, quarter=5)


def test_advance_payer_nonprofit_329():
    # НК ст. 348 п. 1 пп. 4), ст. 329 п. 1, 3: исключение только у НКО, отвечающей условиям ч. 1 п. 1 и не в форме АО, учреждения, потребкооператива
    ok = dict(public_interest=True, no_profit_purpose=True, no_distribution=True, form='fund')
    assert P.advance_payer(3_000_000_000, 3692, nonprofit=ok) is False
    assert P.advance_payer(3_000_000_000, 3692, nonprofit=dict(ok, no_profit_purpose=False)) is True
    assert P.advance_payer(3_000_000_000, 3692, nonprofit=dict(ok, no_distribution=False)) is True
    assert P.advance_payer(3_000_000_000, 3692, nonprofit=dict(ok, public_interest=False)) is True
    assert P.advance_payer(3_000_000_000, 3692, nonprofit=dict(ok, form='institution')) is True


def test_advance_payer_disabled_org_331():
    # НК ст. 348 п. 1 пп. 5), ст. 331 п. 1: 51 % численности и 51 % фонда оплаты за отчётный и предшествующий периоды
    ok = dict(avg_disabled=12, avg_workers=20, disabled_wage=6_000_000, total_wage=10_000_000, prev=(12, 20, 6_000_000, 10_000_000),
              income_share_participation=0.95, double_employment=False, disabled_count=12)
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=ok) is False
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(ok, avg_disabled=10)) is True                   # 50 % численности
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(ok, disabled_wage=5_000_000)) is True          # 50 % фонда оплаты
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(ok, prev=(8, 20, 6_000_000, 10_000_000))) is True   # 40 % в прошлом периоде
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(ok, prev=None, new_org=True)) is False         # вновь созданная: период регистрации
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(ok, prev=None, long_term_contract_all_period_ok=False)) is True
    # п. 1 и п. 2 при чтении «условия статьи» (disabled_reading='all', по умолчанию; развилка Р3.9-К348-1)
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(ok, income_share_participation=0.89)) is True
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(ok, double_employment=True)) is True
    # было True (требовалось уменьшение по п. 3, численность от 3); по норме п. 3 задаёт размеры уменьшения, а не условия (ст. 331 п. 2, 3,
    # st_0331.txt:8-13): 2 работника с инвалидностью при выполненных п. 1 и 2: не плательщик авансов (I11b)
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(ok, disabled_count=2)) is False
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(ok, disabled_count=2), disabled_reading='p1') is False
    with pytest.raises(ValueError):
        P.advance_payer(3_000_000_000, 3692, disabled_org=ok, disabled_reading='x')


def test_advance_payer_not_kpn_payer_348_p1():
    # НК ст. 348 п. 1: плательщики авансов из числа плательщиков КПН; госучреждение не плательщик КПН (ст. 233 п. 2)
    assert P.advance_payer(3_000_000_000, 3692, kpn_payer=False) is False
    assert P.advance_payer(3_000_000_000, 3692, kpn_payer=False, digital_assets=True) is False


# --- advance_after_declaration (НК ст. 350 п. 1, 2, 4) ---
from datetime import date


def test_after_decl_correction_deadline_350_p4():
    # НК ст. 350 п. 4 ч. 2: дополнительный расчёт «не позднее 31 декабря отчетного налогового периода»:
    # в срок: 3 600 000 / 12 = 300 000; после срока корректировки нет: 1 200 000 / 12 = 100 000
    f = P.advance_after_declaration
    assert f(1_200_000, None, 3_600_000, 0.0, False, False, False) == 300_000
    assert f(1_200_000, None, 3_600_000, 0.0, False, False, False, correction_filed_on=date(2026, 12, 31)) == 300_000
    assert f(1_200_000, None, 3_600_000, 0.0, False, False, False, correction_filed_on=date(2027, 1, 5)) == 100_000
    # развилка Р3.9-53, Б1: предел ст. 116 п. 3 пп. 4) «последний рабочий день»: 31.12.2028 воскресенье, последний рабочий 29.12.2028
    assert f(1_200_000, None, 3_600_000, correction_filed_on=date(2028, 12, 30), year=2028) == 300_000
    assert f(1_200_000, None, 3_600_000, correction_filed_on=date(2028, 12, 30), year=2028,
             correction_deadline_reading='last_workday') == 100_000
    with pytest.raises(ValueError):
        f(1_200_000, None, 3_600_000, correction_deadline_reading='x')


def test_after_decl_reorg_kind_350_p2_pp2():
    # НК ст. 350 п. 2 пп. 2) абз. 3: только разделение и выделение, период реорганизации и два последующих, лицо плательщик авансов
    f = P.advance_after_declaration
    assert f(1_200_000, 2_400_000, None, 0.0, False, False, True) == 200_000              # 2 400 000 / 12
    assert f(1_200_000, 2_400_000, reorg_kind='spin_off', years_since_reorg=2) == 200_000
    assert f(1_200_000, 2_400_000, reorg_kind='merge', years_since_reorg=0) == 100_000    # слияние: пп. 1), 1 200 000 / 12
    assert f(1_200_000, 2_400_000, reorg_kind='split', years_since_reorg=3) == 100_000    # третий последующий период: пп. 1)
    assert f(1_200_000, 2_400_000, reorg_kind='split', years_since_reorg=1, reorg_new_person_payer=False) == 100_000


def test_after_decl_first_quarter_month_350_p2():
    # НК ст. 350 п. 1, 2: авансы после декларации только за месяцы II-IV кварталов; за I квартал ст. 349
    f = P.advance_after_declaration
    assert f(1_200_000, None, None, 0.0, False, False, False) == 100_000
    assert f(1_200_000, None, None, 0.0, False, False, False, month=3) == 0
    assert f(1_200_000, None, None, 0.0, False, False, False, month=4) == 100_000
    with pytest.raises(ValueError):
        f(1_200_000, month=13)


def test_after_decl_negative_prev_kpn_350_p2_pp1():
    # НК ст. 350 п. 2 пп. 1): одна двенадцатая КПН прошлого периода по ст. 345 п. 1 (минимума ноль в ст. 345 п. 1 нет):
    # -120 000 / 12 = -10 000; запрет отрицательного значения в п. 4 сказан только «с учетом таких корректировок»
    f = P.advance_after_declaration
    # было: 'literal' по умолчанию, -10 000; по норме аванс это сумма к уплате, отрицательной суммы ст. 350 не предписывает, по умолчанию 0
    # (ст. 350 п. 1, п. 4, п. 5); буквальное прочтение остаётся переключателем
    assert f(-120_000, 2_400_000, None, 0.0, False, False, False, negative_prev_kpn='literal') == -10_000
    assert f(-120_000, 2_400_000, None, 0.0, False, False, False) == 0
    assert f(-120_000, 2_400_000, None, 0.0, False, False, False, negative_prev_kpn='zero') == 0
    assert f(-120_000, 2_400_000, None, 0.0, False, False, False, negative_prev_kpn='expected') == 200_000   # как нулевой: пп. 2)
    assert f(-120_000, None, 0.0) == 0                                                                      # п. 4: после корректировки не меньше нуля
    with pytest.raises(ValueError):
        f(1_200_000, negative_prev_kpn='x')


# --- cfc_credit_kpn (НК ст. 346 п. 4, ст. 332 п. 1) ---

def test_cfc_profit_reference_228_346_p4():
    # Н-38: «П ... включенная в объект обложения резидента в соответствии со статьей 228»: буквально П = 0, зачёт 0
    f = P.cfc_credit_kpn
    assert f(10_000_000, 0.5, 20, False, False, True) == 1_000_000             # 10 000 000 x 0,5 x 20 % (отсылка как ст. 335)
    assert f(10_000_000, 0.5, 20, False, False, True, profit_reference='228') == 0
    with pytest.raises(ValueError):
        f(10_000_000, 0.5, 20, profit_reference='x')


def test_cfc_rate_without_kz_withheld_346_p4():
    # Сэ «без учета подоходного налога, в том числе удержанного у источника выплаты в РК с доходов ... пункта 5 статьи 335»:
    # 20 - 5 = 15; 10 000 000 x 0,5 x 15 % = 750 000
    assert P.cfc_credit_kpn(10_000_000, 0.5, 20, False, False, True, kz_withheld_rate_pct=5) == 750_000


def test_cfc_documents_each_346_p4():
    # пять документов части восьмой п. 4: нет любого из них: зачёта нет
    f = P.cfc_credit_kpn
    assert f(10_000_000, 0.5, 20, documents=(True,) * 5) == 1_000_000
    for i in range(5):
        docs = tuple(j != i for j in range(5))
        assert f(10_000_000, 0.5, 20, False, False, True, documents=docs) == 0
    with pytest.raises(ValueError):
        f(10_000_000, 0.5, 20, documents=(True,) * 4)


def test_cfc_max_rate_two_states_346_p4():
    # ч. 3 п. 4: налог в двух и более государствах: максимальная Сэ: 10 000 000 x 0,5 x 8 % = 400 000
    f = P.cfc_credit_kpn
    assert f(10_000_000, 0.5, 5, False, False, True) == 250_000
    assert f(10_000_000, 0.5, 5, False, False, True, other_state_rates_pct=(8,)) == 400_000


def test_cfc_direct_and_indirect_paths_346_p4():
    # ч. 4 п. 4: отдельно по прямому и косвенному владению, сумма: 10 000 000 x 0,3 x 5 % + 10 000 000 x 0,2 x 8 % = 150 000 + 160 000
    assert P.cfc_credit_kpn(10_000_000, 0.3, 5, False, False, True, additional_paths=((0.2, 8),)) == 310_000


def test_cfc_status_332_p1():
    # НК ст. 332 п. 1: не КИК: прибыль не включается, зачёта нет (через nk.kpn2.cfc_status.is_cfc)
    f = P.cfc_credit_kpn
    base = dict(legal_entity_or_other_form=True, treaty_excluded=False, resident_share_constructive=0.5, resident_controls=False,
                effective_rate_value=0.08, haven_registered=False)
    assert f(10_000_000, 0.5, 8, False, False, True, cfc_status=base) == 400_000
    assert f(10_000_000, 0.5, 8, False, False, True, cfc_status=dict(base, effective_rate_value=0.12)) == 0   # пп. 3): ставка 12 % не ниже 10 %
    assert f(10_000_000, 0.5, 8, False, False, True, cfc_status=dict(base, treaty_excluded=True)) == 0        # пп. 1): договор и ставка выше 15 %
    # пп. 2): доля 24 %: КИК только при контроле; 10 000 000 x 0,24 x 8 % = 192 000
    assert f(10_000_000, 0.24, 8, False, False, True, cfc_status=dict(base, resident_share_constructive=0.24, resident_controls=True)) == 192_000
    assert f(10_000_000, 0.24, 8, False, False, True, cfc_status=dict(base, resident_share_constructive=0.24)) == 0
