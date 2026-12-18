"""Правки ядра, пачка p18: nk/kpn/fixed_assets.py, nk/kpn/fx_gain.py, nk/kpn/gains.py (записи в docs/v5/yadro/p18.md).
Ожидаемые числа посчитаны по тексту норм (МРП 4 325 на 2026 год, sources/budget2026_rus.txt ст. 8)."""
import pytest

from nk.kpn.fixed_assets import small_balance_deduction


# --- small_balance_deduction (НК ст. 282, sources/nk/st_0282.txt) ---

def test_small_balance_keeps_282_4():
    # ст. 282 п. 4: «меньшую, чем 300-кратный размер МРП»: 300 x 4 325 = 1 297 500
    assert small_balance_deduction(1_297_499, 4325, False, 'A') == 1_297_499
    assert small_balance_deduction(1_297_500, 4325, False, 'A') == 0
    # ст. 282 п. 3, развилка Р3.9-A56
    assert small_balance_deduction(1_000_000, 4325, True, 'A') == 0
    assert small_balance_deduction(1_000_000, 4325, True, 'B') == 1_000_000


def test_small_balance_reading_out_of_list():
    # переключатель развилки Р3.9-A56 принимает только 'A' и 'B'
    with pytest.raises(ValueError):
        small_balance_deduction(1_000_000, 4325, True, 'C')
    with pytest.raises(ValueError):
        small_balance_deduction(1_000_000, 4325, False, 'C')


def test_small_balance_282_5_subsoil_liquidation():
    # ст. 282 п. 5 ч. 1: недропользователь ТПИ в периоде завершения ликвидации: весь баланс 5 000 000 (без предела 300 МРП)
    assert small_balance_deduction(5_000_000, 4325, False, 'A', tpi_subsoil_user=True, liquidation_completed=True) == 5_000_000
    # не в периоде завершения ликвидации: только п. 4, баланс не меньше 1 297 500: 0
    assert small_balance_deduction(5_000_000, 4325, False, 'A', tpi_subsoil_user=True, liquidation_completed=False) == 0
    # не недропользователь ТПИ: только п. 4
    assert small_balance_deduction(5_000_000, 4325, False, 'A') == 0


def test_small_balance_282_5_cap():
    # ст. 282 п. 5 ч. 3: не более 150 000 МРП = 150 000 x 4 325 = 648 750 000
    assert small_balance_deduction(700_000_000, 4325, False, 'A', tpi_subsoil_user=True, liquidation_completed=True) == 648_750_000
    # МРП на последнее число периода: при 4 000 предел 600 000 000
    assert small_balance_deduction(700_000_000, 4000, False, 'A', tpi_subsoil_user=True, liquidation_completed=True) == 600_000_000


def test_small_balance_282_5_other_contract():
    # ст. 282 п. 5 ч. 2: нет СГД или убыток по контракту: вычет по этому контракту 0 (производится по другому контракту)
    assert small_balance_deduction(5_000_000, 4325, False, 'A', tpi_subsoil_user=True, liquidation_completed=True,
                                   contract_no_income_or_loss=True) == 0
    assert small_balance_deduction(5_000_000, 4325, False, 'A', tpi_subsoil_user=True, liquidation_completed=True,
                                   contract_no_income_or_loss=False) == 5_000_000


def test_small_balance_282_1_sold_group1():
    # ст. 282 п. 1: проданный объект группы I: баланс 1 000 000 признаётся результатом выбытия (ст. 340 п. 2, 6),
    # корректировка до нуля «не подлежит вычету»: вычета малого баланса нет
    assert small_balance_deduction(1_000_000, 4325, False, 'A', disposed_group1=True) == 0
    assert small_balance_deduction(1_000_000, 4325, False, 'B', disposed_group1=True) == 0
    assert small_balance_deduction(1_000_000, 4325, False, 'A', disposed_group1=False) == 1_000_000


# --- fx_gain_tenge (НК ст. 250 п. 8, sources/nk/st_0250.txt:28) ---
from nk.kpn.fx_gain import fx_gain_tenge


def test_fx_gain_keeps_conversion():
    # ст. 250 п. 8: прирост 100 000 долларов x курс дня 450 = 45 000 000 тг; вариант Б Р3.5-7: x 500 = 50 000 000
    assert fx_gain_tenge(100_000, 450, 500, 'sale_day') == 45_000_000
    assert fx_gain_tenge(100_000, 450, 500, 'period_end') == 50_000_000
    with pytest.raises(ValueError):
        fx_gain_tenge(100_000, 450, 500, 'other')


