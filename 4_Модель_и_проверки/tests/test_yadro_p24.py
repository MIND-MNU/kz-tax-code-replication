"""Правки ядра, пачка p24: nk/nds/core.py и nk/nds/credit.py по карточкам перепроверки (docs/v5/yadro/p24.md).
Ожидаемые числа посчитаны по тексту норм (ссылка в комментарии), не вызовом той же функции."""
from datetime import date

import pytest

from nk.nds.core import credit_allowed, must_register, vat_period, vat_rate


# --- nk/nds/core.py::vat_rate (карточка docs/v5/pereprogon/4/nk.nds.core__vat_rate.csv) ---
def test_vat_rate_year_before_2026_rejected():
    # НК ст. 503 п. 2: «с 1 января 2026 года – 5 процентов»; ст. 848 п. 1: кодекс с 01.01.2026; ставок прежнего кодекса в sources нет
    assert vat_rate('reduced', 2026) == 0.05
    with pytest.raises(ValueError):
        vat_rate('reduced', 2025)
    # ст. 503 п. 5 пп. 2): основное средство, приобретённое в 2025 году: ставка на дату приобретения, 16% тогда не действовала
    assert vat_rate('std', 2026) == 0.16
    with pytest.raises(ValueError):
        vat_rate('std', 2025)


def test_vat_rate_reduced_gobmp_exempt():
    # ст. 503 п. 2 пп. 1) «за исключением товаров, предусмотренных подпунктом 28) статьи 474»: лекарство ГОБМП у лицензиата освобождено: 0
    assert vat_rate('reduced', 2026) == 0.05
    assert vat_rate('reduced', 2026, gobmp=True) == 0.0
    # ст. 479 п. 1 пп. 17): импорт лекарств ГОБМП освобождён без условия лицензии
    assert vat_rate('reduced', 2026, gobmp=True, seller_licensed=False, is_import=True) == 0.0
    # ст. 503 п. 2 пп. 2) ч. 2: медуслуга ГОБМП (ст. 474 пп. 28)) освобождена
    assert vat_rate('reduced', 2027, medical_service=True) == 0.10
    assert vat_rate('reduced', 2027, medical_service=True, gobmp=True) == 0.0


def test_vat_rate_medical_service_without_license():
    # ст. 503 п. 2 пп. 2): «субъектом здравоохранения, имеющим лицензию»; без лицензии ставка п. 1: 16%
    assert vat_rate('reduced', 2027, medical_service=True, seller_licensed=False) == 0.16


def test_vat_rate_reading_474_28():
    # развилка Р4.2в-1: лекарство ГОБМП, продавец без лицензии (производитель). А: освобождения нет, 5% нет: 16%; Б: освобождено: 0
    assert vat_rate('reduced', 2026, gobmp=True, seller_licensed=False, reading_474_28='A') == 0.16
    assert vat_rate('reduced', 2026, gobmp=True, seller_licensed=False, reading_474_28='B') == 0.0
    with pytest.raises(ValueError):
        vat_rate('reduced', 2026, reading_474_28='C')


def test_vat_rate_press_and_zero():
    # ст. 503 п. 3: 10% только отечественные издания; иностранные по п. 1: 16%
    assert vat_rate('press', 2026) == 0.10 and vat_rate('press', 2026, domestic_press=False) == 0.16
    # ст. 503 п. 4 ч. 2: неподтверждённый нулевой оборот по ставке п. 1: 16%
    assert vat_rate('zero', 2026) == 0.0 and vat_rate('zero', 2026, zero_confirmed=False) == 0.16


def test_vat_rate_kept():
    # совпавшие строки карточки: 10% с 2027 бессрочно (ст. 503 п. 2), неизвестный вид: ValueError
    assert vat_rate('reduced', 2027) == 0.10 and vat_rate('reduced', 2040) == 0.10
    with pytest.raises(ValueError):
        vat_rate('несуществующий')


# --- nk/nds/core.py::must_register (карточка docs/v5/pereprogon/5/nk.nds.core__must_register.csv) ---
# порог 2026: 10 000 МРП x 4 325 = 43 250 000 (НК ст. 99 п. 4 пп. 2))
def test_must_register_count_period():
    # ст. 101 п. 2 пп. 1)-4): 50 000 000, из них 30 000 000 до даты начала счёта (до регистрации, до постановки ИП, на спецрежиме,
    # в прошлом году): в счёт 20 000 000 < 43 250 000: обязанности нет
    assert must_register(50_000_000) is True
    assert must_register(50_000_000, turnover_outside_count=30_000_000) is False
    # пп. 4) «с 1 января текущего календарного года»: 25 000 000 за 2025 и 25 000 000 за 2026: в счёт 25 000 000
    assert must_register(50_000_000, turnover_outside_count=25_000_000) is False
    # граница сохранена: ровно порог не превышает, порог + 1 превышает (ст. 101 п. 1 «превышает»)
    assert must_register(43_250_000) is False and must_register(43_250_001) is True


