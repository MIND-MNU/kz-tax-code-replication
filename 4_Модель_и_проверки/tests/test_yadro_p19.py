"""Правки ядра, пачка p19: nk/kpn/income_items.py (doubtful_income, compensation_income, writeoff_income, revenue) и
nk/kpn/non_income.py (distribution_to_participant). Ожидаемые числа по тексту норм (sources/nk/st_0238.txt, st_0239.txt, st_0241.txt,
st_0242.txt, st_0245.txt)."""
from datetime import date

import pytest

from nk.kpn import income_items as I


# --- НК ст. 241: doubtful_income ---

def test_doubtful_income_kind_scope_out_of_list_241():
    # НК ст. 241 п. 2 пп. 1)-4): виды обязательств 'other', 'wages', 'loan', 'lease'; иное значение (опечатка, 'dividend'): ValueError
    with pytest.raises(ValueError):
        I.doubtful_income(1_000_000, 3, 0, 0, 0, 'dividend', 'p2')
    # переключатель scope: 'p2', 'p1'; 'p3': ValueError
    with pytest.raises(ValueError):
        I.doubtful_income(1_000_000, 3, 0, 0, 0, 'lease', 'p3')
    # сохранение: обычное обязательство 1 000 000, три года прошли: доход 1 000 000 (ст. 241 п. 1)
    assert I.doubtful_income(1_000_000, 3, 0, 0, 0, 'other', 'p2') == 1_000_000


def test_doubtful_income_lease_loan_scope_p1_241():
    # Развилка Р3.5-6 снята (А3-52, docs/v3/razvilki.md:87): НК ст. 241 п. 2 пп. 2) исчисляет срок «по сомнительным обязательствам, возникшим
    # по договорам лизинга», пп. 4) «не указанным в подпунктах 1) – 3)»: лизинг и кредит входят в п. 1. Лизинг 1 000 000: доход 1 000 000 при любом scope.
    assert I.doubtful_income(1_000_000, 3, 0, 0, 0, 'lease', 'p1') == 1_000_000
    # кредит 1 200 000, из них сумма займа 1 000 000 (ст. 241 п. 1 ч. 2 не включается): 1 200 000 - 1 000 000 = 200 000
    assert I.doubtful_income(1_200_000, 3, 1_000_000, 0, 0, 'loan', 'p1') == 200_000
    assert I.doubtful_income(1_000_000, 3, 0, 0, 0, 'other', 'p1') == 1_000_000


def test_doubtful_income_period_241_p2():
    # НК ст. 241 п. 2: «признается в налоговом периоде, в котором истек трехлетний период». Срок исполнения 10.03.2022 (пп. 4) абз. 2):
    # счёт с 11.03.2022, три года истекли 10.03.2025: доход 2025 года; в 2026 году (years_elapsed 4.5) дохода нет.
    kw = dict(kind='other', due_date=date(2022, 3, 10))
    assert I.doubtful_income(1_000_000, 4.5, period_year=2026, **kw) == 0
    assert I.doubtful_income(1_000_000, 3, period_year=2025, **kw) == 1_000_000
    assert I.doubtful_income(1_000_000, 2.9, period_year=2024, **kw) == 0


def test_doubtful_income_start_by_kind_241_p2():
    # пп. 1): кредит, срок уплаты вознаграждения 30.06.2023: счёт с 01.07.2023, истечение 30.06.2026: доход 2026 года 1 000 000, в 2025 году 0
    # (если вызывающий считал три года от выдачи кредита 01.01.2023, срок по норме в 2025 году ещё не истёк).
    assert I.doubtful_income(1_000_000, 3, kind='loan', due_date=date(2023, 6, 30), period_year=2025) == 0
    assert I.doubtful_income(1_000_000, 3, kind='loan', due_date=date(2023, 6, 30), period_year=2026) == 1_000_000
    # пп. 2): лизинг, срок платежа 31.12.2022: счёт с 01.01.2023, истечение 31.12.2025: доход 2025 года
    assert I.doubtful_income(1_000_000, 3, kind='lease', due_date=date(2022, 12, 31), period_year=2025) == 1_000_000
    assert I.doubtful_income(1_000_000, 3, kind='lease', due_date=date(2022, 12, 31), period_year=2026) == 0
    # пп. 3): зарплата начислена 15.02.2023: счёт со дня начисления, истечение 14.02.2026: доход 2026 года 500 000
    assert I.doubtful_income(500_000, 3, kind='wages', accrual_date=date(2023, 2, 15), period_year=2026) == 500_000
    assert I.doubtful_income(500_000, 3, kind='wages', accrual_date=date(2023, 2, 15), period_year=2025) == 0
    # пп. 4) абз. 3: срок не определён, товар передан 01.01.2023: истечение 31.12.2025, доход 2025 года
    assert I.doubtful_income(1_000_000, 3, kind='other', delivery_date=date(2023, 1, 1), period_year=2025) == 1_000_000
    assert I.doubtful_income(1_000_000, 3, kind='other', delivery_date=date(2023, 1, 1), period_year=2026) == 0
    # без period_year прежнее поведение по years_elapsed
    assert I.doubtful_income(1_000_000, 2.99) == 0 and I.doubtful_income(1_160_000, 3, vat=160_000) == 1_000_000


