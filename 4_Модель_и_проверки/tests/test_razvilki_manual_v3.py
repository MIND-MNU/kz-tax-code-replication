"""В3-15 (запуск 26): оба варианта развилок, разобранных вручную в nk/analysis/razvilki_tablica.py::MANUAL."""
import pytest

from nk.admin.obligation import penalty_amount
from nk.kpn.reduction_337 import disabled_workers_reduction
from nk.prefs.invest import stable_rate


def test_r3_2_6_disabled_both():
    assert disabled_workers_reduction(1000, 100) == 2050
    assert disabled_workers_reduction(1000, 100, variant='B') == 1050
    with pytest.raises(ValueError):
        disabled_workers_reduction(1000, 100, variant='C')


def test_r2_4_3_stable_both():
    assert stable_rate(0.02, 0.01) == 0.01                          # А: снижение, действует текущая
    assert stable_rate(0.02, 0.01, always_signing=True) == 0.02     # Б: всегда на дату заключения
    assert stable_rate(0.01, 0.02) == 0.01 and stable_rate(0.01, 0.02, always_signing=True) == 0.01


def test_r2_1_1_penalty_both():
    a = penalty_amount(1_000_000, [0.155] * 30)
    b = penalty_amount(1_000_000, [0.155] * 30, days_in_year=1)
    assert round(a) == 15925 and round(b) == 5_812_500


def test_r3_9_156_gross_income_both():
    from nk.subsoil.excess_profit import gross_income
    kw = dict(sce_like_income=0, art250_254_full_value=10_000_000, art250_254_regular=4_000_000, deducted_assets_cost=False, deductible_not_deducted=True)
    assert gross_income(**kw) == 4_000_000
    assert gross_income(**kw, gap_reading='B') == 10_000_000
    # без случая-пробела режимы совпадают
    assert gross_income(0, 0, 10_000_000, True, 4_000_000, gap_reading='B') == 10_000_000
    assert gross_income(0, 0, 10_000_000, False, 4_000_000, gap_reading='B') == 4_000_000
    with pytest.raises(ValueError):
        gross_income(**kw, gap_reading='C')


def test_r3_9_175_kz_buyer_both():
    # В4-58: НК ст. 826 п. 2; товар, покупатель живёт не в РК, банк и телефон РК: A облагается, B нет; для услуг ветки совпадают
    from nk.ecom.foreign_vat import kz_buyer
    assert kz_buyer(False, True, False, True, True) is True
    assert kz_buyer(False, True, False, True, True, 'B') is False
    assert kz_buyer(True, False, False, False, True, 'B') is True
    assert kz_buyer(False, True, False, True, False, 'B') is True
    with pytest.raises(ValueError):
        kz_buyer(True, reading='C')


def test_r3_9_167_ant_tax_period_both():
    # В4-58: НК ст. 815 п. 2; заключён 20.12.2025, в силу 01.03.2026
    from datetime import date
    from nk.subsoil.ant import tax_period
    start, concl = date(2026, 3, 1), date(2025, 12, 20)
    assert tax_period(start, None, 2026) == (date(2026, 3, 1), date(2026, 12, 31))          # B, прежнее поведение
    assert tax_period(start, None, 2025) is None
    assert tax_period(start, None, 2025, concl, 'A') is None                                 # период обращён назад
    assert tax_period(start, None, 2026, concl, 'A') == (date(2026, 1, 1), date(2026, 12, 31))
    assert tax_period(start, None, 2026, concl, 'B') == (date(2026, 3, 1), date(2026, 12, 31))
    same = date(2026, 1, 15)
    assert tax_period(start, None, 2026, same, 'A') == tax_period(start, None, 2026, same, 'B')
    # В4-61, НК ст. 815 п. 4: вступил в силу 01.03.2026 и истёк 01.10.2026: период со дня вступления до дня завершения при любом чтении п. 2
    end = date(2026, 10, 1)
    assert tax_period(start, end, 2026, concl, 'A') == (date(2026, 3, 1), date(2026, 10, 1))
    assert tax_period(start, end, 2026, concl, 'B') == (date(2026, 3, 1), date(2026, 10, 1))
    # истёк в следующем году: п. 4 не действует, ветка А в году вступления по-прежнему с начала года, последний период по п. 3
    assert tax_period(start, date(2027, 5, 1), 2026, concl, 'A') == (date(2026, 1, 1), date(2026, 12, 31))
    assert tax_period(start, date(2027, 5, 1), 2027, concl, 'A') == (date(2027, 1, 1), date(2027, 5, 1))
    with pytest.raises(ValueError):
        tax_period(start, None, 2026, concl, 'C')


