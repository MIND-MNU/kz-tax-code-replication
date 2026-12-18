import pytest
from pathlib import Path
from datetime import date
from nk.excise import tax as X

ROOT = Path(__file__).resolve().parent.parent
M = 4325


def test_rates_match_source_text():
    src = ' '.join((ROOT / 'sources/nk/st_0537.txt').read_text(encoding='utf-8').replace('\xa0', ' ').split())
    for row in (14, 15, 16, 18, 19, 27):
        for y, v in X.RATES[row][0].items():
            assert (f'{v:,}'.replace(',', ' ') in src) or (str(v) in src), (row, y, v)
    for v in (600, 2550, 2805, 187, 825):
        assert str(v).replace('2550', '2 550').replace('2805', '2 805') in src


def test_year_steps():
    assert X.rate(14, 2026) == 18051 and X.rate(14, 2027) == 21163 and X.rate(14, 2030) == 25607 and X.rate(14, 2035) == 25607
    assert X.rate(27, 2026) == 100 and X.rate(27, 2029) == 200 and X.rate(19, 2028) == 11430
    assert X.rate(8) == 2805 and X.rate(9) == 38 and X.rate(12) == 99


def test_amounts():
    assert X.excise_amount(14, 2000, 2026) == pytest.approx(2 * 18051)
    assert X.excise_amount(8, 100, abv_share=0.4) == pytest.approx(2805 * 40)
    assert X.excise_amount(12, 1000) == 99_000 and X.excise_amount(13, 1000) == 0 and X.excise_amount(18, 2.5) == pytest.approx(2.5 * 15863)
    with pytest.raises(ValueError):
        X.excise_amount(8, 100)


def test_vehicle_cliff():
    assert X.vehicle_excise(3000) == 0 and X.vehicle_excise(3001) == 300_100
    assert X.vehicle_excise(3001, whole_volume=False) == 100
    assert X.is_excise_good('vehicles_engine', engine_cc=3001) and not X.is_excise_good('vehicles_engine', engine_cc=3000)
    assert not X.is_excise_good('vehicles_engine', engine_cc=4000, disabled_adapted=True)


def test_luxury_threshold():
    assert X.luxury_excise(18_000 * M - 1) == 0 and X.luxury_excise(18_000 * M) == pytest.approx(0.1 * 18_000 * M)
    assert X.luxury_excise(24_000 * M, 'vessel') == pytest.approx(0.1 * 24_000 * M) and X.luxury_excise(24_000 * M - 1, 'vessel') == 0
    assert X.is_excise_good('car_luxury', purchase_value=18_000 * M) and not X.is_excise_good('car_luxury', purchase_value=18_000 * M - 1)


def test_import_adv():
    assert X.import_alcohol_cigar_adv('alcohol', 500_000) == 0 and X.import_alcohol_cigar_adv('alcohol', 500_001) == pytest.approx(50_000.1)
    assert X.import_alcohol_cigar_adv('cigar', 10_001, personal_use=True) == 0 and X.import_alcohol_cigar_adv('cigar', 10_001) == pytest.approx(1000.1)


def test_alcohol_burden_inconsistency():
    d = X.beer_wine_vs_spirits_per_pure_alcohol_litre()
    assert d['spirits'] == 2805 and d['wine'] == pytest.approx(38 / 0.12) and d['beer'] == pytest.approx(1980)
    assert d['spirits'] / d['wine'] > 8


def test_deduction():
    assert X.deduction(100, 60) == 40 and X.deduction(100, 150) == 0
    assert X.deduction(100, 60, raw_kind='spirit') == 100 and X.deduction(100, 60, raw_kind='crude_oil') == 100
    # было: X.deduction(100, 0, imported_excise_row21=300) == 0 (вычет обрезался); по норме ст. 548 п. 10 предела нет (вариант А p08: -200),
    # прежний предел остался вариантом row21_reading='B'
    assert X.deduction(1000, 0, imported_excise_row21=300) == 700 and X.deduction(100, 0, imported_excise_row21=300) == -200
    assert X.deduction(100, 0, imported_excise_row21=300, row21_reading='B') == 0
    assert X.export_correction_base(100, 120) == -20 and X.export_correction_base(100, 120, abv_over_15=True) == 100


def test_payers_and_exemptions():
    # было: not X.is_payer('trade') (вид вне перечня молча False); p08: иная деятельность 'other', вид вне перечня ValueError (ст. 535)
    assert X.is_payer('produce') and X.is_payer('fuel_retail') and not X.is_payer('other') and not X.is_payer('confiscated', state_body_selling_confiscated=True)
    assert X.is_payer('import', individual=True, business_import_from_eaeu=True) and X.is_payer('import', individual=True) and not X.is_payer('import', individual=True, within_duty_free_norms=True)
    assert X.operation_exempt('export_confirmed') and not X.operation_exempt('retail')
    assert X.import_exempt('individual_import', True) and not X.import_exempt('individual_import', False) and X.import_exempt('diplomatic')