def test_fx_gain_tenge_operation_not_converted():
    # ст. 250 п. 8 «В случае, если стоимость ... выражена в иностранной валюте и (или) операция произведена в иностранной валюте»:
    # стоимость и операция в тенге: пересчёта нет, прирост 100 000 тг
    assert fx_gain_tenge(100_000, 450, 500, 'sale_day', foreign_currency=False) == 100_000
    assert fx_gain_tenge(100_000, 450, 500, 'period_end', foreign_currency=False) == 100_000


# --- reduce_sgd (НК ст. 255, ст. 329; sources/nk/st_0255.txt, st_0329.txt) ---
from nk.kpn.gains import reduce_sgd


def test_reduce_sgd_keeps_defaults():
    # ст. 255 п. 1 пп. 1)-5): 1 000 000 - 300 000 - 200 000 = 500 000; п. 2 пп. 1) до 01.01.2029
    assert reduce_sgd(1_000_000, dividends=300_000) == 700_000
    assert reduce_sgd(1_000_000, mining=200_000) == 800_000
    assert reduce_sgd(1_000_000, trust_income=250_000) == 750_000
    assert reduce_sgd(1_000_000, nonprofit=400_000) == 600_000
    assert reduce_sgd(1_000_000, agri_support=150_000) == 850_000
    assert reduce_sgd(1_000_000, improvement_org_income=300_000, year=2026) == 700_000
    assert reduce_sgd(1_000_000, claim_assignment_income=200_000, year=2026) == 800_000


def test_reduce_sgd_others_not_reduced():
    # ст. 255 п. 1, 2: перечень закрыт, «иные доходы» СГД не уменьшают: 1 000 000
    assert reduce_sgd(1_000_000, others=100_000) == 1_000_000


def test_reduce_sgd_255_conditions():
    # пп. 1): дивиденды постоянного учреждения нерезидента, не соответствующие ст. 681 пп. 7): уменьшения нет
    assert reduce_sgd(1_000_000, dividends=300_000, dividends_pe_not_681_7=True) == 1_000_000
    # пп. 2): цифровые активы, доход майнинга по которым не определён по ст. 325 п. 1: уменьшения нет
    assert reduce_sgd(1_000_000, mining=200_000, mining_325_1=False) == 1_000_000
    # пп. 3): доход получил не учредитель доверительного управления: уменьшения нет
    assert reduce_sgd(1_000_000, trust_income=250_000, trust_founder=False) == 1_000_000
    # пп. 5): оператор программы не НПП (или услуги не за счёт бюджета): уменьшения нет
    assert reduce_sgd(1_000_000, agri_support=150_000, agri_npp_budget=False) == 1_000_000
    # п. 2 пп. 1): плательщик не организация по улучшению качества кредитных портфелей: уменьшения нет
    assert reduce_sgd(1_000_000, improvement_org_income=300_000, year=2026, is_improvement_org=False) == 1_000_000
    # п. 2 пп. 2): не банк второго уровня или права требования не выкуплены у такой организации: уменьшения нет
    assert reduce_sgd(1_000_000, claim_assignment_income=200_000, year=2026, bank_buyback_from_improvement_org=False) == 1_000_000


def test_reduce_sgd_329_nonprofit():
    # ст. 329 п. 1 ч. 1, 3: условия не соблюдены: исключения нет
    assert reduce_sgd(1_000_000, nonprofit=400_000, no_profit_purpose=False) == 1_000_000
    assert reduce_sgd(1_000_000, nonprofit=400_000, no_distribution=False) == 1_000_000
    assert reduce_sgd(1_000_000, nonprofit=400_000, public_interest=False) == 1_000_000
    # ст. 329 п. 3: АО, учреждение, потребительский кооператив статью не применяют
    for form in ('joint_stock', 'institution', 'consumer_coop'):
        assert reduce_sgd(1_000_000, nonprofit=400_000, nonprofit_form=form) == 1_000_000
    # ст. 329 п. 1 ч. 2 (перечень закрыт), п. 2: выручка от реализации облагается: 1 000 000; членские взносы исключаются: 600 000
    assert reduce_sgd(1_000_000, nonprofit_kinds={'other': 400_000}) == 1_000_000
    assert reduce_sgd(1_000_000, nonprofit_kinds={'membership_fees': 400_000}) == 600_000
    assert reduce_sgd(1_000_000, nonprofit_kinds={'membership_fees': 300_000, 'other': 100_000}) == 700_000
    with pytest.raises(ValueError):
        reduce_sgd(1_000_000, nonprofit_kinds={'sales_typo': 400_000})


