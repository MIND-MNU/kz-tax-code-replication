import json
import pytest
from datetime import date
from pathlib import Path
from nk.fees import sbory as F

M = 4325
ROOT = Path(__file__).resolve().parent.parent


def test_tables_counts_and_samples():
    assert len(F.TABLES['reg_legal']) == 6 and len(F.TABLES['reg_transport']) == 38 and len(F.TABLES['license_activities']) == 85 and len(F.TABLES['license_hydrocarbon']) == 15
    assert F.legal_registration_fee('1.1') == 6.5 * M and F.legal_registration_fee('1.2') == 14 * M and F.legal_registration_fee('2.2') == 0.5 * M
    assert F.vehicle_registration_fee('1.1') == 0.25 * M and F.vehicle_registration_fee('1.2') == 60 * M and F.vehicle_registration_fee('3.4.3') == 0.38 * M
    assert F.license_fee('1.1') == 10 * M and F.license_fee('1.37') == 10 * M and F.license_fee('1.47') == 40 * M
    assert F.hydrocarbon_license_fee('1.5') == 100 * M and F.hydrocarbon_reissue_fee('1.5') == pytest.approx(8 * M)
    assert F.hydrocarbon_duplicate_fee('1.13') == pytest.approx(80 * M)
    src = (ROOT / 'sources/nk/st_0616.txt').read_text(encoding='utf-8')
    assert 'Аудиторская деятельность' in src


def test_first_registration_cliff():
    assert F.first_registration_fee('M1', 1.5) == 0.25 * M
    assert F.first_registration_fee('M1', 2.5) == 50 * M and F.first_registration_fee('M1', 3.5) == 500 * M
    assert F.first_registration_fee('M1', 2.5, electric=True) == 25 * M and F.first_registration_fee('M1', 4, electric=True) == 250 * M
    assert F.first_registration_fee('N2', 4) == 350 * M and F.first_registration_fee('N2', 6) == 2500 * M
    assert F.first_registration_fee('N3', 6, tractor_unit=True) == 350 * M and F.first_registration_fee('N3', 8, tractor_unit=True) == 2500 * M
    # Р2-8: ровно 2 года
    assert F.first_registration_fee('M1', 2.0) == 50 * M
    assert F.first_registration_fee('M1', 2.0, boundary='younger_group') == 0.25 * M


def test_license_duplicates_and_gap():
    assert F.license_duplicate_fee('1.1') == 10 * M
    assert F.license_duplicate_fee('1.45') == pytest.approx(0.1 * F.license_fee('1.45'))
    assert F.license_duplicate_fee('1.70.1') == 4325 and F.license_duplicate_fee('1.67') == 4325      # Б2-18: строка 2.3, 1 МРП
    assert F.license_reissue_fee('1.1') == pytest.approx(1 * M) and F.license_reissue_fee('1.1', export_import=True) == M


def test_passage_fees():
    assert F.vehicle_passage_fee('domestic_exit') == M and F.vehicle_passage_fee('domestic_exit', True) == 10 * M and F.vehicle_passage_fee('foreign') == 30 * M
    assert F.overweight_fee(2.1, 100) == pytest.approx(0.005 * 3 * 100 * M)
    assert F.axle_fee(10, 100) == pytest.approx(0.011 * 100 * M) and F.axle_fee(10.1, 100) == pytest.approx(0.014 * 100 * M)
    assert F.axle_fee(55, 10) == pytest.approx(10 * M) and F.axle_fee(0, 10) == 0
    assert F.dimension_fee(4.2, 2.5, 0, 100) == pytest.approx(0.009 * 100 * M)
    assert F.dimension_fee(4.0, 3.0, 2.1, 10) == pytest.approx((0.009 + 0.004 * 3) * 10 * M)
    assert F.dimension_fee(3.0, 2.58, 0, 10, isometric_body=True) == 0 and F.dimension_fee(3.0, 2.58, 0, 10) == pytest.approx(0.009 * 10 * M)


def test_misc():
    assert F.imr_residency_fee() == 7000 * M
    assert F.payment_deadline_no_permit(date(2026, 12, 4)) == date(2026, 12, 11)      # пятница + 5 рабочих
    assert not F.is_payer_labor_permit(True) and F.is_payer_labor_permit(False)


def test_b216_axle_boundary_switch():
    assert F.axle_fee(10, 100) == pytest.approx(4757.5)
    assert F.axle_fee(10, 100, boundary='older_group') == pytest.approx(6055)
    assert F.axle_fee(10.1, 100, boundary='older_group') == pytest.approx(6055)
    # было 1 МРП (строка 6) при 50% в older_group; по норме строка 5 «от 40,0 % до 50,0% включительно» и строка 6 «свыше 50,0%» не перекрываются: 0,5 МРП (ст. 616 п. 3 пп. 2))
    assert F.axle_fee(50, 10, boundary='older_group') == pytest.approx(0.5 * 10 * 4325) and F.axle_fee(9.9, 10, boundary='older_group') == pytest.approx(0.011 * 10 * 4325)
    with pytest.raises(ValueError):
        F.axle_fee(10, 1, boundary='x')


def test_b217_first_registration_other_categories_gap():
    assert F.first_registration_code('L3', 6) is None and F.first_registration_fee('L3', 6) is None
    assert F.first_registration_code('O2', 1) is None
    assert F.first_registration_code('M1', 6) == '4.2.3' and F.first_registration_code('N2', 1) == '4.3.1'