def test_must_register_deal_over_threshold():
    # ст. 101 п. 4: сделка 50 000 000 > 43 250 000 при нулевом обороте: заявление до оборота
    assert must_register(0) is False
    assert must_register(0, deal_over_threshold=50_000_000) is True
    assert must_register(0, deal_over_threshold=43_250_000) is False


@pytest.mark.parametrize('subject', ['state_institution', 'structural_unit_resident', 'private_practice', 'special_regime', 'individual'])
def test_must_register_not_subject(subject):
    # ст. 99 п. 3 пп. 1)-5): «Постановке на регистрационный учет плательщика налога не подлежат»
    assert must_register(50_000_000, subject=subject) is False


def test_must_register_subject_typo():
    with pytest.raises(ValueError):
        must_register(50_000_000, subject='notary')


# --- nk/nds/core.py::credit_allowed (карточка docs/v5/pereprogon/8/nk.nds.core__credit_allowed.csv) ---
def test_credit_allowed_separate_turnovers_487_2():
    # ст. 488 п. 1 ч. 3: банк (ст. 487 п. 2 пп. 1)), необлагаемый 400 000, из них 200 000 по залоговому имуществу на раздельном учёте:
    # Ообл 600 000, Ооб 800 000: 100 000 x 600 000 / 800 000 = 75 000; без исключения 100 000 x 600 000 / 1 000 000 = 60 000
    assert credit_allowed(100_000, 600_000, 400_000) == pytest.approx(60_000)
    assert credit_allowed(100_000, 600_000, 400_000, separate_exempt_turnover=200_000) == pytest.approx(75_000)
    # нет оборота по реализации: весь зачёт (ст. 488 п. 1 ч. 4)
    assert credit_allowed(100_000, 0, 0) == 100_000


# --- nk/nds/core.py::vat_period (карточка docs/v5/pereprogon/7/nk.nds.core__vat_period.csv) ---
def test_vat_period_separate_method_489():
    # ст. 502 п. 1, ст. 489 п. 2 пп. 1), 2): из 100 000 входного НДС 80 000 для облагаемого оборота, 20 000 для необлагаемого:
    # к зачёту 80 000, начислено 1 000 000 x 16% = 160 000, к уплате 80 000; пропорционально (ст. 488): 50 000, к уплате 110 000
    assert vat_period(turnover_std=1_000_000, exempt_turnover=1_000_000, credit=100_000).payable == pytest.approx(110_000)
    r = vat_period(turnover_std=1_000_000, exempt_turnover=1_000_000, credit=100_000, credit_method='separate',
                   credit_taxable_use=80_000, credit_exempt_use=20_000)
    assert r.credit_allowed == pytest.approx(80_000) and r.payable == pytest.approx(80_000)
    with pytest.raises(ValueError):
        vat_period(credit_method='раздельный')


def test_vat_period_additional_credit_490():
    # ст. 490 п. 4: НДСдз = (160 000 - 100 000 - 0) x 80% = 48 000; к уплате 160 000 - 100 000 - 48 000 = 12 000 (ст. 502 п. 1)
    assert vat_period(turnover_std=1_000_000, credit=100_000).payable == pytest.approx(60_000)
    r = vat_period(turnover_std=1_000_000, credit=100_000, additional_credit_490=True)
    assert r.additional_credit == pytest.approx(48_000) and r.payable == pytest.approx(12_000)


def test_vat_period_separate_turnover_487_2():
    # ст. 488 п. 1 ч. 3: необлагаемый 1 000 000 на раздельном учёте лица ст. 487 п. 2: Ообл = Ооб = 1 000 000, к зачёту 100 000, к уплате 60 000
    r = vat_period(turnover_std=1_000_000, exempt_turnover=1_000_000, credit=100_000, separate_exempt_turnover=1_000_000)
    assert r.payable == pytest.approx(60_000)


