"""Правки ядра по перепроверке, пачка p27: nk/nds/turnover.py (ст. 453, 454), nk/nds/turnover_size.py (ст. 462 п. 7, 9, 10)."""
import pytest

from nk.nds import turnover as T
from nk.nds import turnover_size as S


# --- nonresident_purchase_turnover: НК ст. 454 п. 3, ст. 17 п. 1 ---

def test_454_p3_pp2_customs_vat_paid():
    """НК ст. 454 п. 3 пп. 2) (sources/nk/st_0454.txt, строка 6): стоимость в таможенной стоимости, «по которой налог на добавленную стоимость
    на ввозимые товары уплачен в бюджет ... и не подлежит возврату»: оборота нет (0); НДС не уплачен (или возвращается): исключения нет, 1 000 000."""
    f = T.nonresident_purchase_turnover
    assert f(1_000_000, in_customs_value=True) == 0
    assert f(1_000_000, in_customs_value=True, customs_vat_paid_not_refundable=True) == 0
    assert f(1_000_000, in_customs_value=True, customs_vat_paid_not_refundable=False) == 1_000_000


def test_454_p3_pp4_eaeu_import_vat_paid():
    """НК ст. 454 п. 3 пп. 4) (строка 10): облагаемый импорт из ЕАЭС, НДС по которому уплачен и не подлежит возврату: 0; иначе 1 000 000."""
    f = T.nonresident_purchase_turnover
    assert f(1_000_000, in_taxable_import=True) == 0
    assert f(1_000_000, in_taxable_import=True, import_vat_paid_not_refundable=False) == 1_000_000


def test_454_p3_pp6_vat_shown_in_document():
    """НК ст. 454 п. 3 пп. 6) ч. 2 (строка 13): подтверждение включения НДС иностранной компанией: «выделенная сумма налога в акте ... или ином
    документе». Выделена: 0; не выделена: включение не подтверждено, оборот 1 000 000."""
    f = T.nonresident_purchase_turnover
    assert f(1_000_000, vat_included_by_foreign_company=True) == 0
    assert f(1_000_000, vat_included_by_foreign_company=True, vat_shown_in_document=False) == 1_000_000


def test_454_p3_pp3_priority_ict_purpose():
    """НК ст. 454 п. 3 пп. 3) (строка 9): лицу ст. 17 «при условии приобретения таких работ, услуг для осуществления видов деятельности, включенных
    в перечень приоритетных видов деятельности» ИКТ. Для приоритетной деятельности: 0; не для неё: 1 000 000."""
    f = T.nonresident_purchase_turnover
    assert f(1_000_000, exempt_legal_art17=True) == 0
    assert f(1_000_000, exempt_legal_art17=True, for_priority_ict_activity=False) == 1_000_000
    assert f(1_000_000, exempt_legal_art17=True, year=2029) == 1_000_000            # пп. 3) до 01.01.2029 (ст. 848 п. 2 пп. 3)), сохранение


def test_454_p3_pp3_art17_status():
    """НК ст. 17 п. 1 пп. 1)-3) (sources/nk/st_0017.txt, строки 3-5): участник «Астана Хаб» одновременно: зарегистрирован в фонде; доходы от
    приоритетных видов не менее 90% СГД; товары собственного производства. СГД 100 000 000: доход от приоритетных видов 90 000 000 (90%): участник, 0;
    89 000 000 (89%): не участник, 1 000 000; не зарегистрирован: 1 000 000; товары не собственного производства: 1 000 000."""
    f = T.nonresident_purchase_turnover
    ok = dict(registered_in_fund=True, total_income=100_000_000, priority_ict_income=90_000_000, own_production_goods=True)
    assert f(1_000_000, exempt_legal_art17=True, art17_facts=ok) == 0
    assert f(1_000_000, exempt_legal_art17=True, art17_facts=dict(ok, priority_ict_income=89_000_000)) == 1_000_000
    assert f(1_000_000, exempt_legal_art17=True, art17_facts=dict(ok, registered_in_fund=False)) == 1_000_000
    assert f(1_000_000, exempt_legal_art17=True, art17_facts=dict(ok, own_production_goods=False)) == 1_000_000
    assert f(1_000_000, exempt_legal_art17=False, art17_facts=ok) == 1_000_000       # флаг лица ст. 17 не поднят: исключения нет