# --- НК ст. 245: compensation_income ---

def test_compensation_income_no_subitem_245_p1():
    # НК ст. 245 п. 1: условие «ранее отнесены на вычеты» есть только в пп. 1), 4)-6); в пп. 2) (бюджетные средства на покрытие затрат) и пп. 3)
    # (компенсация ущерба) его нет: 1 000 000, не относившиеся на вычеты, по пп. 2) и 3) доход 1 000 000, по пп. 6) 0. Без подпункта функция
    # не может выбрать: было 0 молча, стало ValueError.
    with pytest.raises(ValueError):
        I.compensation_income(1_000_000, False, False, None)
    # было: ValueError и для (True, True, None); по норме страховая выплата при утрате, порче застрахованного фиксированного актива названа в пп. 3)
    # и исключена (ст. 245 п. 1 пп. 3), st_0245.txt:5): 0 (I11b, возврат аудитора)
    assert I.compensation_income(1_000_000, True, True, None) == 0
    assert I.compensation_income(1_000_000, False, False, 2) == 1_000_000
    assert I.compensation_income(1_000_000, False, False, 3) == 1_000_000
    assert I.compensation_income(1_000_000, False, False, 6) == 0
    # сохранение: вычет был, страховой выплаты по фиксированным активам нет: доход по любому подпункту
    assert I.compensation_income(1_000_000) == 1_000_000 == I.compensation_income(1_000_000, True, False, None)


def test_compensation_income_subitem_conditions_245_p1():
    f = I.compensation_income
    # пп. 1): «ранее признанных сомнительными и отнесенных на вычеты»: на вычетах, но сомнительным не признано: 0
    assert f(1_000_000, True, False, 1) == 1_000_000
    assert f(1_000_000, True, False, 1, recognized_doubtful=False) == 0
    # пп. 2): «на покрытие затрат (расходов)»: средства бюджета иного назначения не компенсация: 0
    assert f(1_000_000, False, False, 2) == 1_000_000
    assert f(1_000_000, False, False, 2, for_costs=False) == 0
    # пп. 3): «за исключением страховых выплат при утрате, порче застрахованных фиксированных активов»
    assert f(1_000_000, False, True, 3) == 0
    assert f(1_000_000, False, True, 3, insured_fixed_asset=False) == 1_000_000      # порча застрахованных запасов
    assert f(1_000_000, False, True, 3, loss_or_damage=False) == 1_000_000           # перерыв в деятельности, без утраты и порчи
    # пп. 4): «по договорам ненакопительного страхования»: возврат премии по накопительному: 0 по этой статье
    assert f(1_000_000, True, False, 4) == 1_000_000
    assert f(1_000_000, True, False, 4, non_accumulative=False) == 0
    # пп. 5): «в предыдущих налоговых периодах произвел ... уменьшение налогооблагаемого дохода»: уменьшение в текущем периоде: 0 по пп. 5)
    assert f(1_000_000, True, False, 5) == 1_000_000
    assert f(1_000_000, True, False, 5, deducted_in_prior_period=False) == 0


def test_compensation_income_period_245_p2():
    # НК ст. 245 п. 2: «признается в том налоговом периоде, в котором такая компенсация получена»: получена 15.01.2027: доход 2027 года
    f = I.compensation_income
    assert f(1_000_000, True, False, 6, received_date=date(2027, 1, 15), period_year=2026) == 0
    assert f(1_000_000, True, False, 6, received_date=date(2027, 1, 15), period_year=2027) == 1_000_000
    assert f(1_000_000, True, False, 6) == 1_000_000


# --- НК ст. 242: writeoff_income ---

_W = dict(vat=160_000, creditor_released=False, unclaimed_at_liquidation=False, court_no_claim=False, to_be_satisfied=0, doubtful=False,
          transferred_with_enterprise=False, liquidation_check=True, reading_242='A')


def test_writeoff_limitation_in_period_242_p1_pp3():
    # НК ст. 242 п. 1 пп. 3): «размер обязательства, по которому в налоговом периоде истек срок исковой давности»: 1 160 000 - НДС 160 000 = 1 000 000
    # в периоде истечения; давность истекла в прошлом периоде: в текущем дохода нет
    assert I.writeoff_income(1_160_000, limitation_expired=True, **_W) == 1_000_000
    assert I.writeoff_income(1_160_000, limitation_expired=True, limitation_in_period=False, **_W) == 0