def test_vat_period_year_and_rates():
    # ст. 503 п. 2: 1 000 000 x 5% = 50 000 в 2026; 2025 год: ставки нет, ValueError
    assert vat_period(turnover_reduced=1_000_000, year=2026).accrued == pytest.approx(50_000)
    with pytest.raises(ValueError):
        vat_period(turnover_reduced=1_000_000, year=2025)
    # ст. 503 п. 3: отечественные издания 1 000 000 x 10% = 100 000
    assert vat_period(turnover_press=1_000_000).accrued == pytest.approx(100_000)
    # ст. 503 п. 4 ч. 2: неподтверждённый экспорт 1 000 000 x 16% = 160 000; подтверждённый 0
    assert vat_period(turnover_zero=1_000_000).accrued == 0
    assert vat_period(turnover_zero=1_000_000, zero_confirmed=False).accrued == pytest.approx(160_000)


def test_vat_period_doubtful_reduction_rate_on_turnover_date():
    # ст. 465 п. 2: уменьшение 1 000 000 в 2027 по лекарствам, проданным в 2026: ставка на дату оборота 5%: -50 000 (не -100 000 по ставке 2027)
    assert vat_period(turnover_reduced=-1_000_000, year=2027).accrued == pytest.approx(-100_000)
    assert vat_period(year=2027, doubtful_reduction=1_000_000, doubtful_reduction_rate=vat_rate('reduced', 2026)).accrued == pytest.approx(-50_000)


def test_vat_period_return_limited_by_prior_turnover():
    # ст. 464 п. 6: возврат на 2 000 000 при ранее отражённом 1 000 000: уменьшение не больше 1 000 000: -160 000
    assert vat_period(turnover_std=-2_000_000).accrued == pytest.approx(-320_000)
    assert vat_period(turnover_std=-2_000_000, prior_turnover_std=1_000_000).accrued == pytest.approx(-160_000)
    assert vat_period(turnover_std=-2_000_000, prior_turnover_std=2_000_000).accrued == pytest.approx(-320_000)


def test_vat_period_nonresident_502_4():
    # ст. 502 п. 4: услуги нерезидента 500 000 x 16% = 80 000; начислено 160 000 + 80 000 = 240 000
    assert vat_period(turnover_std=1_000_000, nonresident_purchase=500_000).accrued == pytest.approx(240_000)


def test_vat_period_kept():
    # совпавшие строки: 100 000 000 x 16% - 9 000 000 = 7 000 000 (ст. 502 п. 1, ст. 503 п. 1)
    r = vat_period(turnover_std=100e6, credit=9e6)
    assert r.accrued == pytest.approx(16e6) and r.payable == pytest.approx(7e6) and r.additional_credit == 0.0


# --- nk/nds/credit.py::credit_adjustment_land (карточка docs/v5/pereprogon/1/nk.nds.credit__credit_adjustment_land.csv) ---
from nk.nds import credit as C  # noqa: E402


def test_land_part_only():
    # ст. 484 п. 6: «частью делимого земельного участка»: 10 000 000 x 1 000 / 10 000 = 1 000 000
    assert C.credit_adjustment_land(10_000_000, 1000, 10000) == pytest.approx(1_000_000)
    # весь участок (Sзем = Sобщ) и Sзем > Sобщ: не часть, п. 6 не применяется
    with pytest.raises(ValueError):
        C.credit_adjustment_land(10_000_000, 10000, 10000)
    with pytest.raises(ValueError):
        C.credit_adjustment_land(10_000_000, 12000, 10000)


@pytest.mark.parametrize('kw', [dict(exempt_476=False), dict(exception_476_p2=1), dict(exception_476_p2=2), dict(exception_476_p2=3),
                                dict(separate_accounting_489=False), dict(sub_453=11), dict(sub_453=28)])
def test_land_no_adjustment(kw):
    # ст. 484 п. 6: только оборот, освобождённый по ст. 476 и на раздельном учёте ст. 489; ст. 476 п. 2 пп. 1)-3): облагается;
    # ст. 484 п. 7: в случаях ст. 453 (пп. 11) реорганизация, пп. 28) безвозмездно госучреждению) корректировки нет
    assert C.credit_adjustment_land(10_000_000, 1000, 10000, **kw) == 0.0


def test_land_453_exceptions_and_typo():
    # ст. 484 п. 7: «за исключением указанных в подпунктах 1) и 6) статьи 453»: корректировка есть
    assert C.credit_adjustment_land(10_000_000, 1000, 10000, sub_453=1) == pytest.approx(1_000_000)
    with pytest.raises(ValueError):
        C.credit_adjustment_land(10_000_000, 1000, 10000, exception_476_p2=4)


