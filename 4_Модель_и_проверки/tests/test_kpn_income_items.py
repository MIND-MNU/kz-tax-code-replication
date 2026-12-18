import pytest
from nk.kpn import income_items as I


def test_revenue_and_doubtful():
    assert I.revenue(1160, 160) == 1000
    assert I.doubtful_income(1000, 2.99) == 0
    assert I.doubtful_income(1000, 3, loan_principal=400, vat=0) == 600
    assert I.doubtful_income(1160, 3, vat=160) == 1000


def test_writeoff():
    assert I.writeoff_income(1160, vat=160, limitation_expired=True) == 1000
    assert I.writeoff_income(1000, unclaimed_at_liquidation=True, to_be_satisfied=300) == 700
    assert I.writeoff_income(1000) == 0


def test_claim_assignment():
    assert I.claim_assignment_income('buyer', 70, 100) == 30
    assert I.claim_assignment_income('seller', 120, 100) == 20
    assert I.claim_assignment_income('seller', 80, 100) == 0
    with pytest.raises(ValueError):
        I.claim_assignment_income('x', 1, 1)


def test_fixed_assets():
    assert I.fixed_assets_group1([(100, 60, 10), (50, 20, 0)]) == (60, 0)
    assert I.fixed_assets_group1([(100, 60, 10), (10, 80, 0)]) == (0, 40)
    assert I.fixed_assets_group(500, 300, 100, 50) == 50
    assert I.fixed_assets_group(100, 300, 0, 0) == 0


def test_business_sale():
    assert I.business_sale_result(1000, 800, 100) == (300, 0)
    assert I.business_sale_result(500, 800, 100) == (0, 200)


def test_small_items():
    assert I.compensation_income(7) == 7 and I.free_property_income(10, 12) == 12 and I.free_property_income(10) == 10
    assert I.inventory_method_change_income(-5) == 0 and I.landfill_fund_misuse_income(9) == 9
    assert I.penalty_income(5) == 5


def test_a60_penalty_doubtful_start():
    from datetime import date
    assert I.penalty_income(100, wrongly_withheld_refunded_not_deducted=50) == 100
    assert I.penalty_income(100, wrongly_withheld_refunded_deducted=50) == 150
    assert I.doubtful_start('loan', date(2024, 3, 31)) == date(2024, 4, 1)
    assert I.doubtful_start('wages', date(2024, 3, 31), accrual_date=date(2024, 3, 1)) == date(2024, 3, 1)
    assert I.doubtful_start('other', None, delivery_date=date(2024, 5, 5)) == date(2024, 5, 5)
    assert I.doubtful_income(500_000, 3, loan_interest_not_deducted=500_000) == 0


def test_a63_writeoff_compensation_free():
    assert I.writeoff_income(1_000_000, limitation_expired=True, doubtful=True) == 0
    assert I.writeoff_income(1_000_000, creditor_released=True, transferred_with_enterprise=True) == 0
    # было: без подпункта 0 для любого вида; по норме условие о вычете только в пп. 1), 4)-6), исключение страховых выплат только в пп. 3)
    # (ст. 245 п. 1): без подпункта ValueError, с подпунктом по его тексту
    assert I.compensation_income(100, deducted_before=False, subitem=6) == 0
    assert I.compensation_income(100, insurance_for_fixed_assets=True, subitem=3) == 0
    assert I.free_property_income(1_000_000, 800_000, document_value_with_vat=1_160_000) == 1_160_000


