"""Правки ядра, пачка p07: nk/ecom/foreign_vat.py, nk/gambling/tax.py (записи в docs/v5/yadro/p07.md)."""
import pytest

from nk.gambling import tax as G
from nk.ecom import foreign_vat as FV

M = 4325


# --- nk/gambling/tax.py::quarter_tax ---

def test_quarter_tax_same_month_switch_guard():
    # НК ст. 609 п. 2: ввод 10 числа (полная ставка), выбытие 20 числа (полная ставка) одного месяца, вариант А: 60 МРП × 4 325 = 259 500
    assert G.quarter_tax('slot_machine', 3, (1, 10), (1, 20), M, 'overlap') == 259_500
    # вариант Б (Р3.9-A95): две ставки 519 000
    assert G.quarter_tax('slot_machine', 3, (1, 10), (1, 20), M, 'sum') == 519_000
    # опечатка в переключателе: было 519 000 (молча вариант Б), по норме ошибка
    with pytest.raises(ValueError):
        G.quarter_tax('slot_machine', 3, (1, 10), (1, 20), M, 'summa')
    with pytest.raises(ValueError):
        G.quarter_tax('slot_machine', 3, None, None, M, 'summa')


def test_quarter_tax_months_full_within_quarter():
    # НК ст. 608: налоговый период квартал; ст. 609 п. 1: 60 МРП × 4 325 × 3 = 778 500
    assert G.quarter_tax('slot_machine', 3, None, None, M, 'overlap') == 778_500
    assert G.quarter_tax('slot_machine', 2, None, None, M, 'overlap') == 519_000
    assert G.quarter_tax('slot_machine', 0) == 0
    # было 1 038 000 (четыре месячные ставки за квартал), по норме полных месяцев не больше трёх
    for bad in (4, -1):
        with pytest.raises(ValueError):
            G.quarter_tax('slot_machine', bad, None, None, M, 'overlap')


# --- nk/ecom/foreign_vat.py::kz_buyer ---

def test_kz_buyer_intro_conditions():
    # НК ст. 826 п. 2 (st_0826 строка 4): «Плательщик ... исчисляет ... при осуществлении электронной торговли товарами, оказании услуг в электронной форме
    # физическим лицам»: место жительства РК даёт True при выполненных трёх условиях вводной части
    assert FV.kz_buyer(True, False, False, False, False, 'A') is True
    assert FV.kz_buyer(True, False, False, False, False, 'A', buyer_individual=True, electronic_form=True, payer=True) is True
    # покупатель юрлицо, услуга не в электронной форме, продавец не плательщик по п. 1: было True, по норме False
    assert FV.kz_buyer(True, False, False, False, False, 'A', buyer_individual=False) is False
    assert FV.kz_buyer(True, False, False, False, False, 'A', electronic_form=False) is False
    assert FV.kz_buyer(True, False, False, False, False, 'A', payer=False) is False
    assert FV.kz_buyer(True, False, False, False, False, 'A', payer=FV.payer_status(True, True)) is False
    # сохранение: развилка Р3.9-175, вариант Б для товаров только место жительства
    assert FV.kz_buyer(False, True, False, False, True, 'B') is False and FV.kz_buyer(False, True, False, False, True, 'A') is True
    with pytest.raises(ValueError):
        FV.kz_buyer(True, reading='C')


# --- nk/ecom/foreign_vat.py::vat_excluded ---

def test_vat_excluded_pp1_conditions():
    # НК ст. 826 п. 4 пп. 1): часть сверх нормы, по которой пошлины, налоги уплачены в РК в виде совокупного таможенного платежа и не подлежат возврату:
    # 1 000 000 - 300 000 = 700 000
    assert FV.vat_excluded(1_000_000, 300_000, False) == 700_000
    # уплачено в другом государстве ЕАЭС, не совокупным платежом, подлежит возврату: было 700 000, по норме облагается вся стоимость 1 000 000
    assert FV.vat_excluded(1_000_000, 300_000, False, customs_paid_in_kz=False) == 1_000_000
    assert FV.vat_excluded(1_000_000, 300_000, False, customs_as_cumulative_payment=False) == 1_000_000
    assert FV.vat_excluded(1_000_000, 300_000, False, customs_refundable=True) == 1_000_000
    # сохранение
    assert FV.vat_excluded(1000) == 1000 and FV.vat_excluded(1000, 2000) == 0


def test_vat_excluded_pp2_conditions():
    # НК ст. 826 п. 4 пп. 2): облагаемый импорт по ст. 509, НДС уплачен и не подлежит возврату: база 0
    assert FV.vat_excluded(1_000_000, 0.0, True) == 0
    # налог подлежит возврату: было 0, по норме 1 000 000
    assert FV.vat_excluded(1_000_000, 0.0, True, import_vat_refundable=True) == 1_000_000
    # ст. 509 п. 1: ввоз не подпадает под метод зачёта (иностранная компания ст. 102, товар вне перечня): 1 000 000
    assert FV.vat_excluded(1_000_000, 0.0, True, art509_payer_and_goods=False) == 1_000_000
    # ст. 509 п. 4: ввоз «без фактической уплаты» считается неуплатой: 1 000 000
    assert FV.vat_excluded(1_000_000, 0.0, True, offset_counts_as_paid=False) == 1_000_000
    # Н3.2-31: импорт по ст. 518 (глава 52): по смыслу (Б) 0, по букве (А) 1 000 000; НДС 16% (ст. 827 п. 1): 0 и 160 000
    assert FV.vat_excluded(1_000_000, 0.0, True, taxable_import_article='518') == 0
    assert FV.vat_excluded(1_000_000, 0.0, True, taxable_import_article='518', pp2_reading='A') == 1_000_000
    assert FV.vat_amount(FV.vat_excluded(1_000_000, 0.0, True, taxable_import_article='518', pp2_reading='A')) == 160_000
    # пп. 2) не применилось, пп. 1) применяется: 1 000 000 - 300 000 = 700 000
    assert FV.vat_excluded(1_000_000, 300_000, True, import_vat_refundable=True) == 700_000
    with pytest.raises(ValueError):
        FV.vat_excluded(1_000_000, 0.0, True, taxable_import_article='0509')
    with pytest.raises(ValueError):
        FV.vat_excluded(1_000_000, 0.0, True, pp2_reading='b')