# --- nk/nds/credit.py::credit_adjustment_agri_zero (карточка docs/v5/pereprogon/4/nk.nds.credit__credit_adjustment_agri_zero.csv) ---
def test_agri_zero_reading_and_453():
    # ст. 484 п. 5 ч. 2: 80% x 1 000 000 = 800 000
    assert C.credit_adjustment_agri_zero(1_000_000) == pytest.approx(800_000)
    # Р4.1.1-1: зерно в муку на экспорт: А 800 000, Б 0
    assert C.credit_adjustment_agri_zero(1_000_000, processed_into_other_product=True, reading_484_processor='A') == pytest.approx(800_000)
    assert C.credit_adjustment_agri_zero(1_000_000, processed_into_other_product=True, reading_484_processor='B') == 0.0
    # Б при реализации самой сельхозпродукции по нулевой ставке: уменьшение есть
    assert C.credit_adjustment_agri_zero(1_000_000, reading_484_processor='B') == pytest.approx(800_000)
    with pytest.raises(ValueError):
        C.credit_adjustment_agri_zero(1_000_000, reading_484_processor='В')
    # ст. 484 п. 7, ст. 453 пп. 18): вывоз в ЕАЭС в пределах одного юрлица: не оборот, корректировки нет
    assert C.credit_adjustment_agri_zero(1_000_000, sub_453=18) == 0.0
    # ст. 484 п. 4 ч. 1: период корректировки: период использования в обороте по нулевой ставке
    assert C.adjustment_period(7, (2026, 3)) == (2026, 3)


# --- nk/nds/credit.py::credit_period_date (карточка docs/v5/pereprogon/7/nk.nds.credit__credit_period_date.csv) ---
def test_credit_period_corrected_invoice():
    # ст. 481 п. 1 ч. 2: исправленный счёт: налог в периоде аннулированного (учтён 20.03.2026), кроме дат оборота, которые отличаются И в разных периодах
    d = date(2026, 4, 10)
    assert C.credit_period_date('domestic', receipt=d) == d
    # та же дата оборота: период аннулированного
    assert C.credit_period_date('domestic', receipt=d, annulled_invoice_credit=date(2026, 3, 20), annulled_turnover=date(2026, 3, 15),
                                corrected_turnover=date(2026, 3, 15)) == date(2026, 3, 20)
    # даты отличаются, но в одном квартале (05.01 и 15.03): период аннулированного
    assert C.credit_period_date('domestic', receipt=d, annulled_invoice_credit=date(2026, 3, 20), annulled_turnover=date(2026, 1, 5),
                                corrected_turnover=date(2026, 3, 15)) == date(2026, 3, 20)
    # даты отличаются и в разных кварталах (15.03 и 10.04): общее правило
    assert C.credit_period_date('domestic', receipt=d, annulled_invoice_credit=date(2026, 3, 20), annulled_turnover=date(2026, 3, 15),
                                corrected_turnover=date(2026, 4, 10)) == d


def test_credit_period_nonresident_not_buyer_turnover():
    # ст. 481 п. 3: только работы, услуги, «являющихся оборотом покупателя»; иначе зачёта по п. 3 нет
    d = date(2026, 3, 31)
    assert C.credit_period_date('nonresident_services', invoice_issue=d) == d
    assert C.credit_period_date('nonresident_services', invoice_issue=d, buyer_turnover=False) is None
    assert C.credit_period_date('no_telecom', payment=d, buyer_turnover=False) is None


def test_credit_period_additional_invoice_499():
    # ст. 481 п. 5 ч. 2: дополнительный счёт по ст. 499 п. 1 ч. 3 (05.07) взамен аннулированного (10.03): период аннулированного
    assert C.credit_period_date('additional_invoice', additional_invoice=date(2026, 7, 5)) == date(2026, 7, 5)
    assert C.credit_period_date('additional_invoice', additional_invoice=date(2026, 7, 5),
                                annulled_additional_invoice=date(2026, 3, 10)) == date(2026, 3, 10)


def test_credit_period_car_832():
    # ст. 832, развилка Р3.9-178: легковой автомобиль получен 15.03.2027: А общие правила (15.03.2027), Б зачёт «в 2026 году» (31.12.2026)
    d = date(2027, 3, 15)
    assert C.credit_period_date('domestic', receipt=d, passenger_car_fixed_asset=True, reading_178='A') == d
    assert C.credit_period_date('domestic', receipt=d, passenger_car_fixed_asset=True, reading_178='B') == date(2026, 12, 31)
    assert C.credit_period_date('domestic', receipt=d) == d
    assert C.credit_period_date('domestic', receipt=date(2026, 5, 1), passenger_car_fixed_asset=True) == date(2026, 5, 1)
    with pytest.raises(ValueError):
        C.credit_period_date('domestic', receipt=d, reading_178='C')