def test_k1_4_compensation_income_subitems_245():
    """К-1.4. НК ст. 245 п. 1 (sources/nk/st_0245.txt, строки 3-8): «1) суммы возмещения требований, в том числе путем переуступки прав, ранее
    признанных сомнительными и отнесенных на вычеты; 2) суммы, полученные из средств государственного бюджета, на покрытие затрат (расходов);
    3) суммы компенсации ущерба, выплаченные страхователю, застрахованному, выгодоприобретателю по договору страхования (перестрахования) или лицом,
    нанесшим ущерб, за исключением страховых выплат при утрате, порче застрахованных фиксированных активов; 4) сумма страховых премий, подлежащих
    возврату или возвращенных страхователю ... и ранее отнесенных на вычеты страхователем; 5) сумма возмещения физическим лицом расходов на его
    обучение налогоплательщику, который в предыдущих налоговых периодах произвел на сумму таких расходов уменьшение налогооблагаемого дохода;
    6) другие компенсации, полученные для возмещения затрат, которые ранее были отнесены на вычеты.» Государственный текст (sources/nk2025_kaz.txt,
    строка 4278): «2) шығындарды (шығыстарды) жабуға мемлекеттік бюджет қаражатынан алынған сомалар» (условия о вычете нет, как и в русском).
    Пример: 1 000 000 из бюджета на покрытие затрат, затраты на вычеты не относились: доход 1 000 000 (КПН 20%: 200 000). До правки подпункт назвать
    было нельзя, и compensation_income(1 000 000, deducted_before=False) давала 0 для любого вида компенсации."""
    f = I.compensation_income
    assert f(1_000_000, deducted_before=False, subitem=2) == 1_000_000
    assert f(1_000_000, deducted_before=False, subitem=3) == 1_000_000
    assert f(1_000_000, insurance_for_fixed_assets=True, subitem=3) == 0                      # исключение только в пп. 3)
    for sub in (1, 4, 5, 6):
        assert f(1_000_000, deducted_before=False, subitem=sub) == 0
        assert f(1_000_000, deducted_before=True, subitem=sub) == 1_000_000
    # было: f(1 000 000, insurance_for_fixed_assets=True, subitem=1, 2, 4, 5, 6) == 1 000 000 (признак страховой выплаты молча не учитывался);
    # по норме страховая выплата в возмещение ущерба это пп. 3) (ст. 245 п. 1 пп. 3)): с другим подпунктом противоречивый вход, ValueError (I11b)
    import pytest
    for sub in (1, 2, 4, 5, 6):
        with pytest.raises(ValueError):
            f(1_000_000, insurance_for_fixed_assets=True, subitem=sub)
    # без подпункта: было f(1 000 000, deducted_before=False) == 0 и f(1 000 000, insurance_for_fixed_assets=True) == 0 для любого вида; по норме
    # исход зависит от подпункта (пп. 2), 3) без условия о вычете, ст. 245 п. 1): ValueError; при умолчаниях вся сумма, как было
    import pytest
    assert f(1_000_000) == 1_000_000
    with pytest.raises(ValueError):
        f(1_000_000, deducted_before=False)
    # было: ValueError и для insurance_for_fixed_assets=True без подпункта; по норме это пп. 3) с исключением: 0 (ст. 245 п. 1 пп. 3), I11b)
    assert f(1_000_000, insurance_for_fixed_assets=True) == 0
    with pytest.raises(ValueError):
        f(1.0, subitem=7)


def test_k1_5_writeoff_liquidation_vat_fork_242():
    """К-1.5, развилка Р3.9-К242. НК ст. 242 п. 1 пп. 2) ч. 1 (sources/nk/st_0242.txt, строка 4): «размер не востребованного кредитором обязательства
    на дату представления ликвидационной налоговой отчетности при ликвидации налогоплательщика, если иное не предусмотрено настоящим подпунктом.»
    Ч. 2 пп. 2) (строки 5-6): «В случае, когда при ликвидации налогоплательщика в соответствии с настоящим Кодексом предусмотрены проведение
    ликвидационной налоговой проверки или выдача заключения по результатам камерального контроля, размер такого обязательства определяется как: сумма
    обязательств (за исключением суммы налога на добавленную стоимость), подлежавшая выплате в соответствии с первичными документами налогоплательщика».
    П. 2 (строки 13-16): «Сумма дохода от списания обязательств равна сумме обязательств (за исключением суммы налога на добавленную стоимость),
    подлежавших выплате в соответствии с первичными документами налогоплательщика: 1) на день прекращения требования – в случае прекращения требования;
    2) на день истечения срока исковой давности ...; 3) на день вступления в законную силу судебного акта ...».
    Пример: обязательство 1 160 000 с НДС 160 000 не востребовано при ликвидации без проверки и без камерального контроля: вариант А (по умолчанию,
    общее правило п. 2) 1 000 000, вариант Б (буквально ч. 1 пп. 2)) 1 160 000; КПН 20%: 200 000 и 232 000, разница 32 000."""
    f = I.writeoff_income
    kw = dict(vat=160_000, unclaimed_at_liquidation=True, liquidation_check=False)
    assert f(1_160_000, **kw) == 1_000_000 == f(1_160_000, reading_242='A', **kw)
    assert f(1_160_000, reading_242='B', **kw) == 1_160_000
    assert round((f(1_160_000, reading_242='B', **kw) - f(1_160_000, **kw)) * 0.20) == 32_000
    # ликвидация с проверкой (ч. 2 пп. 2)): слова об исключении НДС есть в тексте, варианты совпадают; вычитается удовлетворяемое до конца проверки
    for r in ('A', 'B'):
        assert f(1_160_000, vat=160_000, unclaimed_at_liquidation=True, to_be_satisfied=300_000, reading_242=r) == 700_000
        assert f(1_160_000, vat=160_000, limitation_expired=True, reading_242=r) == 1_000_000            # п. 2 пп. 2): без НДС в обоих вариантах
        assert f(1_160_000, limitation_expired=True, reading_242=r, **kw) == 1_000_000                   # есть основание из перечня п. 2
        assert f(1_160_000, doubtful=True, reading_242=r, **kw) == 0
        assert f(1_160_000, to_be_satisfied=300_000, reading_242=r, **kw) == f(1_160_000, reading_242=r, **kw)   # ч. 1: вычитания нет
    assert f(1000, unclaimed_at_liquidation=True, to_be_satisfied=300) == 700                             # умолчание прежнее
    import pytest
    with pytest.raises(ValueError):
        f(1.0, reading_242='C')
