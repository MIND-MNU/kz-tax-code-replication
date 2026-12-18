"""Правки ядра по пачке p13 (перепроверка карточек, nk/ipn): gains, income_kinds, non_income, other, personal.
Ожидаемые числа посчитаны по тексту норм (ссылка в комментарии), а не вызовом проверяемой функции."""
import pytest

from nk.ipn import gains as G


# --- nk/ipn/gains.py::derivative_gain (НК ст. 388) ---

def test_388_p1_delivery_and_purpose():
    # НК ст. 388 п. 1 ч. 2: исполнение поставкой базового актива: доход по правилам актива (считает вызывающий): 250 000
    assert G.derivative_gain(1_000_000, 600_000, True, 250_000, False) == 250_000
    # ч. 1 исключает только ПФИ, исполняемые поставкой; ПФИ в целях приобретения актива, исполненный расчётом:
    # по ч. 1 (purpose_rule='p1', по умолчанию) доход 1 000 000 - 600 000 = 400 000
    assert G.derivative_gain(1_000_000, 600_000, False, 250_000, False, purpose_underlying=True) == 400_000
    # по ч. 2 (purpose_rule='p2'): по нормам базового актива: 250 000
    assert G.derivative_gain(1_000_000, 600_000, False, 250_000, False, purpose_underlying=True, purpose_rule='p2') == 250_000
    with pytest.raises(ValueError):
        G.derivative_gain(1_000_000, 600_000, purpose_rule='p3')


def test_388_p2_pp2_contribution():
    # НК ст. 388 п. 2 пп. 2): вклад 1 000 000, сумма оплаты 800 000: min(1 000 000, 800 000) - 600 000 = 200 000
    assert G.derivative_gain(1_000_000, 600_000, False, None, False, contribution_paid_for=800_000) == 200_000
    # пп. 1) реализация: 1 000 000 - 600 000 = 400 000 (прежнее поведение)
    assert G.derivative_gain(1_000_000, 600_000, False, None, False) == 400_000
    # п. 5: льготная регистрация: стоимость 0, вклад: min(1 000 000, 800 000) - 0 = 800 000
    assert G.derivative_gain(1_000_000, 600_000, False, None, True, contribution_paid_for=800_000) == 800_000


# --- nk/ipn/gains.py::real_estate_cost (НК ст. 383 п. 3-9) ---

def test_383_p4_pp1_builder_ip():
    # пп. 1): только «физическим лицом, не являющимся индивидуальным предпринимателем»: ИП построил: п. 3, 20 000 000
    assert G.real_estate_cost(20_000_000, 5_000_000, False, True, 1.0, 1) == 5_000_000
    assert G.real_estate_cost(20_000_000, 5_000_000, False, True, 1.0, 1, builder_is_ip=True) == 20_000_000


def test_383_p4_in_kz():
    # пп. 2) «на территории Республики Казахстан»: дом за рубежом: п. 3, 20 000 000
    assert G.real_estate_cost(20_000_000, 35_000_000, False, True, 1.0, 2) == 35_000_000
    assert G.real_estate_cost(20_000_000, 35_000_000, False, False, 1.0, 2) == 20_000_000
    # пп. 5) «в Республике Казахстан»: за рубежом: п. 3, 20 000 000
    assert G.real_estate_cost(20_000_000, 18_000_000, False, True, 1.0, 5) == 18_000_000
    assert G.real_estate_cost(20_000_000, 18_000_000, False, False, 1.0, 5) == 20_000_000
    # пп. 4) только по имуществу в РК, п. 7 тоже только для РК: за рубежом без документов правила нет
    assert G.real_estate_cost(None, 12_000_000, False, True, 1.0, 4) == 12_000_000
    with pytest.raises(ValueError):
        G.real_estate_cost(None, 12_000_000, False, False, 1.0, 4)


def test_383_p4_pp3_legalization():
    # пп. 3): «по которому отсутствует цена (стоимость) приобретения и исполнено обязательство по уплате сбора»
    assert G.real_estate_cost(None, 8_000_000, False, True, 1.0, 3) == 8_000_000
    assert G.real_estate_cost(10_000_000, 8_000_000, False, True, 1.0, 3) == 10_000_000      # цена есть: п. 3
    assert G.real_estate_cost(None, 8_000_000, False, True, 1.0, 3, legalization_fee_paid=False) == 0   # сбор не уплачен: п. 7


