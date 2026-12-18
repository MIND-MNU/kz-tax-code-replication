import pytest
from datetime import date
from nk.eaeu import vat as V


def test_lease():
    assert V.is_lease(4, True, 0.2, 0.5) and V.is_lease(4, False, 0.76, 0.5) and V.is_lease(4, False, 0.5, 0.91)
    assert not V.is_lease(3, True, 0.9, 0.95) and not V.is_lease(5, False, 0.75, 0.90) and not V.is_lease(5, True, 0.9, 0.95, terminated_before_3y=True)


def test_payers():
    assert V.is_payer_eaeu_import('legal_resident') and V.is_payer_eaeu_import('individual', True) and not V.is_payer_eaeu_import('individual', False)
    # было: вид вне перечня давал False (не плательщик); по ст. 512 перечень закрыт, опечатка: ValueError (пачка p06)
    with pytest.raises(ValueError):
        V.is_payer_eaeu_import('unknown')


def test_objects():
    assert V.is_taxable_import('goods') and not V.is_taxable_import('goods', exempt_525_p2=True) and not V.is_taxable_import('goods', individual_not_business=True)
    assert not V.is_taxable_import('goods', intra_entity_transfer=True)
    assert not V.is_taxable_import('goods', temporary=True, months_in_kz=12) and V.is_taxable_import('goods', temporary=True, months_in_kz=24.1)
    assert V.is_taxable_import('goods', temporary=True, sold_in_kz=True)
    assert V.is_export_turnover(True) and not V.is_export_turnover(True, temporary_export_returns=True)


def test_place():
    assert V.service_place('immovable', 'KZ', 'RU', 'AM') == 'AM' and V.service_place('b2b_list', 'KZ', 'RU') == 'RU' and V.service_place('other', 'KZ', 'RU') == 'KZ'


def test_dates():
    assert V.import_accept_date(date(2026, 3, 5), date(2026, 3, 1)) == date(2026, 3, 5)
    assert V.import_accept_date(date(2026, 3, 1), date(2026, 3, 9)) == date(2026, 3, 9)
    assert V.import_accept_date(date(2026, 3, 1), None) == date(2026, 3, 1) and V.import_accept_date(None, date(2026, 3, 9)) == date(2026, 3, 9)
    assert V.import_accept_date(None, None, date(2026, 4, 1)) == date(2026, 4, 1)
    with pytest.raises(ValueError):
        V.import_accept_date(None, None)
    assert V.service_turnover_date(date(2026, 5, 31)) == date(2026, 5, 31)
    assert V.service_turnover_date(date(2026, 5, 31), continuous=True, invoice_date=date(2026, 5, 10), first_payment_date=date(2026, 5, 3)) == date(2026, 5, 3)
    assert V.is_continuous_supply(12, True) and not V.is_continuous_supply(11, True) and not V.is_continuous_supply(12, False)
    assert V.export_turnover_date(date(2026, 1, 5)) == date(2026, 1, 5)


def test_base():
    assert V.export_base(100, 80) == 80 and V.export_base(100) == 100
    b = V.import_base(1000, excise=100, minimum_price_value=1500)
    assert b['base'] == 1100 and b['extra_tax_on_min_price_gap'] == pytest.approx(500 * 0.16)
    assert V.import_base(1000)['extra_tax_on_min_price_gap'] == 0 and V.import_base(2000, minimum_price_value=1500)['extra_tax_on_min_price_gap'] == 0


def test_to_tenge():
    assert V.to_tenge(100, 510.5) == 51050.0


def test_export_rate_and_pipeline():
    assert V.export_rate() == 0 and V.export_rate('lease_with_transfer') == 0
    with pytest.raises(ValueError):
        V.export_rate('tolling')
    assert V.pipeline_transport_international({'declaration_copy', 'acts', 'invoices'}, 'export') and not V.pipeline_transport_international({'acts', 'invoices'}, 'export')
    assert V.pipeline_transport_international({'acts', 'invoices'}, 'transit') and not V.pipeline_transport_international({'acts'}, 'transit')


def test_tolling_and_credit():
    assert not V.tolling_deadline_exceeded(24) and V.tolling_deadline_exceeded(24.1)
    assert V.tolling_import_tax(1000, True) == 160 and V.tolling_import_tax(1000, False) == 0
    assert V.tolling_export_tax(500, True) == 80 and V.tolling_export_tax(500, True, exception_473_521=True) == 0 and V.tolling_export_tax(500, False) == 0
    assert V.credit_eaeu_import(100, 80) == 80 and V.credit_eaeu_import(50, 80) == 50
    assert V.credit_eaeu_import(100, 80, lease=True, vat_on_period_lease_base=30) == 30
    assert V.credit_lessor_per_payment(160, 25, 100) == 40


def test_tolling_works_and_export_confirm():
    assert V.tolling_work_rate('other_eaeu', True) == 0 and V.tolling_work_rate('non_eaeu', False) == 0.16 and V.tolling_work_rate('kz', True) == 0.16
    assert V.tolling_work_rate('same_state', True, docs_ok=False) == 0.16
    # Р2-2-39: документы о валютной выручке: А по ст. 166 п. 7, Б буквально по п. 9 (у переработчика бартерных документов нет)
    assert V.tolling_work_rate('other_eaeu', True, currency_proceeds_ok=True) == 0
    assert V.tolling_work_rate('other_eaeu', True, currency_proceeds_ok=False) == 0.16
    assert V.tolling_work_rate('non_eaeu', True, reading='B', currency_proceeds_ok=True) == 0.16
    assert V.tolling_work_rate('non_eaeu', True, reading='B', barter_docs_ok=True) == 0
    assert V.tolling_substitution_allowed(True, True) and not V.tolling_substitution_allowed(True, False)
    assert V.export_zero_rate_effective(True) == 0 and V.export_zero_rate_effective(False) == 0.16 and V.export_zero_rate_effective(False, True) == 0


