"""Правки ядра, пачка p25: nk/nds/invoice.py::joint_activity_invoice_consistent (НК ст. 496, 497)."""
import pytest

from nk.nds import invoice as I


# --- joint_activity_invoice_consistent ---
def test_joint_doli_po_dogovoru():
    # НК ст. 496 п. 1 пп. 2): доли договора 60/40 от 1 000 000: 600 000 и 400 000; в счёте 50/50: не соответствует
    f = I.joint_activity_invoice_consistent
    assert f(1_000_000, [600_000, 400_000], 0.005, contract_shares=[60, 40]) is True
    assert f(1_000_000, [500_000, 500_000], 0.005, contract_shares=[60, 40]) is False


def test_joint_rekvizity():
    # НК ст. 496 п. 1 пп. 1), п. 2 пп. 1), ст. 497 п. 1 пп. 1): реквизиты каждого участника (конторы) не указаны
    f = I.joint_activity_invoice_consistent
    assert f(1_000_000, [600_000, 400_000], 0.005, requisites_ok=False) is False
    assert f(1_120_000, [672_000, 448_000], 0.005, requisites_ok=False) is False
    assert f(500_000, [300_000, 200_000], 0.005, requisites_ok=False, advocate_office=True) is False


def test_joint_priobretenie_nds():
    # НК ст. 496 п. 2 пп. 2): на участников делится НДС: 1 120 000 с НДС 120 000, доли 60/40: 72 000 и 48 000
    f = I.joint_activity_invoice_consistent
    assert f(1_120_000, [72_000, 48_000], 0.005, purchase=True, vat_total=120_000) is True
    assert f(1_120_000, [72_000, 40_000], 0.005, purchase=True, vat_total=120_000) is False
    with pytest.raises(ValueError):
        f(1_120_000, [72_000, 48_000], purchase=True)


def test_joint_operator_srp_p4():
    # НК ст. 496 п. 4, ст. 507 п. 3: оператор СРП сводно, ст. 496 не применяется
    assert I.joint_activity_invoice_consistent(1_000_000, [600_000, 300_000], 0.005) is False
    assert I.joint_activity_invoice_consistent(1_000_000, [600_000, 300_000], 0.005, psa_operator_consolidated=True) is True


def test_joint_advokat_bez_pomoshchi():
    # НК ст. 497 п. 1 пп. 2): указываются только адвокаты, оказавшие помощь
    f = I.joint_activity_invoice_consistent
    assert f(500_000, [300_000, 200_000], 0.005, advocate_office=True) is True
    assert f(500_000, [300_000, 200_000, 0], 0.005, advocate_office=True) is False


def test_joint_sohranenie():
    f = I.joint_activity_invoice_consistent
    assert f(100, [60, 40]) and not f(100, [60, 30])
    assert f(100.0, [60.0, 40.004]) and not f(100.0, [60.0, 40.006])