def test_r3_9_191_insurer_both():
    # В4-58: НК ст. 844 п. 1 пп. 2), п. 2 пп. 2); разница -30, +10, +10 млн тг
    from nk.transition import insurer_2026_adjustments
    d = {2023: -30e6, 2024: 10e6, 2025: 10e6}
    a = insurer_2026_adjustments(diffs_by_year=d)
    b = insurer_2026_adjustments(diffs_by_year=d, diff_reading='B')
    assert (a['income'], a['deduction'], a['net']) == (10e6, 0.0, 10e6)
    assert (b['income'], b['deduction'], b['net']) == (30e6, 20e6, 10e6)
    assert insurer_2026_adjustments(100, 20, 30, 10) == {'income': 130, 'deduction': 30, 'net': 100}
    with pytest.raises(ValueError):
        insurer_2026_adjustments(neg_profit_diff=1, diffs_by_year=d)


def test_r3_9_95_asset_declaration_deadline_both():
    # Е4-12: НК ст. 424 «в срок до 15 сентября»
    from datetime import date
    from nk.ipn.asset_declaration import deadline
    assert deadline(2027) == date(2027, 9, 15)
    assert deadline(2027, False, 'B') == date(2027, 9, 14)
    assert deadline(2027, True, 'B') is None
    with pytest.raises(ValueError):
        deadline(2027, False, 'C')


def test_r3_9_a54_special_regime_return_cost_both():
    # Е4-19 п. 1: НК ст. 278 п. 4 ч. 2
    from nk.kpn.fixed_assets import special_regime_return_cost
    assert special_regime_return_cost(10_000_000, 1_000_000) == 9_000_000
    assert special_regime_return_cost(10_000_000, 1_000_000, 'B') == 10_000_000
    with pytest.raises(ValueError):
        special_regime_return_cost(1, 1, 'C')


def test_r3_9_80_derivative_loss_carry_both():
    # Е4-19 п. 2: НК ст. 342 п. 2 ч. 2 «на последующие десять лет включительно»
    from datetime import date
    from nk.kpn.losses import LossLedger, derivative_loss_carry_allowed as ok
    loss = date(2026, 7, 1)
    assert ok(loss, date(2036, 12, 15)) is True and ok(loss, date(2036, 12, 15), 'B') is False      # пример записи
    assert ok(loss, date(2036, 7, 1)) is True and ok(loss, date(2036, 7, 1), 'B') is True           # десятая годовщина включительно
    assert ok(loss, date(2036, 7, 2), 'B') is False
    assert ok(loss, date(2027, 1, 1)) is True and ok(loss, date(2027, 1, 1), 'B') is True
    for r in ('A', 'B'):
        assert ok(loss, date(2037, 1, 1), r) is False                                               # одиннадцатый год
        assert ok(loss, date(2026, 12, 31), r) is False                                             # период убытка: это не перенос
    assert ok(date(2028, 2, 29), date(2038, 2, 28), 'B') is True and ok(date(2028, 2, 29), date(2038, 3, 1), 'B') is False
    with pytest.raises(ValueError):
        ok(loss, date(2030, 1, 1), 'C')
    # LossLedger вида derivative считает по варианту А: убыток 2026 года зачитывается в 2036 и не зачитывается в 2037
    led = LossLedger('derivative'); led.add(2026, 100.0)
    assert led.compensate(2036, 40.0) == (0.0, 40.0) and led.compensate(2037, 40.0) == (40.0, 0.0)
    for y in range(2026, 2039):
        assert ok(loss, date(y, 3, 1)) == (0 < y - 2026 <= led.carry_years())