def test_383_p4_pp10_debt_from_income():
    # пп. 10): задолженность, «возникшей не в связи с получением дохода»; в связи с доходом: не применяется, цены нет: п. 7, 0
    assert G.real_estate_cost(None, 6_000_000, False, True, 1.0, 10) == 6_000_000
    assert G.real_estate_cost(None, 6_000_000, False, True, 1.0, 10, debt_from_income=True) == 0


def test_383_special_case_range_and_p7_abroad():
    assert G.real_estate_cost(20_000_000, 6_000_000, False, True, 1.0, 10) == 6_000_000
    with pytest.raises(ValueError):
        G.real_estate_cost(20_000_000, 6_000_000, False, True, 1.0, 11)
    # п. 7: ноль только для имущества в РК
    assert G.real_estate_cost(None, None, False, True, 1.0, None) == 0
    with pytest.raises(ValueError):
        G.real_estate_cost(None, None, False, False, 1.0, None)
    # п. 6: льготная юрисдикция: ноль и за рубежом
    assert G.real_estate_cost(None, None, True, False, 1.0, None) == 0


def test_383_p9_pp1_late_appraisal():
    # п. 9 пп. 1) ч. 3: срок оценки; последствие опоздания норма не называет: переключатель
    assert G.real_estate_cost(20_000_000, 35_000_000, False, True, 1.0, 2, appraisal_timely=False) == 35_000_000
    assert G.real_estate_cost(20_000_000, 35_000_000, False, True, 1.0, 2, appraisal_timely=False,
                              late_appraisal='not_applicable') == 20_000_000
    with pytest.raises(ValueError):
        G.real_estate_cost(20_000_000, 35_000_000, late_appraisal='x')


# --- nk/ipn/income_kinds.py::labor_immigrant_income (НК ст. 373) ---
from nk.ipn import income_kinds as K  # noqa: E402


def test_373_p2_pp1_mrp_next_year():
    # МРП на 1 января 2026 года 4 325 (закон о бюджете 2026, ст. 8); месяцы 2027 года по МРП на 1 января 2027 (условно 4 500)
    assert K.labor_immigrant_income(0, 6) == 40 * 4325 * 6                                    # 1 038 000
    assert K.labor_immigrant_income(0, 6, months_next_year=3, mrp_next_year=4500) == 40 * 4325 * 3 + 40 * 4500 * 3   # 1 059 000
    with pytest.raises(ValueError):
        K.labor_immigrant_income(0, 6, months_next_year=3)                                     # МРП 2027 года в sources нет


def test_373_p1_not_immigrant():
    # ст. 373 п. 1: иммигрант у работодателя-физлица в домашнем хозяйстве по разрешению: минимум 40 МРП x 12 = 2 076 000
    assert K.labor_immigrant_income(1_000_000, 12) == 40 * 4325 * 12
    # не трудовой иммигрант по ст. 373 п. 1: доход по договору 1 000 000
    assert K.labor_immigrant_income(1_000_000, 12, is_labor_immigrant=False) == 1_000_000


# --- nk/ipn/income_kinds.py::worker_noncash_income (НК ст. 372 п. 3) ---

def test_372_p3_pp1_money():
    # пп. 1): деньги 100 000 на невозвратной основе: доход 100 000; при дебиторской задолженности (абзац последний п. 3): 0
    assert K.worker_noncash_income() == 0
    assert K.worker_noncash_income(money_received=100_000) == 100_000
    assert K.worker_noncash_income(money_received=100_000, receivable_created=True) == 0


def test_372_p3_pp6_not_by_employer():
    # пп. 6): долг 30 000 прощён по решению работодателя: доход 30 000; прекращён по сроку давности: 0
    assert K.worker_noncash_income(debt_forgiven=30_000) == 30_000
    assert K.worker_noncash_income(debt_forgiven=30_000, debt_forgiven_by_employer=False) == 0