def test_454_preserved():
    """Сохранение: ст. 454 п. 1: стоимость 1 000 000 при месте реализации РК; не РК: 0; ст. 474: 0."""
    f = T.nonresident_purchase_turnover
    assert f(1_000_000) == 1_000_000 and f(1_000_000, place_in_kz=False) == 0 and f(1_000_000, excluded_474=True) == 0
    assert f(1_000_000, nonresident_branch_turnover=True) == 0


# --- is_not_sale_453: НК ст. 453 (sources/nk/st_0453.txt) ---

def test_453_pp2_limit_required():
    """НК ст. 453 пп. 2) (строки 4-7): у всех трёх случаев предел («в пределах размера оплаченного уставного капитала ...», «в пределах стоимости
    имущества, переданного адвокатом»). 5 000 000 при пределе 1 000 000: оборот (False); 1 000 000 при том же пределе: не оборот;
    без предела норма ответа не даёт: ValueError."""
    f = T.is_not_sale_453
    assert f('distribution_to_participant', amount=5_000_000, charter_capital_limit=1_000_000) is False
    assert f('distribution_to_participant', amount=1_000_000, charter_capital_limit=1_000_000) is True
    with pytest.raises(ValueError):
        f('distribution_to_participant', amount=5_000_000, charter_capital_limit=None)
    with pytest.raises(ValueError):
        f('distribution_to_participant', amount=5_000_000)


def test_453_pp2_basis():
    """НК ст. 453 пп. 2): основания: ликвидация, уменьшение уставного капитала, выкуп доли участия, выход адвоката. 500 000 в пределе 1 000 000
    при ликвидации: не оборот (True); распределение вне этих оснований (дивиденды имуществом): оборот (False); неизвестное основание: ValueError."""
    f = T.is_not_sale_453
    for basis in (None, 'liquidation', 'capital_reduction', 'stake_buyback', 'advocate_exit'):
        assert f('distribution_to_participant', amount=500_000, charter_capital_limit=1_000_000, distribution_basis=basis) is True
    assert f('distribution_to_participant', amount=500_000, charter_capital_limit=1_000_000, distribution_basis='other') is False
    with pytest.raises(ValueError):
        f('distribution_to_participant', amount=500_000, charter_capital_limit=1_000_000, distribution_basis='dividends')


def test_453_pp3_unit_reading():
    """НК ст. 453 пп. 3) (строка 8): «стоимость единицы такого товара не превышает 5-кратный размер» МРП: 5 x 4 325 = 21 625.
    Набор из двух чашек по 15 000: чтение А (единица предмет): 15 000 <= 21 625, не оборот; чтение Б (единица набор): 30 000 > 21 625, оборот."""
    f = T.is_not_sale_453
    assert f('ad_goods_gift', unit_value=15_000, mrp=4325) is True
    assert f('ad_goods_gift', unit_value=15_000, mrp=4325, ad_unit_reading='A', items_in_set=2) is True
    assert f('ad_goods_gift', unit_value=15_000, mrp=4325, ad_unit_reading='B', items_in_set=2) is False
    assert f('ad_goods_gift', unit_value=21_625) is True and f('ad_goods_gift', unit_value=21_626) is False   # сохранение границы
    with pytest.raises(ValueError):
        f('ad_goods_gift', unit_value=15_000, ad_unit_reading='C')


def test_453_pp5_container_price_excluded():
    """НК ст. 453 пп. 5) (строка 10): «Возвратной тарой является тара, стоимость которой не включается в стоимость реализации отпускаемой в ней
    продукции». Месяц после отгрузки: стоимость вне цены: не оборот; в цене: не возвратная тара, оборот. 7 месяцев: оборот (ст. 462 п. 14)."""
    f = T.is_not_sale_453
    assert f('returnable_container', container_months=1) is True
    assert f('returnable_container', container_months=1, container_price_excluded=False) is False
    assert f('returnable_container', container_months=7) is False