def test_spoilage_and_ident():
    assert X.spoilage_excise(100, False, False) == 100 and X.spoilage_excise(100, True, False) == 0 and X.spoilage_excise(100, False, True) == 0
    assert X.identification_loss_excise(50, False, False) == 50 and X.identification_loss_excise(50, True, True) == 0


def test_deadlines():
    assert X.payment_deadline('monthly', date(2026, 3, 10)) == date(2026, 4, 20) and X.payment_deadline('monthly', date(2026, 12, 31)) == date(2027, 1, 20)
    assert X.payment_deadline('tolling', date(2026, 3, 10)) == date(2026, 3, 10)
    assert X.declaration_deadline(date(2026, 11, 30)) == date(2027, 1, 15) and X.declaration_deadline(date(2026, 3, 31)) == date(2026, 5, 15)
    assert X.individual_declaration_deadline(date(2026, 12, 3)) == date(2027, 1, 15)


def test_operation_date_and_rate_year():
    d = X.operation_date('shipment', shipment=date(2026, 12, 31))
    assert X.rate(14, d.year) == 18051
    d2 = X.operation_date('import_eaeu', accepted_for_accounting=date(2027, 1, 1))
    assert X.rate(14, d2.year) == 21163 and X.operation_date('luxury_purchase', registered=date(2026, 5, 5)) == date(2026, 5, 5)
    with pytest.raises(ValueError):
        X.operation_date('moved')


def test_export_confirmation():
    assert X.export_excise(100, True)['due'] == 0
    r = X.export_excise(100, False)
    assert r['due'] == 100 and r['penalty_applies'] and r['refundable'] == 0
    assert X.export_excise(100, False, confirmed_late=True)['refundable'] == 100


def test_export_deadline_fuel_misuse():
    assert X.export_confirmation_deadline(date(2026, 1, 1)) == date(2026, 6, 30)
    assert X.fuel_sale_sphere('producer', True) == 'wholesale' and X.fuel_sale_sphere('producer', False, buyer_is_individual=True) == 'retail'
    assert X.fuel_sale_sphere('other', True) == 'none' and X.fuel_sale_sphere('importer_registered', True, to_own_branch_for_resale=True) == 'wholesale'
    assert X.misuse_recalc(100, 600, 75) == 52500 and X.misuse_recalc(100, 600, 700) == 0
    assert X.excise_place('fuel') == 'objects'


def test_marked_import_deadline_and_rate_date():
    assert X.payment_deadline('marked_import', date(2027, 1, 14)) == date(2027, 1, 14)
    # было: operation_date(..., marked=True) давала дату ввоза как дату операции; по норме дата операции по ст. 539 п. 7 - дата принятия на учёт,
    # ст. 553 п. 2 ч. 2 меняет только ставку (дата для ставки: for_rate=True), p08
    assert X.operation_date('import_eaeu', accepted_for_accounting=date(2027, 1, 5), imported=date(2026, 12, 28), marked=True) == date(2027, 1, 5)
    d = X.operation_date('import_eaeu', accepted_for_accounting=date(2027, 1, 5), imported=date(2026, 12, 28), marked=True, for_rate=True)
    assert d == date(2026, 12, 28) and X.rate(14, d.year) != X.rate(14, 2027)
    assert X.operation_date('import_eaeu', accepted_for_accounting=date(2027, 1, 5), imported=date(2026, 12, 28)) == date(2027, 1, 5)


def test_is_payer_assembly_and_bus():
    assert X.is_payer('assembly', assembly_agreement=True) and not X.is_payer('assembly', assembly_agreement=True, assembly_reading='B')
    assert not X.is_payer('produce', assembly_agreement=True, assembly_reading='B') and X.is_payer('import', assembly_agreement=True, assembly_reading='B')
    assert not X.is_excise_good('vehicles_engine', engine_cc=4000, passengers=20, vehicle_type='bus')
    assert X.is_excise_good('vehicles_engine', engine_cc=4000, passengers=10, vehicle_type='car') and X.is_excise_good('vehicles_engine', engine_cc=3500)


def test_import_alcohol_cigar_threshold_reading():
    assert X.import_alcohol_cigar_adv('alcohol', 600_000) == pytest.approx(60_000.0) and X.import_alcohol_cigar_adv('alcohol', 600_000, reading='B', quantity=1000) == 0
    assert X.import_alcohol_cigar_adv('cigar', 12_000) == pytest.approx(1_200.0) and X.import_alcohol_cigar_adv('cigar', 12_000, reading='B', quantity=2) == 0
    assert X.import_alcohol_cigar_adv('cigar', 15_000, reading='B', quantity=1) == pytest.approx(1_500.0)