def test_372_p3_pp5_rus_paid_only():
    # пп. 5) рус: услуги «на возмездной основе»: цена 400 000, расходы 1 000 000: 600 000
    assert K.worker_noncash_income(services_price=400_000, services_cost=1_000_000, services_text='rus') == 600_000
    # безвозмездная услуга (цена 0): по пп. 5) не доход, 0 (доход по пп. 3): 300 000 x 1,16 = 348 000)
    assert K.worker_noncash_income(services_price=0.0, services_cost=300_000, services_text='rus') == 0
    assert K.worker_noncash_income(works_received=300_000) == pytest.approx(348_000)
    # вариант kaz: только безвозмездные (Р3.4-7): цена 0, расходы 1 000 000: 1 000 000
    assert K.worker_noncash_income(services_price=0, services_cost=1_000_000, services_text='kaz') == 1_000_000


# --- nk/ipn/non_income.py (НК ст. 366, 370) ---
from nk.ipn import non_income as N  # noqa: E402
from nk.ipn.params import Params  # noqa: E402

MRP = 4325   # МРП 2026 (закон о бюджете 2026, ст. 8)


def test_366_pp17_per_diem_training():
    # пп. 17): 50 дней обучения без командировки, 6 МРП x 50 = 1 297 500: не доход; не по специальности: вся сумма 1 297 500
    assert N.per_diem_taxable(1_297_500, 50, False, Params(), False) == 0
    assert N.per_diem_taxable(1_297_500, 50, False, Params(), False, regime='training', related_to_activity=False) == 1_297_500
    # проживание 60 000 при норме 50 000: превышение 10 000
    assert N.per_diem_taxable(1_297_500, 50, False, Params(), False, regime='training', lodging_paid=60_000, lodging_norm=50_000) == 10_000


def test_366_pp2_documents_travel_lodging():
    # пп. 2): суточные 6 МРП x 10 = 259 500 не доход
    assert N.per_diem_taxable(259_500, 10) == 0
    assert N.per_diem_taxable(259_500, 10, documented=False) == 259_500                          # «на основании документов»
    assert N.per_diem_taxable(259_500, 10, travel_paid=100_000) == 0                              # проезд к месту командировки
    assert N.per_diem_taxable(259_500, 10, travel_paid=100_000, travel_within_locality=True) == 100_000   # «в пределах одного населенного пункта»
    assert N.per_diem_taxable(259_500, 10, lodging_paid=200_000, lodging_inpatient=50_000) == 50_000      # стационарное лечение
    with pytest.raises(ValueError):
        N.per_diem_taxable(259_500, 10, regime='x')


def test_366_pp3_pp4_state():
    # 50 дней, вариант А: доход 6 МРП x 10 = 259 500; госучреждение: в размерах законодательства, предела 40 дней нет
    assert N.per_diem_taxable(1_297_500, 50) == 259_500
    assert N.per_diem_taxable(1_297_500, 50, regime='state', state_limit=1_297_500) == 0
    assert N.per_diem_taxable(1_297_500, 50, regime='nb', state_limit=1_297_500) == 0
    assert N.per_diem_taxable(1_297_500, 50, regime='state', state_limit=1_000_000) == 297_500
    with pytest.raises(ValueError):
        N.per_diem_taxable(1_297_500, 50, regime='state')                                          # размер по законодательству вне sources


def test_370_pp17_board():
    assert N.per_diem_taxable(259_500, 10, regime='board') == 0
    assert N.per_diem_taxable(259_500, 10, regime='board', board_at_residence=True) == 259_500     # место = место проживания
    assert N.per_diem_taxable(259_500, 10, regime='board', travel_paid=100_000, documented=False) == 100_000
    # за границей 8 МРП x 10 = 346 000; проживание сверх предельных норм на 50 000
    assert N.per_diem_taxable(346_000, 10, True, regime='board', lodging_paid=250_000, lodging_norm=200_000) == 50_000
    assert N.per_diem_taxable(259_500, 10, regime='board', lodging_paid=60_000, documented=False) == 60_000