def test_r3_9_a17_heir_debt_flag_from_caller():
    # Е4-19 п. 5, А4-53 п. 8: НК ст. 73 п. 2, функция есть, вариант не выбирает
    from nk.admin.trust import heir_debt
    assert heir_debt(2_000_000, 5_000_000) == 2_000_000
    assert heir_debt(2_000_000, 5_000_000, orphan_heir_of_non_entrepreneur=True) == 0.0


def test_r3_9_158_kpn_on_contract_both():
    # В4-58 п. 4: НК ст. 805; доход по ст. 345 равен 900 (уже уменьшен на 100 по ст. 337)
    from nk.subsoil.excess_profit import kpn_on_contract
    assert kpn_on_contract(900, 100) == pytest.approx(160)                 # B, прежнее поведение: база 800
    assert kpn_on_contract(900, 100, reading='B') == pytest.approx(160)
    assert kpn_on_contract(900, 100, reading='A') == pytest.approx(180)    # одно уменьшение: база 900
    assert kpn_on_contract(900, 100, 50, reading='A') == pytest.approx(180)
    assert kpn_on_contract(900, reading='A') == kpn_on_contract(900, reading='B')
    with pytest.raises(ValueError):
        kpn_on_contract(900, 100, reading='C')


def test_r3_9_134_ad_is_payer_both():
    # В4-58 п. 5: НК ст. 654 п. 1; щит одного лица на здании другого
    from nk.fees.plata_misc import ad_is_payer
    assert ad_is_payer(True, False) is True and ad_is_payer(False, True) is True       # B, прежнее поведение: оба плательщики
    assert ad_is_payer(True, False, places_ad=True, reading='A') is True               # A: платит размещающий
    assert ad_is_payer(False, True, places_ad=False, reading='A') is False
    assert ad_is_payer(True, False, True, places_ad=True, reading='A') is False        # госорган (п. 3)
    assert ad_is_payer(False, False, places_ad=True, reading='A') is False
    with pytest.raises(ValueError):
        ad_is_payer(True, False, reading='A')
    with pytest.raises(ValueError):
        ad_is_payer(True, False, reading='C')


def test_r3_9_171_current_payments_both():
    # В4-58 п. 6: НК ст. 818 п. 7 ч. 3; деньги 800 млн, расходы 950 млн
    from nk.subsoil.in_kind import current_payments
    assert current_payments(800_000_000, 950_000_000) == 0                              # A, прежнее поведение
    assert current_payments(800_000_000, 950_000_000, reading='B') == -150_000_000
    assert current_payments(1_000_000_000, 40_000_000, 'A') == current_payments(1_000_000_000, 40_000_000, 'B') == 960_000_000
    with pytest.raises(ValueError):
        current_payments(1, 1, reading='C')


def test_r3_9_163_right_period_ok_both():
    # В4-58 п. 7: НК ст. 812 п. 1-3; контракт до 2018 года, уведомление по п. 2 пропущено, по дополнению уведомление на 10-й день
    from nk.subsoil.ant import right_period_ok
    kw = dict(signed_before_2018=True, notified_by_1_march_2018=False)
    assert right_period_ok(True, 10, **kw) is False                                     # A, прежнее поведение
    assert right_period_ok(True, 10, addendum=True, **kw) is False
    assert right_period_ok(True, 10, addendum=True, reading_163='B', **kw) is True
    assert right_period_ok(True, 31, addendum=True, reading_163='B', **kw) is False     # срок 30 дней по дополнению пропущен
    assert right_period_ok(True, 10, reading_163='B', **kw) is False                    # дополнения нет
    assert right_period_ok(False, 0, True, True, reading_163='B') is True
    with pytest.raises(ValueError):
        right_period_ok(True, 10, reading_163='C')