def test_writeoff_primary_documents_242_p2():
    # НК ст. 242 п. 2: «равна сумме обязательств (за исключением суммы налога на добавленную стоимость), подлежавших выплате в соответствии с
    # первичными документами налогоплательщика»: по документам 1 160 000 с НДС 160 000: 1 000 000; первичных документов нет: 0
    w = dict(_W, creditor_released=True)
    assert I.writeoff_income(1_160_000, limitation_expired=False, **w) == 1_000_000
    assert I.writeoff_income(1_160_000, limitation_expired=False, primary_documents=False, **w) == 0
    # ликвидация без проверки (п. 1 пп. 2) ч. 1): слов о первичных документах нет, размер невостребованного обязательства остаётся
    liq = dict(_W, unclaimed_at_liquidation=True, liquidation_check=False)
    assert I.writeoff_income(1_160_000, limitation_expired=False, primary_documents=False, **liq) == 1_000_000


# --- НК ст. 239: revenue ---

def test_revenue_kind_237_239_p1():
    # НК ст. 239 п. 1: доход от реализации, «кроме доходов, включаемых в совокупный годовой доход в соответствии с подпунктами 2) – 31) пункта 2
    # статьи 237»: доход от выбытия фиксированного актива (ст. 237 п. 2 пп. 6)), дивиденды (пп. 12)), вознаграждение по депозиту, векселю (пп. 13)),
    # безвозмездно полученное имущество (пп. 11)) не доход от реализации: 0
    assert I.revenue(1_000_000, 0, 0) == 1_000_000
    assert I.revenue(1_000_000, 0, 0, kind='other_237') == 0
    with pytest.raises(ValueError):
        I.revenue(1_000_000, kind='dividend')
    assert I.revenue(1_160_000, 160_000) == 1_000_000                       # п. 2: без НДС


def test_revenue_services_239_p4():
    # НК ст. 239 п. 4: «В целях настоящего раздела к доходу от оказания услуг относятся также: 1) ... вознаграждения по кредиту (займу, микрокредиту),
    # по операциям репо; 2) ... по договору лизинга; 3) роялти; 4) ... имущественный наем (аренду), кроме лизинга»: 100 000 входит в доход от реализации
    for k in ('loan_interest', 'repo', 'lease_interest', 'royalty', 'rent'):
        assert I.revenue(100_000, 0, 0, kind=k) == 100_000
        # вне раздела КПН перечень п. 4 не действует: по ст. 239 это не доход от реализации
        assert I.revenue(100_000, 0, 0, kind=k, section='other') == 0
    assert I.revenue(100_000, 0, 0, section='other') == 100_000              # обычная реализация от раздела не зависит
    with pytest.raises(ValueError):
        I.revenue(100_000, section='nds')


def test_revenue_subsoil_pre_production_239_p1_part2():
    # НК ст. 239 п. 1 ч. 2: доходы ст. 310 п. 1 «не признаются доходом от реализации в части, не превышающей суммы расходов, указанных в пункте 1
    # статьи 305»: реализация до начала добычи 1 000 000, расходы до начала добычи 800 000: 1 000 000 - 800 000 = 200 000; расходы 1 200 000: 0
    assert I.revenue(1_000_000, 0, 0, pre_production_expenses_305=800_000) == 200_000
    assert I.revenue(1_000_000, 0, 0, pre_production_expenses_305=1_200_000) == 0


# --- НК ст. 238 п. 1 пп. 2): distribution_to_participant ---

def test_distribution_event_238_p1_pp2():
    from nk.kpn.non_income import distribution_to_participant as f
    # пп. 2) действует «при распределении имущества: при ликвидации юридического лица или уменьшении уставного капитала; при выкупе юридическим
    # лицом – эмитентом у акционера акций, выпущенных этим эмитентом; при выкупе юридическим лицом у учредителя, участника доли участия»:
    # имущество 1 000 000, оплаченный капитал 800 000: не доход 800 000, превышение 200 000
    assert f(1_000_000, 800_000, None, 'shares') == (800_000, 200_000)
    for ev in ('liquidation', 'capital_reduction', 'buyback'):
        assert f(1_000_000, 800_000, None, 'shares', event=ev) == (800_000, 200_000)
    assert f(1_000_000, 800_000, 800_000, 'stake', event='buyback') == (800_000, 200_000)
    # вне этих событий (имущество при выплате дивидендов без уменьшения капитала; продажа акций третьему лицу; продажа доли другому участнику):
    # пп. 2) не применяется, вся стоимость вне пп. 2)
    assert f(1_000_000, 800_000, None, 'shares', event='other') == (0, 1_000_000)
    assert f(1_000_000, 800_000, 800_000, 'stake', event='other') == (0, 1_000_000)
    with pytest.raises(ValueError):
        f(1_000_000, 800_000, None, 'shares', event='sale')