def test_370_pp2_advert_conditions():
    # 5 МРП = 21 625; единица 10 000: не доход
    assert N.advert_gift_taxable(10_000, 1, Params(mrp=4325)) == 0
    assert N.advert_gift_taxable(10_000, 1, Params(mrp=4325), from_tax_agent=False) == 10_000
    assert N.advert_gift_taxable(10_000, 1, Params(mrp=4325), advertising_purpose=False) == 10_000
    # Н3.5-53: набор из двух чашек по 15 000: две единицы (0) или одна единица 30 000 > 21 625 (30 000)
    assert N.advert_gift_taxable(15_000, 2, Params(mrp=4325)) == 0
    assert N.advert_gift_taxable(15_000, 2, Params(mrp=4325), unit_reading='set') == 30_000
    with pytest.raises(ValueError):
        N.advert_gift_taxable(15_000, 2, unit_reading='x')


def test_366_pp17_training_no_trip():
    # проживание 50 000 за 3 дня: норма 10 000 в день: превышение 20 000; норма не задана: ValueError (акт вне sources)
    assert N.training_no_trip_taxable(0, 3, 50_000, 10_000, False, True, 0, 0) == 20_000
    with pytest.raises(ValueError):
        N.training_no_trip_taxable(0, 3, 50_000, None, False, True, 0, 0)
    # с командировкой: деньги как суточные пп. 2), не более 40 дней: 6 x 4 325 x 10 = 259 500
    assert N.training_no_trip_taxable(6 * MRP * 50, 50, 0, None, False, True, 0, 0) == 0
    assert N.training_no_trip_taxable(6 * MRP * 50, 50, 0, None, False, True, 0, 0, with_trip=True) == 6 * MRP * 10
    # не по законодательству: деньги доход 100 000
    assert N.training_no_trip_taxable(100_000, 5, 0, None, False, True, 0, 0, per_law=False) == 100_000
    # промежуточная поездка 20 000: доход
    assert N.training_no_trip_taxable(0, 30, 0, None, False, True, 0, 20_000) == 0
    assert N.training_no_trip_taxable(0, 30, 0, None, False, True, 0, 0, travel_intermediate=20_000) == 20_000
    # смешанное: 5 дней в РК: 147 050 - 129 750 = 17 300; 3 дня в РК и 2 за границей: предел 6x4325x3 + 8x4325x2 = 147 050: 0
    assert N.training_no_trip_taxable(147_050, 5, 0, None, False, True, 0, 0) == 147_050 - 6 * MRP * 5
    assert N.training_no_trip_taxable(147_050, 5, 0, None, False, True, 0, 0, days_abroad=2) == 0


# --- nk/ipn/other.py ---
import datetime as _dt  # noqa: E402
from nk.ipn import other as O  # noqa: E402


def test_394_p6_practice_due():
    # ст. 394 п. 6: за март 2026 не позднее 5 апреля; 05.04.2026 воскресенье: перенос на 06.04.2026 (ст. 64 п. 2)
    assert O.ipn_private_practice(100_000) == 9_000
    assert O.ipn_private_practice(100_000, period=(2026, 3)) == (9_000, _dt.date(2026, 4, 6))
    assert O.ipn_private_practice(100_000, period=(2026, 12))[1] >= _dt.date(2027, 1, 5)


def test_363_pp4_farm_scale_agri():
    # порог 230 000 МРП = 994 750 000; налог с 2 000 000 000: 99 475 000 + 0,15 x 1 005 250 000 = 250 262 500
    # налог по шкале с сельхоздохода 1 000 000 000: 99 475 000 + 0,15 x 5 250 000 = 100 262 500; уменьшение 70%: 70 183 750
    assert O.ipn_ip_general(2_000_000_000, farm_agri_share=0.5, is_farm=True) == pytest.approx(180_078_750)
    assert O.ipn_ip_general(2_000_000_000, farm_agri_share=0.0, is_farm=True) == pytest.approx(250_262_500)
    assert O.ipn_ip_general(2_000_000_000, farm_agri_share=0.5, is_farm=True, farm_mode='proportional') == pytest.approx(162_670_625)
    # ниже порога: 100 000 000 x 10% = 10 000 000, доля 1: 10 000 000 x 0,3 = 3 000 000
    assert O.ipn_ip_general(100_000_000, farm_agri_share=1.0, is_farm=True) == pytest.approx(3_000_000)
    with pytest.raises(ValueError):
        O.ipn_ip_general(100_000_000, farm_agri_share=1.5, is_farm=True)
    with pytest.raises(ValueError):
        O.ipn_ip_general(100_000_000, farm_mode='x')