def test_r3_9_102_turnover_class_both():
    # В4-58 п. 8: НК ст. 449 п. 1 последняя часть; слияние, все новые лица плательщики НДС
    from nk.nds.payers import turnover_class
    kw = dict(reorganized_into_payers=True, reorganization_form='merger')
    assert turnover_class('remaining_goods', **kw) == 'non_taxable'
    assert turnover_class('sale', **kw) == 'taxable'                                    # B, прежнее поведение
    assert turnover_class('sale', reading_102='A', **kw) == 'non_taxable'
    assert turnover_class('nonresident_purchase', reading_102='A', **kw) == 'non_taxable'
    assert turnover_class('remaining_goods', reading_102='A', **kw) == 'non_taxable'
    assert turnover_class('sale', reorganized_into_payers=True, reorganization_form='division', reading_102='A') == 'taxable'
    assert turnover_class('sale', reading_102='A') == 'taxable'
    with pytest.raises(ValueError):
        turnover_class('sale', reading_102='C')
    with pytest.raises(ValueError):
        turnover_class('x')


def test_r3_9_151_bonus_tax_period_both():
    # В4-58 п. 9: НК ст. 763; победитель объявлен 25.03.2027, срок истекает 22.04.2027
    from datetime import date
    from nk.subsoil.bonus import tax_period
    assert tax_period(date(2027, 4, 22)) == (2027, 2)                                   # A, прежнее поведение
    assert tax_period(date(2027, 4, 22), date(2027, 3, 25), 'A') == (2027, 2)
    assert tax_period(date(2027, 4, 22), date(2027, 3, 25), 'B') == (2027, 1)
    assert tax_period(date(2027, 5, 20), date(2027, 4, 20), 'B') == tax_period(date(2027, 5, 20))
    with pytest.raises(ValueError):
        tax_period(date(2027, 4, 22), reading='B')
    with pytest.raises(ValueError):
        tax_period(date(2027, 4, 22), reading='C')


def test_r3_9_a143_ipn_refund_deadline_three():
    # В4-58 п. 10: НК ст. 847 п. 17; декларация 20.03.2026 без реквизитов, дополнительная с реквизитами 10.10.2026
    from datetime import date
    from nk.transition import ipn_refund_deadline
    d, add = date(2026, 3, 20), date(2026, 10, 10)
    assert ipn_refund_deadline(d, bank_account_given=False) == date(2027, 3, 20)                              # A, прежнее поведение
    assert ipn_refund_deadline(d, False, additional_with_account_filed=add, reading='B') == date(2027, 10, 10)
    assert ipn_refund_deadline(d, False, reading='B') is None                                                 # реквизитов нет: срока нет
    assert ipn_refund_deadline(d, False, reading='C') == date(2027, 9, 15)                                    # вариант В: срок части первой
    for r in ('A', 'B', 'C'):                                                                                 # вне развилки ветки совпадают
        assert ipn_refund_deadline(d, True, reading=r) == date(2027, 9, 15)
        assert ipn_refund_deadline(date(2027, 3, 20), False, reading=r) == date(2028, 3, 20)                  # позже 15.09.2026: часть третья прямо по дате
        assert ipn_refund_deadline(date(2026, 6, 1), True, True, reading=r) == date(2027, 6, 1)
    with pytest.raises(ValueError):
        ipn_refund_deadline(d, reading='D')


def test_r3_9_141_assistance_request_both():
    # А4-53 п. 6: НК ст. 704 п. 1 ч. 2; обязательство резидента по доходам из источников в РК
    from nk.nonres.treaty_refund import assistance_request_allowed
    assert assistance_request_allowed(True, True) is True
    assert assistance_request_allowed(True, True, True, False) is False                              # A, прежнее поведение
    assert assistance_request_allowed(True, True, True, False, resident_kz_source_income=True) is False
    assert assistance_request_allowed(True, True, True, False, resident_kz_source_income=True, reading='B') is True
    assert assistance_request_allowed(True, True, True, False, reading='B') is False
    assert assistance_request_allowed(False, True, True, False, resident_kz_source_income=True, reading='B') is False
    with pytest.raises(ValueError):
        assistance_request_allowed(True, True, reading='C')