@pytest.mark.parametrize('kind, kw', [
    ('return_to_vat_payer', {'buyer_vat_payer': False}),                         # пп. 6) «являющимся плательщиком налога на добавленную стоимость»
    ('sez_free_zone_goods', {'sez_borders_match_customs_border': False}),       # пп. 7) «пределы которой полностью или частично совпадают»
    ('temporary_export', {'temporary_export_procedure': False}),                # пп. 8) «оформлен в таможенной процедуре временного вывоза»
    ('temporary_export', {'reimport_by_contract': False}),                      # пп. 8) «подлежащего обратному ввозу»
    ('subsoil_property_to_state', {'per_subsoil_contract': False}),             # пп. 9) «в соответствии с условиями заключенного контракта»
    ('personal_property_of_ip', {'not_used_in_business': False}),               # пп. 13) ч. 2 «не используется ... в целях предпринимательской»
    ('from_trustee', {'trust_basis_terminated': False}),                        # пп. 15) «при прекращении действия основания»
    ('minerals_in_kind_service', {'fee_is_expense_reimbursement': False}),      # пп. 21) «выраженное в возмещении расходов»
    ('budget_target_contribution', {'free_target_contribution': False}),        # пп. 22) «на безвозмездной основе ... целевого вклада»
    ('budget_subsidy', {'subsidy_for_losses_or_expenses': False}),              # пп. 24) «по убыткам ... и (или) расходам»
    ('bailiff_account', {'bailiff_custody_account': False}),                    # пп. 25) «предназначенный для хранения взысканных сумм»
    ('rail_infrastructure_free', {'rail_free_of_charge': False}),               # пп. 27) «на безвозмездной основе»
    ('gift_to_state_body', {'recipient_state_institution': False}),             # пп. 28) «государственному учреждению»
    ('oda_operator', {'oda_project_free': False}),                              # пп. 29) «на безвозмездной основе в рамках проекта»
    ('advocate_office_legal_aid', {'for_advocates_account': False}),            # пп. 31) «за счет и в интересах адвокатов»
    ('foreign_branch_sales', {'branch_sale_place_in_kz': True}),                # пп. 32) «местом реализации которых не признается Республика Казахстан»
    ('foreign_branch_sales', {'seller_resident': False}),                       # пп. 32) «для юридического лица, являющегося резидентом»
])
def test_453_conditions(kind, kw):
    """НК ст. 453 (sources/nk/st_0453.txt): условие подпункта выполнено (умолчание): не оборот (True); не выполнено: оборот (False)."""
    assert T.is_not_sale_453(kind) is True
    assert T.is_not_sale_453(kind, **kw) is False


def test_453_preserved():
    """Сохранение: пп. 1), 10), 33) без условий: не оборот; пп. 4) переработка вне ЕАЭС без процедуры: оборот; неизвестный вид: ValueError."""
    f = T.is_not_sale_453
    assert f('contribution_to_charter') and f('issue_of_securities') and f('loan_principal_and_fx')
    assert f('tolling_shipment', exported_in_tolling_procedure=False) is False
    with pytest.raises(ValueError):
        f('нет такого')


# --- commission_size: НК ст. 462 п. 7 пп. 3), п. 9, п. 10 (sources/nk/st_0462.txt) ---

def test_462_p10_forwarder_both_sums():
    """НК ст. 462 п. 10 (строки 41-43): экспедитор «в размере следующих сумм»: вознаграждение + услуги нерезидента = 1 000 000 + 10 000 000 =
    11 000 000 при любом чтении п. 9 (развилка Р3.9-462-1 относится только к комиссионеру). Комиссионер в чтении Б: 1 000 000."""
    f = S.commission_size
    assert f(1_000_000, 10_000_000, 'B') == 1_000_000
    for r in ('A', 'B', 'C'):
        assert f(1_000_000, 10_000_000, r, contract='forwarding') == 11_000_000


def test_462_p7_pp3_agent_fee_only():
    """НК ст. 462 п. 7 пп. 3) (строка 34): поверенный: «в размере вознаграждения без включения в него налога на добавленную стоимость,
    предусмотренного ... договором поручения»: 1 000 000; второго слагаемого нет. Комиссионер в чтении А: 11 000 000."""
    f = S.commission_size
    assert f(1_000_000, 10_000_000, 'A') == 11_000_000
    assert f(1_000_000, 10_000_000, 'A', contract='agency') == 1_000_000
    with pytest.raises(ValueError):
        f(1_000_000, 10_000_000, 'A', contract='forwarder')