def test_411_practice_taxable():
    B360 = 360 * MRP                     # 1 557 000
    assert O.private_practice_taxable(30_000_000, 0, 4325) == 30_000_000 - B360
    # абз. 3-4: совокупно 40 000 000 > 8500 МРП (36 762 500): доход у агента 10 000 000 прибавляется
    assert O.private_practice_taxable(30_000_000, 0, 4325, agent_income=10_000_000) == 40_000_000 - B360
    # Р-6 вариант Б: ниже порога вычетов нет
    assert O.private_practice_taxable(10_000_000, 0, 4325) == 10_000_000 - B360
    assert O.private_practice_taxable(10_000_000, 0, 4325, abz='B') == 10_000_000
    assert O.private_practice_taxable(40_000_000, 0, 4325, abz='B') == 40_000_000 - B360
    # ст. 409 п. 2: превышение вычетов у агента 500 000
    assert O.private_practice_taxable(10_000_000, 0, 4325, agent_excess=500_000) == 10_000_000 - B360 - 500_000
    with pytest.raises(ValueError):
        O.private_practice_taxable(10_000_000, abz='C')


def test_401_404_practice_deductions():
    B360 = 360 * MRP
    # ст. 404 п. 1 пп. 1): инвалидность I, II группы: 5000 МРП = 21 625 000
    assert O.private_practice_taxable(30_000_000, 0, 4325, social_group='inv12') == 30_000_000 - B360 - 5000 * MRP
    # пп. 2): 882 МРП = 3 814 650
    assert O.private_practice_taxable(10_000_000, 0, 4325, social_group='other') == 10_000_000 - B360 - 882 * MRP
    # пп. 3): двое детей с инвалидностью: 2 x 882 МРП; опекун в силу трудовых отношений: нет
    assert O.private_practice_taxable(10_000_000, 0, 4325, disabled_children=2) == 10_000_000 - B360 - 2 * 882 * MRP
    assert O.private_practice_taxable(10_000_000, 0, 4325, disabled_children=1, guardian_by_employment=True) == 10_000_000 - B360
    # п. 2: основания в году нет
    assert O.private_practice_taxable(10_000_000, 0, 4325, social_group='other', social_basis_in_year=False) == 10_000_000 - B360
    # ст. 401 п. 2 пп. 2): базовый вычет применён у агента 12 месяцев: самостоятельно не применяется
    assert O.private_practice_taxable(10_000_000, 0, 4325, base_months_at_agent=12) == 10_000_000
    # Р-1 вариант Б: доход в одном месяце, вычет 30 МРП = 129 750
    assert O.private_practice_taxable(10_000_000, 0, 4325, base_mode='monthly', months_with_income=1) == 10_000_000 - 30 * MRP


def test_13_p4_distribution():
    assert O.distribution_dividend(10_000_000, 1_000_000, 'shares', 0, 0, 0, None, 0) == 9_000_000
    # Сп меньше Су: формула даёт -500 000; по умолчанию допущение 0
    assert O.distribution_dividend(500_000, 1_000_000, 'shares', 0, 0, 0, None, 0) == 0
    assert O.distribution_dividend(500_000, 1_000_000, 'shares', 0, 0, 0, None, 0, allow_negative=True) == -500_000
    # переоценка 2 000 000 в балансовой стоимости: Сп 8 000 000, Д 7 000 000
    assert O.distribution_dividend(10_000_000, 1_000_000, 'shares', 0, 0, 0, None, 0, revaluation=2_000_000) == 7_000_000
    # ст. 13 п. 2 пп. 1): чистый доход по акциям: дивиденд целиком 10 000 000
    assert O.distribution_dividend(10_000_000, 1_000_000, 'shares', 0, 0, 0, None, 0, basis=1) == 10_000_000
    with pytest.raises(ValueError):
        O.distribution_dividend(10_000_000, 1_000_000, basis=7)


# --- nk/ipn/personal.py ---
from nk.ipn import personal as PS  # noqa: E402
from nk.ipn.personal import Person  # noqa: E402

THR = 8500 * MRP     # 36 762 500