def test_exemptions_eaeu():
    assert V.is_exempt_in_eaeu('chapter48_service') and not V.is_exempt_in_eaeu('chapter48_service', place_is_kz=False)
    assert V.is_exempt_in_eaeu('intl_comm') and V.is_exempt_in_eaeu('lease_remuneration') and not V.is_exempt_in_eaeu('import_479') and V.is_exempt_in_eaeu('import_479', in_art_479_list=True)
    assert V.sic_exemption_conditions(True, True, True) and not V.sic_exemption_conditions(True, True, False)
    assert V.exemption_misuse_deadline(date(2026, 5, 20)) == date(2026, 5, 20)


def test_import_base_separately_stated():
    assert V.import_base(1000, other_expenses_in_price=200, separately_stated=True)['base'] == 800
    assert V.import_base(1000, other_expenses_in_price=200)['base'] == 1000
    assert V.import_base(1000, excise=100, other_expenses_in_price=200, separately_stated=True)['base'] == 900


def test_b2_40_41():
    assert V.is_exempt_in_eaeu('import_479', art479_item=18) and V.is_exempt_in_eaeu('import_479', art479_item=10)
    assert not V.is_exempt_in_eaeu('import_479', art479_item=3) and not V.is_exempt_in_eaeu('import_479', art479_item=9)
    assert not V.is_exempt_in_eaeu('import_sez_materials') and not V.is_exempt_in_eaeu('import_sez_materials', free_warehouse_or_qyzyljar=True, sic_contract=True)
    assert V.is_exempt_in_eaeu('import_sez_materials', free_warehouse_or_qyzyljar=True, sic_contract=True, assembly_agreement=True)
    assert not V.sic_exemption_conditions(True, True, True, is_legal_entity_with_sic=False)
    assert V.tolling_deadline_exceeded(13, contract_months=12) and not V.tolling_deadline_exceeded(13) and V.tolling_deadline_exceeded(25, 36)
    assert V.tolling_import_tax(10_000_000, True) == 1_600_000


def test_e2_12_13():
    assert not V.is_payer_eaeu_import('branch', branch_is_party=False) and V.is_payer_eaeu_import('branch', branch_is_party=False, branch_is_recipient_by_decision=True)
    assert V.is_payer_eaeu_import('private_practice') and not V.is_payer_eaeu_import('private_practice', business_purpose=False, practice_purpose=False)
    assert V.is_taxable_import('goods', temporary=True, months_in_kz=6, temporary_purpose='repair')
    assert not V.is_taxable_import('goods', temporary=True, months_in_kz=6, temporary_purpose='exhibition')
    assert V.is_taxable_import('vehicle', temporary=True, months_in_kz=6, temporary_purpose='lease', intl_transport_468=True)


def test_e2_17():
    # база периода 1,6 млн, уплачено 1,6 млн текущих и 1,6 млн прошлых: зачёт 3,2 млн
    assert V.credit_eaeu_import(1_600_000, 5_000_000, lease=True, vat_on_period_lease_base=1_600_000, prior_periods_paid=1_600_000) == 3_200_000


def test_e2_14():
    from datetime import date as D
    assert V.import_accept_date(None, D(2026, 3, 1), D(2026, 3, 10), no_accounting_duty=True) == D(2026, 3, 10)
    assert V.import_accept_date(None, D(2026, 3, 1), D(2026, 3, 10), no_accounting_duty=True, carrier_transfer_date=D(2026, 3, 12)) == D(2026, 3, 12)
    assert V.import_accept_date(D(2026, 3, 5), D(2026, 3, 1)) == D(2026, 3, 5)


def test_service_place_section21():
    from nk.eaeu.vat import service_place
    assert service_place('other', 'RU', 'KZ', section21_applies=True) == 'section_21'
    assert service_place('other', 'RU', 'KZ') == 'RU'


def test_repair_imported_docs():
    """Ж2-29: ст. 525 п. 1 пп. 2) часть вторая, документы по п. 3 ст. 515."""
    assert V.is_exempt_in_eaeu('repair_imported') and not V.is_exempt_in_eaeu('repair_imported', docs_ok=False)
    assert V.repair_vat(5_000_000) == 0 and abs(V.repair_vat(5_000_000, docs_ok=False) - 800_000) < 1e-6


def test_import_gap_reading_h3_2_42():
    """Р3.2-13 (Н3.2-42): ст. 518 п. 2 ч. 7 (налог 16% с разницы) против буквы ч. 8 (сумма разницы): 200 000 -> 32 000 и 200 000."""
    a = V.import_base(1_000_000, minimum_price_value=1_200_000)
    b = V.import_base(1_000_000, minimum_price_value=1_200_000, gap_reading='B')
    assert a['extra_tax_on_min_price_gap'] == 32_000 and b['extra_tax_on_min_price_gap'] == 200_000
    assert b['extra_tax_on_min_price_gap'] / a['extra_tax_on_min_price_gap'] == 6.25
    assert V.import_base(1_200_000, minimum_price_value=1_200_000, gap_reading='B')['extra_tax_on_min_price_gap'] == 0
    with pytest.raises(ValueError):
        V.import_base(1, minimum_price_value=2, gap_reading='C')