# --- disposal_result (НК ст. 250 п. 5, ст. 251, 252, 254; sources/nk/st_0250.txt, st_0251.txt, st_0252.txt, st_0254.txt) ---
from nk.kpn.gains import disposal_result


def test_disposal_result_keeps_defaults():
    # ст. 251 п. 1 пп. 1): 10 000 000 - 8 000 000 = 2 000 000; ст. 254 п. 2: со знаком; Р-16 вариант А: убыток долговой бумаги при реорганизации 0
    assert disposal_result('share', 10_000_000, 8_000_000) == 2_000_000
    assert disposal_result('land', 10_000_000, 6_000_000) == 4_000_000
    assert disposal_result('ip', 800_000, 1_000_000) == -200_000
    assert disposal_result('debt', 900_000, 1_000_000, True, 'A') == 0
    assert disposal_result('debt', 900_000, 1_000_000, True, 'B') == -100_000


def test_disposal_result_switch_and_kind_out_of_list():
    with pytest.raises(ValueError):
        disposal_result('debt', 900_000, 1_000_000, True, 'C')
    with pytest.raises(ValueError):
        disposal_result('облигация', 900_000, 1_000_000, True, 'A')


def test_disposal_result_contribution_caps():
    # ст. 250 п. 5: по акту 10 000 000, в оплату зачтено 8 000 000: 8 000 000 - 6 000 000 = 2 000 000
    assert disposal_result('land', 10_000_000, 6_000_000, paid_for_value=8_000_000) == 2_000_000
    # ст. 251 п. 3 пп. 2)-4): первоначальная не более суммы оплаты: 10 000 000 - 6 000 000 = 4 000 000; 10 000 000 - 5 000 000 = 5 000 000
    assert disposal_result('share', 10_000_000, 8_000_000, paid_for_cost=6_000_000) == 4_000_000
    assert disposal_result('share', 10_000_000, 7_000_000, paid_for_cost=5_000_000) == 5_000_000
    assert disposal_result('share', 10_000_000, 9_000_000, paid_for_cost=6_000_000) == 4_000_000
    # ст. 252 п. 5 пп. 1): 2 000 000 - 1 200 000 = 800 000; ст. 254 п. 5 пп. 1): 5 000 000 - 3 000 000 = 2 000 000
    assert disposal_result('security', 2_000_000, 1_600_000, paid_for_cost=1_200_000) == 800_000
    assert disposal_result('land', 5_000_000, 4_000_000, paid_for_cost=3_000_000) == 2_000_000


def test_disposal_result_share_fraction():
    # ст. 251 п. 3: пропорционально размеру выбывающей доли: половина: 600 000 - 1 000 000 x 0,5 = 100 000
    assert disposal_result('share', 600_000, 1_000_000, share_fraction=0.5) == 100_000
    assert disposal_result('share', 600_000, 1_000_000) == -400_000


def test_disposal_result_revaluation_and_excluded_costs():
    # ст. 251 п. 3 пп. 6): без переоценки: 10 000 000 - (8 000 000 - 2 000 000) = 4 000 000
    assert disposal_result('share', 10_000_000, 8_000_000, revaluation_in_cost=2_000_000) == 4_000_000
    # ст. 254 п. 6: 3 000 000 - (2 000 000 - 500 000) = 1 500 000; 3 000 000 - (2 000 000 - 800 000) = 1 800 000
    assert disposal_result('long_asset', 3_000_000, 2_000_000, revaluation_in_cost=500_000) == 1_500_000
    assert disposal_result('long_asset', 3_000_000, 2_000_000, revaluation_in_cost=800_000) == 1_800_000
    # ст. 252 п. 5 пп. 2) (затраты ст. 286 пп. 16)): 2 000 000 - (1 600 000 - 100 000) = 500 000
    assert disposal_result('security', 2_000_000, 1_600_000, excluded_costs_in_cost=100_000) == 500_000
    # ст. 254 п. 5 пп. 2) (амортизационные отчисления): 2 000 000 - (1 500 000 - 200 000) = 700 000
    assert disposal_result('long_asset', 2_000_000, 1_500_000, depreciation_in_cost=200_000) == 700_000


def test_disposal_result_debt_coupon_and_amortization():
    # ст. 252 п. 2 пп. 1): без купона: (1 050 000 - 30 000) - 1 000 000 = 20 000
    assert disposal_result('debt', 1_050_000, 1_000_000, coupon_in_value=30_000) == 20_000
    # с учётом амортизации дисконта: 1 000 000 - (950 000 + 30 000) = 20 000
    assert disposal_result('debt', 1_000_000, 950_000, discount_premium_amortization=30_000) == 20_000