def test_409_p2_base_unapplied_both():
    # ст. 409 п. 2: превышение 200 000 и не применённые 3 месяца x 30 МРП (389 250) вместе: 589 250
    assert PS._base_unapplied(Person(base_excess=200000, base_months=0)) == 200_000
    assert PS._base_unapplied(Person(base_excess=200000, base_months=3)) == 200_000 + 3 * 30 * MRP
    # ст. 403: предел 360 МРП общий; у агента применено 9 месяцев (1 167 750): остаток 389 250
    assert PS._base_unapplied(Person(base_excess=1000000, base_months=0)) == 1_000_000
    assert PS._base_unapplied(Person(base_excess=1000000, base_applied=9 * 30 * MRP)) == 360 * MRP - 9 * 30 * MRP


def test_411_total_income_threshold_sum():
    # последний абзац ст. 411 п. 1: совокупная сумма без исключения дивидендов, дохода ИП, иммигранта
    assert PS.total_income(Person(agent_income=35_000_000), False) == 35_000_000
    assert PS.total_income(Person(agent_income=35_000_000, dividends=2_000_000), False) == 37_000_000
    assert PS.total_income(Person(self_income=35_000_000, ip_income=2_000_000), False) == 37_000_000
    assert PS.total_income(Person(self_income=35_000_000, immigrant_income=2_000_000), False) == 37_000_000


def test_411_taxable_self():
    # Р-6 вариант Б: ниже порога уменьшение ст. 400 п. 1 не применяется: 2 000 000
    assert PS.taxable_self(Person(self_income=2000000, reductions_400=500000), abz='B') == 2_000_000
    assert PS.taxable_self(Person(self_income=THR + 1, reductions_400=500000), abz='B') == THR + 1 - 500_000
    # ст. 409 п. 1: без документов вычет социальных платежей не применяется
    assert PS.taxable_self(Person(self_income=THR + 1, social_payments=100000), abz='B') == THR + 1 - 100_000
    assert PS.taxable_self(Person(self_income=THR + 1, social_payments=100000, deduction_docs=False), abz='B') == THR + 1
    # доход трудового иммигранта облагается по п. 4, не по п. 1
    assert PS.taxable_self(Person(self_income=1000000), abz='A') == 1_000_000
    assert PS.taxable_self(Person(immigrant_income=1000000), abz='A') == 0
    # совокупно ровно 8500 МРП: доход у агента не добавляется; плюс дивиденды 1 000 000: добавляется
    assert PS.taxable_self(Person(self_income=1000000, agent_income=THR - 1_000_000), abz='A') == 1_000_000
    assert PS.taxable_self(Person(self_income=1000000, agent_income=THR - 1_000_000, dividends=1_000_000), abz='A') == THR
    with pytest.raises(ValueError):
        PS.taxable_self(Person(self_income=1000000), abz='C')


def test_412_413_ipn_due():
    # ст. 412 п. 3, ст. 414: зачёт КПН КИК 200 000: 1 000 000 - 200 000 = 800 000
    assert PS.ipn_due(Person(self_income=10_000_000)) == 1_000_000
    assert PS.ipn_due(Person(self_income=10_000_000, cfc_kpn_credit=200_000)) == 800_000
    # «в случае включения»: abz='A', доход у агента 10 000 000 ниже порога не включён: налог 500 000, удержанное не вычитается
    assert PS.ipn_due(Person(self_income=5_000_000, agent_income=10_000_000, agent_tax_withheld=1_000_000), abz='A') == 500_000
    over = PS.ipn_due(Person(self_income=5_000_000, agent_income=40_000_000, agent_tax_withheld=4_161_875), abz='A')
    assert over == pytest.approx(THR * 0.10 + (45_000_000 - THR) * 0.15 - 4_161_875)
    # ст. 413 п. 1: в пределах ставки: доход из-за рубежа 5 000 000, предел 500 000
    assert PS.ipn_due(Person(self_income=10_000_000, foreign_tax_credit=800_000)) == 200_000
    assert PS.ipn_due(Person(self_income=10_000_000, foreign_tax_credit=800_000, foreign_income=5_000_000)) == 500_000
    # ст. 412 п. 2: частная практика по ст. 363 пп. 2) 9%: 900 000
    assert PS.ipn_due(Person(practice_taxable=10_000_000)) == pytest.approx(900_000)
