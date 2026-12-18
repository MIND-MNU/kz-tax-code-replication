from datetime import date
import pytest
from nk.nds.exempt_list import *


def test_intl_transport_services_475():
    assert intl_transport_service_exempt(3, intl_transport=True)
    assert not intl_transport_service_exempt(3, intl_transport=False)
    assert not intl_transport_service_exempt(1, True, place_in_kz=False)
    with pytest.raises(ValueError):
        intl_transport_service_exempt(9, True)
    assert wagon_operator_services({'usage_plan', 'provision_of_wagons', 'dispatching'}, True)
    assert not wagon_operator_services({'usage_plan', 'provision_of_wagons'}, True)
    assert not wagon_operator_services(set(WAGON_OPERATOR_COMPLEX), False)


def test_housing_and_land_476():
    assert housing_sale_exempt(construction_started=date(2025, 6, 1), accepted=date(2026, 3, 1))     # «начато и (или)»
    assert not housing_sale_exempt(construction_started=date(2026, 2, 1), accepted=date(2026, 9, 1))
    assert not housing_sale_exempt(accepted=date(2025, 1, 1), only_nonresidential_part=True)
    assert not housing_sale_exempt(accepted=date(2025, 1, 1), seller_is_builder=False)
    assert housing_lease_exempt(date(2025, 12, 31)) and not housing_lease_exempt(date(2026, 1, 1))
    assert dormitory_sale_exempt('student_dorm') and not dormitory_sale_exempt('hotel')
    assert accommodation_service_exempt('rail_sleeping_car') and not accommodation_service_exempt('hotel')
    assert land_transfer_exempt()
    assert not land_transfer_exempt(parking=True)
    assert not land_transfer_exempt(with_nonresidential_part_sale=True)
    assert not land_transfer_exempt(with_taxable_housing_sale=True)


def test_financial_ops_477():
    assert all(financial_op_exempt(i) for i in range(1, 17))
    assert not financial_op_exempt(15, place_in_kz=False)
    with pytest.raises(ValueError):
        financial_op_exempt(17)
    assert islamic_markup_exempt('no_resale') and islamic_markup_exempt('resale')
    assert not islamic_markup_exempt('resale', buyer_refused_third_party_sale=True)
    assert digital_asset_exchange_exempt(True) and not digital_asset_exchange_exempt(False)


def test_finance_lease_478():
    assert finance_lease_remuneration_exempt(True) and not finance_lease_remuneration_exempt(False)
    assert finance_lease_payments_exempt(True, bought_without_vat_474_29=True)
    assert finance_lease_payments_exempt(True, imported_with_vat_offset=True)
    assert not finance_lease_payments_exempt(True)
    assert not finance_lease_payments_exempt(False, bought_without_vat_474_29=True)


def test_import_479():
    assert import_exempt(1) and import_exempt(18)
    assert not import_exempt(13, excise_goods=True) and import_exempt(13)
    assert import_exempt(11, year=2028) and not import_exempt(11, year=2029)       # ст. 848 п. 2 пп. 3)
    assert not import_exempt(4, documents_ok=False)
    assert not import_exempt(6, used_for_purpose=False)
    with pytest.raises(ValueError):
        import_exempt(9)


def test_a50_art475_conditions():
    assert not intl_transport_service_exempt(2, True, eaeu_border_crossing=False)
    assert intl_transport_service_exempt(2, True)
    assert not intl_transport_service_exempt(4, True, wagon_complex=False)
    assert intl_transport_service_exempt(4, True, wagon_complex=True)
    assert intl_transport_service_exempt(3, True, eaeu_border_crossing=False, wagon_complex=False)


def test_a50_art479_banknotes_cultural():
    assert import_exempt(1) and not import_exempt(1, cultural_historical_value=True)