def test_disposal_result_fifo():
    # ст. 252 п. 5 ч. 2: первые по времени поступления: лот 10 штук за 800 000, затем 10 штук за 1 000 000; выбыло 10 штук: 1 000 000 - 800 000 = 200 000
    assert disposal_result('security', 1_000_000, 0, fifo_lots=[(10, 800_000), (10, 1_000_000)], units_sold=10) == 200_000


def test_disposal_result_astana_hub_ip():
    # ст. 254 п. 3 (до 01.01.2029, ст. 848 п. 2 пп. 3)): убыток по ИС участника «Астана Хаб» не учитывается: 0; в 2029: -200 000
    assert disposal_result('ip', 800_000, 1_000_000, astana_hub_ip=True) == 0
    assert disposal_result('ip', 800_000, 1_000_000, astana_hub_ip=True, year=2029) == -200_000


# --- category_total (НК ст. 251 п. 1, 252 п. 3, 254 п. 1, 3, 4; sources/nk/st_0251.txt, st_0252.txt, st_0254.txt) ---
from nk.kpn.gains import category_total


def test_category_total_keeps_defaults():
    # ст. 251 п. 1 ч. 2: 500 000 - 200 000 = 300 000 доход; ст. 252 п. 3 без льготируемой: (500 000, 0)
    assert category_total([500_000, -200_000], [False, False]) == (300_000, 0)
    assert category_total([500_000, -200_000], [False, True]) == (500_000, 0)
    assert category_total([1_000_000, -1_000_000]) == (0, 0)


def test_category_total_flags_length():
    # флагов меньше, чем операций: вызов отвергается
    with pytest.raises(ValueError):
        category_total([500_000, -200_000], [False])


def test_category_total_254_by_kind():
    # ст. 254 п. 4: «по каждому виду активов»: земля +1 000 000 и незавершённое строительство -1 000 000: по земле доход 1 000 000, по стройке убыток 1 000 000
    assert category_total([1_000_000, -1_000_000], kinds=['land', 'construction'], kind='land') == (1_000_000, 0)
    assert category_total([1_000_000, -1_000_000], kinds=['land', 'construction'], kind='construction') == (0, 1_000_000)
    # ст. 254 п. 1 пп. 1): здание (фиксированный актив, 'other') в сумму вида не входит: (0, 0); земля входит: (2 000 000, 0)
    assert category_total([2_000_000], kinds=['other'], kind='land') == (0, 0)
    assert category_total([2_000_000], kinds=['land'], kind='land') == (2_000_000, 0)
    # пп. 2): -300 000 по введённому зданию не входит в сумму незавершённого строительства: (1 000 000, 0)
    assert category_total([1_000_000, -300_000], kinds=['construction', 'other'], kind='construction') == (1_000_000, 0)
    # пп. 3), 4): установленное оборудование, запасы ('other'): (0, 0)
    assert category_total([5_000], kinds=['other'], kind='equipment') == (0, 0)
    assert category_total([70_000], kinds=['other'], kind='long_asset') == (0, 0)
    # пп. 5): ювелирное золото в запасах ('other') не входит: (3 000 000, 0)
    assert category_total([3_000_000, 1_000_000], kinds=['gold', 'other'], kind='gold') == (3_000_000, 0)
    # ст. 252 п. 3: все ценные бумаги (долговые и недолговые) одной суммой: 500 000 - 200 000
    assert category_total([500_000, -200_000], kinds=['security', 'debt'], kind=('security', 'debt', 'debt_security')) == (300_000, 0)
    with pytest.raises(ValueError):
        category_total([1_000_000], kinds=['земля'], kind='land')
    with pytest.raises(ValueError):
        category_total([1_000_000], kinds=['land', 'land'], kind='land')
    with pytest.raises(ValueError):
        category_total([1_000_000], kinds=['land'])


def test_category_total_254_3_astana_hub():
    # ст. 254 п. 3, 4: убыток -400 000 по ИС участника «Астана Хаб» в общую сумму не входит: (1 000 000, 0); с 2029 входит: (600 000, 0)
    assert category_total([1_000_000, -400_000], astana_hub_ip=[False, True]) == (1_000_000, 0)
    assert category_total([1_000_000, -400_000], astana_hub_ip=[False, True], year=2029) == (600_000, 0)