def test_r3_9_61_complex_audit_both():
    # А4-53 п. 1: НК ст. 152 п. 4 ч. 3, три основания или одна цепочка условий
    from nk.admin.audit_basis import complex_audit_allowed as ok
    assert ok(0.95) is False and ok(0.95, reading_61='B') is False
    assert ok(0.95, own_request=True) is True and ok(0.95, own_request=True, reading_61='B') is False      # пример записи
    assert ok(0.95, criminal_procedure=True, prosecutor_demand=True) is True
    assert ok(0.95, criminal_procedure=True, prosecutor_demand=True, reading_61='B') is False
    assert ok(0.95, True, True, True, 'B') is True and ok(0.95, True, True, True) is True
    for r in ('A', 'B'):
        assert ok(0.899, reading_61=r) is True and ok(0.90, reading_61=r) is False                          # без оснований чтение не влияет
    with pytest.raises(ValueError):
        ok(0.95, reading_61='C')


def test_r3_9_72_actual_method_both():
    # А4-53 п. 2: НК ст. 295 п. 2, превышение за период или нарастающим итогом
    from nk.kpn2.longterm import actual_method_income as f
    m = 1_000_000
    assert f(60 * m, 0, 100 * m, 60 * m) == {'income': 40 * m, 'capped': True}                 # Б по умолчанию, пример записи
    assert f(60 * m, 0, 100 * m, 60 * m, 'A') == {'income': 60 * m, 'capped': False}
    assert f(60 * m, 0, 100 * m, 0) == f(60 * m, 0, 100 * m, 0, 'A') == {'income': 60 * m, 'capped': False}
    assert f(120 * m, 0, 100 * m, 30 * m, 'A') == {'income': 70 * m, 'capped': True}           # доход одного периода выше общего: разница пп. 1)
    assert f(120 * m, 0, 100 * m, 30 * m) == {'income': 70 * m, 'capped': True}
    assert f(10 * m, 0, 100 * m, 100 * m, 'A', capped_before=True) == {'income': 0.0, 'capped': True}   # пп. 2): последующие периоды
    assert f(10 * m, 0, 100 * m, 100 * m) == {'income': 0.0, 'capped': True}
    assert f(10 * m, 30 * m, 100 * m, 0, 'A') == {'income': 30 * m, 'capped': False}           # п. 1: не менее расходов периода
    with pytest.raises(ValueError):
        f(1, 0, 1, 0, 'C')


def test_r3_9_140_immigrant_deadline_both():
    # Е4-14, строка B 140: НК ст. 697 п. 2 ч. 3, ст. 696 п. 4; трудовой иммигрант выезжает 20.08.2026
    from datetime import date
    from nk.nonres.individuals import immigrant_excess_payment_deadline, individual_declaration_deadline
    dep = date(2026, 8, 20)
    b = individual_declaration_deadline(2026, dep, immigrant=True)                       # B, прежнее поведение
    a = individual_declaration_deadline(2026, dep, immigrant=True, reading_140='A')
    assert (b, a) == (date(2026, 8, 20), date(2026, 8, 19))
    assert immigrant_excess_payment_deadline(b, reading_64='A') == date(2026, 8, 30)  # было: срок без переноса по умолчанию; с I10 (решение владельца 10.12.2026, Р3.9-К22) перенос с нерабочего дня по умолчанию, здесь арифметика срока: вариант 'A'
    assert immigrant_excess_payment_deadline(a, reading_64='A') == date(2026, 8, 29)
    assert immigrant_excess_payment_deadline(b) == immigrant_excess_payment_deadline(a) == date(2026, 8, 31)   # 29.08 сб, 30.08 вс
    assert individual_declaration_deadline(2026, reading_140='A') == individual_declaration_deadline(2026) == date(2027, 7, 1)
    assert individual_declaration_deadline(2026, dep, uses_right=True, reading_140='A') == dep   # п. 1 ч. 2 (право нерезидента) развилка не трогает
    with pytest.raises(ValueError):
        individual_declaration_deadline(2026, dep, immigrant=True, reading_140='C')