# --- nk/nds/credit.py::credit_allowed_basic (карточка docs/v5/pereprogon/8/nk.nds.credit__credit_allowed_basic.csv) ---
def _cab(kind, **kw):
    return C.credit_allowed_basic(160_000, True, True, kind, **kw)


def test_cab_state_reserve_supplier_not_payer():
    # ст. 480 п. 6 пп. 4): условия «являющимся плательщиком» нет (оно только в пп. 1), 2)); ИНН поставщика нужен (вводная часть п. 6)
    assert _cab('state_reserve_invoice', supplier_payer_at_issue=False) == 160_000
    assert _cab('state_reserve_invoice', supplier_payer_at_issue=False, supplier_tin_shown=False) == 0.0
    # пп. 1): поставщик не плательщик на дату выписки: зачёта нет (поведение сохранено)
    assert _cab('invoice', supplier_payer_at_issue=False) == 0.0


@pytest.mark.parametrize('kind', ['state_reserve_invoice', 'customs_declaration', 'import_statement', 'nonresident_services_declaration'])
def test_cab_paid_limit(kind):
    # ст. 480 п. 6 пп. 4), п. 7 пп. 1), пп. 2): «не более суммы налога, уплаченного ...»: 160 000 в документе, уплачено 100 000: 100 000
    assert _cab(kind) == 160_000
    assert _cab(kind, vat_paid_limit=100_000) == 100_000


def test_cab_nonresident_invoice_payment_reflected():
    # ст. 480 п. 7 пп. 2): счёт-фактура нерезидента «при условии, что такая сумма ... отражена в платежном документе»: не уплачено: 0
    assert _cab('nonresident_services_invoice', vat_paid_limit=160_000) == 160_000
    assert _cab('nonresident_services_invoice', vat_paid_limit=0) == 0.0


def test_cab_declaration_only_without_telecom():
    # ст. 480 п. 7 пп. 2) ч. 2: декларация основание только у плательщиков без сетей телекоммуникаций общего пользования
    assert _cab('nonresident_services_declaration', no_telecom_location=False) == 0.0


def test_cab_register_goods_before_registration():
    # ст. 480 п. 7 пп. 3): регистр «по товарам, приобретенным ... до даты постановки»; работы, услуги: 0
    assert _cab('tax_register') == 160_000
    assert _cab('tax_register', register_goods_before_registration=False) == 0.0


def test_cab_forwarder_requirements_494():
    # ст. 494 п. 4 (Р-14, вариант А): основание только счёт-фактура, «выписанный в соответствии с указанными требованиями»
    assert _cab('invoice', special_issuer=True, special_reading='A') == 160_000
    assert _cab('invoice', special_issuer=True, special_reading='A', special_invoice_requirements_met=False) == 0.0


# --- nk/nds/credit.py::exclusion_applies (карточка docs/v5/pereprogon/8/nk.nds.credit__exclusion_applies.csv) ---
@pytest.mark.parametrize('case,kw', [
    (1, dict(credit_previously_recognized=False)),     # п. 1: «ранее признанный ... относимый в зачет»
    (1, dict(established_by_act=False)),               # пп. 1): нет акта суда или постановления по нереабилитирующим основаниям
    (1, dict(issuer_private_business=False)),          # пп. 1): «субъектом частного предпринимательства»
    (1, dict(without_actual_performance=False)),       # пп. 1): «без фактического выполнения»
    (2, dict(court_decision_in_force=False)),          # пп. 2): «вступившего в законную силу решения суда»
    (3, dict(amount_erroneous=False)),                 # пп. 3): «в части суммы, ошибочно отраженной»
    (4, dict(head_not_involved=False)),                # пп. 4): руководитель, учредитель «не причастен»
    (4, dict(court_decision_in_force=False)),          # пп. 4): «решением суда, вступившим в законную силу»
    (4, dict(without_actual_performance=False)),       # пп. 4): «без фактического выполнения»
])
def test_exclusion_conditions(case, kw):
    assert C.exclusion_applies(case) is True
    assert C.exclusion_applies(case, **kw) is False


def test_exclusion_kept_and_period():
    # пп. 4): судом установлено фактическое получение: исключения нет (поведение сохранено); неизвестный случай: ValueError
    assert C.exclusion_applies(4, court_established_actual_receipt=True) is False
    with pytest.raises(ValueError):
        C.exclusion_applies(5)
    # ст. 483 п. 2: исключение в периоде, в декларации за который налог признан относимым в зачёт
    assert C.exclusion_period((2026, 1)) == (2026, 1)