def test_tolling_overdue_object():
    assert X.tolling_term_end(date(2026, 3, 1)) == date(2028, 3, 1) and X.tolling_term_end(date(2026, 3, 1), date(2027, 6, 1)) == date(2027, 6, 1)
    r = X.tolling_overdue_object(500.0, date(2026, 3, 1), date(2028, 3, 2))
    assert r == {'overdue': True, 'taxable_volume': 500.0, 'operation_date': date(2028, 3, 2)}
    assert not X.tolling_overdue_object(500.0, date(2026, 3, 1), date(2028, 3, 1))['overdue'] and not X.tolling_overdue_object(500.0, date(2026, 3, 1), date(2030, 1, 1), products_returned_in_term=True)['overdue']


def test_return_correction_alcohol_choice_and_luxury_deadline():
    assert X.return_correction_base(1000, 8, 2026, 0.4) == pytest.approx(-X.excise_amount(8, 1000, 2026, 0.4)) and X.return_correction_base(1000, 8, 2026, 0.4) < 0
    assert X.payment_deadline_alcohol_producer('marks', marks_received=date(2026, 3, 5)) == date(2026, 3, 5)
    assert X.payment_deadline_alcohol_producer('shipment', shipment=date(2026, 3, 7), excise_commitment_art175=True) == date(2026, 3, 7)
    with pytest.raises(ValueError):
        X.payment_deadline_alcohol_producer('shipment', shipment=date(2026, 3, 7))
    assert X.payment_deadline('individual_luxury', date(2026, 12, 10), documents_filed=date(2026, 12, 15)) == date(2026, 12, 15)
    assert X.payment_deadline('individual_luxury', date(2026, 12, 10), documents_filed=date(2027, 1, 25)) == date(2027, 1, 20)
    assert X.payment_deadline('individual_luxury', date(2026, 12, 10)) == date(2027, 1, 20)


def test_alcohol_producer_choice_not_for_beer():
    assert X.payment_deadline_alcohol_producer('shipment', shipment=date(2026, 3, 7), product='beer') == date(2026, 4, 20)
    assert X.payment_deadline_alcohol_producer('marks', marks_received=date(2026, 3, 5), shipment=date(2026, 3, 7), product='bulk_wine') == date(2026, 4, 20)
    assert X.payment_deadline_alcohol_producer('shipment', shipment=date(2026, 3, 7), excise_commitment_art175=True) == date(2026, 3, 7)


def test_b2_35_fuel_and_disabled():
    assert X.is_excise_good('fuel') and not X.is_excise_good('fuel', aviation=True)
    # адаптированное для лиц с инвалидностью снимает акциз только по абзацам 2, 3
    assert X.is_excise_good('vehicles_engine', engine_cc=4000, passengers=10, disabled_adapted=True)
    assert not X.is_excise_good('vehicles_engine', engine_cc=4000, passengers=5, disabled_adapted=True)


def test_b2_46_individual_import_amount():
    # 20 л напитка 40% сверх норм: 8 л безводного спирта x 2 550 = 20 400
    assert X.is_payer('import', individual=True) and X.excise_amount(3, 20, 2026, 0.4) == 20_400


def test_vessel_rate_assumption_n25_2():
    """Ж2-31, Н2.5-2: ставка строк 25, 26 принята по строке 24 (в источнике ячейки нет)."""
    assert X.luxury_excise(103_800_000, 'vessel') == pytest.approx(10_380_000)
    assert X.AD_VALOREM[25] == X.AD_VALOREM[26] == X.AD_VALOREM[24]


def test_fuel_sale_sphere_reading_b2_55():
    assert X.fuel_sale_sphere('producer', True, buyer_is_individual=True) == 'retail'
    assert X.fuel_sale_sphere('producer', True, buyer_is_individual=True, reading='B') == 'wholesale'
    assert X.fuel_sale_sphere('producer', False, buyer_is_individual=True, reading='B') == 'retail'


def test_b2_56_assembly_agreement_individual_variant_b():
    """НК ст. 535 п. 1 пп. 1), 6): вариант Б исключения для соглашения о промсборке действует и для физлица (Б2-56)."""
    assert not X.is_payer('produce', individual=True, assembly_agreement=True, assembly_reading='B')
    assert not X.is_payer('assembly', individual=True, assembly_agreement=True, assembly_reading='B')
    assert X.is_payer('produce', individual=True, assembly_agreement=True, assembly_reading='A')
    assert X.is_payer('produce', individual=True)


def test_import_alcohol_reading_C_kaz():
    # НК ст. 537 п. 6 пп. 1) строка 22, казахский текст: порог относится к превышению стоимости над таможенной (Р2-5-2, С-1 строка 116)
    assert X.import_alcohol_cigar_adv('alcohol', 600_000) == pytest.approx(60_000)
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, reading='C', value=1_000_000) == 0
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, reading='C', value=1_200_000) == pytest.approx(120_000)
    assert X.import_alcohol_cigar_adv('alcohol', 600_000, reading='C', value=1_100_000) == 0   # превышение ровно 500 000: «асатын» значит строго больше
    assert X.import_alcohol_cigar_adv('cigar', 5_000, reading='C', value=15_001) == pytest.approx(1_500.1)
    assert X.import_alcohol_cigar_adv('cigar', 5_000, reading='C', value=15_001, personal_use=True) == 0