def test_r3_9_188_land_contribution_both():
    # Е4-14, строка B 188: НК ст. 842 пп. 2), ст. 383 п. 1; участок ИЖС, право с 10.03.2024, вклад в уставный капитал 01.06.2027
    from datetime import date
    from nk.transition import real_estate_gain_taxable
    reg, d = date(2024, 3, 10), date(2027, 6, 1)
    assert real_estate_gain_taxable(reg, d, 'land') is False                                             # прежнее поведение
    assert real_estate_gain_taxable(reg, d, 'land', contribution=True) is False                          # A
    assert real_estate_gain_taxable(reg, d, 'land', contribution=True, reading_188='B') is True          # B: по пп. 3) независимо от срока
    assert real_estate_gain_taxable(reg, d, 'land', reading_188='B') is False                            # реализация: ветки совпадают
    assert real_estate_gain_taxable(reg, d, 'housing', contribution=True, reading_188='B') is False      # жильё (пп. 1)) развилка не трогает
    with pytest.raises(ValueError):
        real_estate_gain_taxable(reg, d, 'land', reading_188='C')


def test_r3_9_161_excess_profit_period_both():
    # А4-53 п. 3: НК ст. 809 п. 2; пример записи: заключён 20.12.2026, в силу 15.01.2027
    from datetime import date
    from nk.subsoil.excess_profit import tax_period
    start, concl = date(2027, 1, 15), date(2026, 12, 20)
    assert tax_period(start, None, 2026) is None                                                # Б, прежнее поведение
    assert tax_period(start, None, 2027) == (date(2027, 1, 15), date(2027, 12, 31))
    assert tax_period(start, None, 2027, concl, 'B') == (date(2027, 1, 15), date(2027, 12, 31))
    assert tax_period(start, None, 2026, concl, 'A') is None                                    # период с 15.01.2027 до конца 2026 года невозможен
    assert tax_period(start, None, 2027, concl, 'A') == (date(2027, 1, 1), date(2027, 12, 31))
    same = date(2027, 1, 10)
    assert tax_period(start, None, 2027, same, 'A') == tax_period(start, None, 2027, same, 'B')
    with pytest.raises(ValueError):
        tax_period(start, None, 2027, concl, 'C')


def test_r3_9_165_ant_fx_writeoff_both():
    # А4-53 п. 4: НК ст. 813 п. 3 ч. 1-2; пример записи: положительная разница 900 млн, отрицательная 200 млн, из положительной 600 млн от списания
    from nk.subsoil.ant import tax_base
    excess, writeoff = 900e6 - 200e6, 600e6
    assert tax_base(2_000e6, 400e6, fx_gain_excess=excess, fx_gain_writeoff_excess=writeoff) == 900e6          # А: исключено 700 млн
    assert tax_base(2_000e6, 400e6, fx_gain_excess=excess, fx_gain_writeoff_excess=writeoff, reading_165='B') == 300e6   # Б: исключено 1 300 млн
    assert tax_base(1000, 400, fx_gain_excess=100) == 500 == tax_base(1000, 400, fx_gain_excess=100, reading_165='B')    # без списания ветви совпадают
    with pytest.raises(ValueError):
        tax_base(1000, 400, reading_165='C')


