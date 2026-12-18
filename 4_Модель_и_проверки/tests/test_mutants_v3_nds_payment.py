"""В3-34: выжившие мутанты nk/nds/payment.py (полный прогон 07.12.2026: 101 место, выжили 12). Закрыты неэквивалентные."""
import pytest
from datetime import date
from nk.nds.payment import rate, vat_accrued, tax_period, period_end, offset_method_applies


def test_rate_reduced_po_umolchaniyu_2026_ст503_п2():
    """НК ст. 503 п. 2: без года ставка пониженная 5% (2026), с 2027 10%."""
    assert rate('reduced') == 0.05
    assert rate('reduced', 2027) == 0.10


def test_vat_accrued_nol_i_umolchanie_goda_ст502_п2():
    """НК ст. 502 п. 2: без оборотов начислено 0 точно; лекарства 1 000 000 по умолчанию (2026) 50 000, при 2027 100 000."""
    assert vat_accrued() == 0
    assert vat_accrued(turnover_reduced=1_000_000) == pytest.approx(50_000, abs=1e-9)
    assert vat_accrued(turnover_reduced=1_000_000, year=2027) == pytest.approx(100_000, abs=1e-9)
    assert vat_accrued(turnover_taxable=1_000_000) == pytest.approx(160_000, abs=1e-9)
    assert vat_accrued(turnover_press=1_000_000) == pytest.approx(100_000, abs=1e-9)


def test_vat_accrued_korrektirovki_znak_ст502_п2():
    """Корректировки ст. 464, 465 складываются с оборотом своей ставки: 1 000 000 + (-200 000) по 16% = 128 000;
    то же для 5% (по 2026) и 10% прессы."""
    assert vat_accrued(1_000_000, adjustments_464_465=-200_000) == pytest.approx(128_000)
    assert vat_accrued(0, 1_000_000, adjustments_reduced=-200_000) == pytest.approx(40_000)
    assert vat_accrued(0, 0, 1_000_000, adjustments_press=-200_000) == pytest.approx(80_000)


@pytest.mark.parametrize('d,q', [(date(2026, 1, 1), 1), (date(2026, 3, 31), 1), (date(2026, 4, 1), 2),
                                 (date(2026, 9, 30), 3), (date(2026, 12, 31), 4)])
def test_tax_period_kvartal_ст504(d, q):
    assert tax_period(d) == (2026, q)


@pytest.mark.parametrize('per,end', [((2026, 1), date(2026, 3, 31)), ((2026, 2), date(2026, 6, 30)),
                                     ((2026, 3), date(2026, 9, 30)), ((2026, 4), date(2026, 12, 31))])
def test_period_end_ст504(per, end):
    assert period_end(per) == end


def test_offset_method_ne_platelshchik_ili_ne_v_perechne_ст508_п1():
    """НК ст. 508 п. 1: метод зачёта только для плательщика НДС и товара из перечня Правительства: достаточно одного отказа."""
    assert offset_method_applies('equipment', True, in_government_list=True) is True
    assert offset_method_applies('equipment', False, in_government_list=True) is False
    assert offset_method_applies('equipment', True, in_government_list=False) is False
    assert offset_method_applies('equipment', False, in_government_list=False) is False


def test_offset_method_zapchasti_tolko_dlya_pp7_ст508_п2_пп3():
    """НК ст. 508 п. 2 пп. 3): признак запчастей для сельхозтехники действует только для товара «запчасти пп. 7)»;
    для оборудования на перепродажу он метод зачёта не включает, для запчастей без признака тоже."""
    assert offset_method_applies('spare_parts_2_6', True, intended_for_resale_or_intl_leasing=True,
                                 spare_part_for_listed_agri_machinery=True) is True
    assert offset_method_applies('equipment', True, intended_for_resale_or_intl_leasing=True,
                                 spare_part_for_listed_agri_machinery=True) is False
    assert offset_method_applies('spare_parts_2_6', True, intended_for_resale_or_intl_leasing=True) is False