def test_import_exempt_9_16_p2():
    """Ж2-22: НК ст. 479 п. 1 пп. 9), 16), п. 2."""
    from nk.nds.exempt_list import import_exempt_9, import_exempt_16, import_exempt_p2
    assert import_exempt_9(True, True, True) and not import_exempt_9(True, True, False)
    assert import_exempt_16(True, True, True, 4, 10) and not import_exempt_16(True, True, True, 6, 10)
    assert not import_exempt_16(True, True, True, 3, 2)
    assert import_exempt_p2(True, True, True, True) and not import_exempt_p2(True, True, True, False)


def test_import_exempt_16_spare_parts_fork():
    """Р2-1-1: запасные части на 7-м году при соглашении на 10 лет: А платит НДС, Б нет."""
    from nk.nds.exempt_list import import_exempt_16
    a = import_exempt_16(True, True, True, 7, 10, item_kind='spare_parts')
    b = import_exempt_16(True, True, True, 7, 10, item_kind='spare_parts', reading='B')
    assert not a and b
    assert not import_exempt_16(True, True, True, 7, 10, item_kind='equipment', reading='B')


def test_import_16_limitation_3_5_years():  # вариант Б развилки Р2-1-3 (reading='B'), срок 3/5 лет от периода ввоза
    """Б-26: НК ст. 479 п. 1 пп. 16) абз. 4, ст. 65 п. 2, 3: оборудование ввезено в 2026 г., иное использование 01.06.2030."""
    from datetime import date
    from nk.nds.exempt_list import agreement_use_condition_kept, import_exempt_16
    end, other = date(2026, 12, 31), date(2030, 6, 1)
    small = agreement_use_condition_kept(end, other, reading='B')
    large = agreement_use_condition_kept(end, other, large_entrepreneur=True, reading='B')
    assert small and not large
    assert agreement_use_condition_kept(end, date(2029, 12, 31)) is False
    assert agreement_use_condition_kept(end, date(2030, 1, 1)) and not agreement_use_condition_kept(end, date(2031, 12, 31), large_entrepreneur=True)
    assert agreement_use_condition_kept(end, None)
    assert import_exempt_16(True, True, small, 4, 10) and not import_exempt_16(True, True, large, 4, 10)


def test_import_16_limitation_agreement_term_plus_5_years():
    """Б-27: НК ст. 479 п. 1 пп. 16) абз. 4 и ст. 65 п. 4 пп. 2): срок = срок соглашения + пять лет, одинаков для крупного и не крупного (вариант А развилки Р2-1-3)."""
    from datetime import date
    from nk.nds.exempt_list import agreement_use_condition_kept, import_exempt_16
    end, agr = date(2026, 12, 31), date(2035, 12, 31)
    for large in (False, True):
        assert not agreement_use_condition_kept(end, date(2030, 6, 1), large_entrepreneur=large, agreement_end=agr)   # срок до 31.12.2040: НДС 16 000 000 тг
        assert agreement_use_condition_kept(end, date(2041, 6, 1), large_entrepreneur=large, agreement_end=agr)
        assert not agreement_use_condition_kept(end, date(2040, 12, 31), large_entrepreneur=large, agreement_end=agr)
    assert agreement_use_condition_kept(end, None, agreement_end=agr)
    # иное прекращение 15.06.2028: срок до 31.12.2033
    assert not agreement_use_condition_kept(end, date(2033, 12, 31), agreement_end=date(2028, 6, 15), other_termination=True)
    assert agreement_use_condition_kept(end, date(2034, 1, 1), agreement_end=date(2028, 6, 15), other_termination=True)
    # вариант Б: 3/5 лет, соглашение не учитывается
    assert agreement_use_condition_kept(end, date(2030, 6, 1), agreement_end=agr, reading='B')
    assert not agreement_use_condition_kept(end, date(2030, 6, 1), large_entrepreneur=True, agreement_end=agr, reading='B')
    ok = agreement_use_condition_kept(end, date(2030, 6, 1), agreement_end=agr)
    assert not import_exempt_16(True, True, ok, 4, 10)