def test_r3_9_137_nonres_q4_report_both():
    # А4-53 п. 5: НК ст. 685 пп. 2); пример записи: выплата нерезиденту в марте 2026 года и больше ничего
    from datetime import date
    from nk.nonres.withholding import report_deadline, report_deadlines_for_payment
    assert report_deadlines_for_payment(1, 2026) == [date(2026, 5, 15)] == [report_deadline(1, 2026)]         # А
    assert report_deadlines_for_payment(1, 2026, 'B') == [date(2026, 5, 15), date(2027, 3, 31)]               # Б: ещё расчёт за IV квартал
    assert report_deadlines_for_payment(4, 2026) == report_deadlines_for_payment(4, 2026, 'B') == [date(2027, 3, 31)]
    with pytest.raises(ValueError):
        report_deadlines_for_payment(1, 2026, 'C')


def test_r3_9_16_returned_audit_notice_both():
    # А4-53 п. 9: НК ст. 51 п. 4; пример записи: уведомление о результатах проверки без акта обследования возвращено почтой 10.12.2026
    from datetime import date
    from nk.admin.documents import delivery_date
    kw = dict(returned_mail=True, inspection_date=date(2026, 12, 1), return_date=date(2026, 12, 10), notice_of_audit_result=True)
    assert delivery_date('registered_mail', **kw) == date(2026, 12, 10)                         # А, прежнее поведение
    # Б: п. 4 не действует; было None (дата не определена), по норме документ, возвращённый почтой, вручён в дату налогового обследования (НК ст. 51 п. 3)
    assert delivery_date('registered_mail', **kw, reading_16='B') == date(2026, 12, 1)
    assert delivery_date('registered_mail', **kw, audit_on_inspection_act=True, reading_16='B') == date(2026, 12, 10)
    kw['notice_of_audit_result'] = False
    assert delivery_date('registered_mail', **kw) == delivery_date('registered_mail', **kw, reading_16='B') == date(2026, 12, 1)   # п. 3
    with pytest.raises(ValueError):
        delivery_date('registered_mail', **kw, reading_16='C')


def test_r3_9_a44_notice_without_portal_both():
    # А4-53 п. 9: НК ст. 171 п. 4 пп. 2); пример записи: ИП без кабинета на портале, уведомление направлено заказным письмом
    from datetime import date
    from nk.admin.audit_proc import notification_served_date
    mark = date(2026, 3, 20)
    assert notification_served_date(mail_mark=mark) == mark                                     # Б, прежнее поведение
    assert notification_served_date(mail_mark=mark, registered_on_portal=False) == mark
    assert notification_served_date(mail_mark=mark, registered_on_portal=False, reading_a44='A') is None      # А: дата вручения не определена
    assert notification_served_date(mail_mark=mark, registered_on_portal=True, reading_a44='A') == mark
    with pytest.raises(ValueError):
        notification_served_date(mail_mark=mark, reading_a44='C')


def test_a4_53_functions_named_in_records_exist():
    # А4-53 пп. 7-9: функции, названные в записях Р3.9-25, 41, A121, 1, 169, есть в ядре и варианта сами не выбирают (числа из замечания аудитора)
    from datetime import date
    from nk.admin.trust import founder_trust_income, manager_trust_income
    from nk.admin.obligation import emergency_suspension_end
    from nk.admin.vat_refund import late_refund_penalty
    from nk.subsoil.ndpi_hc import split_volume
    from nk.subsoil import in_kind
    assert manager_trust_income(1_200_000, 0) == 1_200_000 and founder_trust_income(5_000_000, 0) == 5_000_000
    assert emergency_suspension_end(date(2026, 6, 30), True) == date(2026, 6, 30)
    a, b = split_volume(10_000, refinery_sale=10_000), split_volume(10_000, refinery_sale=4_000)
    assert (a['refinery_sale'], a['commodity']) == (10_000, 0) and (b['refinery_sale'], b['commodity']) == (4_000, 6_000)
    assert late_refund_penalty(1_000_000, [0.18] * 10) == pytest.approx(6_164.38, abs=0.01)
    assert hasattr(in_kind, 'royalty_in_kind_allowed') and hasattr(in_kind, 'current_payments')

