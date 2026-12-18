"""В3-34: nk/nds/exempt_list.py (полный прогон 07.12.2026: 81 место, выжили 17; закрыты перечни подпунктов, границы дат и сроков;
эквивалентным остаётся умолчание year = 2026 -> 2027 в import_exempt: пп. 11) действует до 2029)."""
import pytest
from datetime import date
from nk.nds import exempt_list as E


def test_perechen_ст475_п1_все_подпункты():
    """НК ст. 475 п. 1 пп. 1)-8): каждый из восьми подпунктов при международной перевозке и месте в РК освобождён; пп. 9) нет."""
    for sub in range(1, 9):
        assert E.intl_transport_service_exempt(sub, True) is True
    with pytest.raises(ValueError):
        E.intl_transport_service_exempt(9, True)
    with pytest.raises(ValueError):
        E.intl_transport_service_exempt(0, True)


def test_granica_2026_ст476_п1_пп1():
    """НК ст. 476 п. 1 пп. 1): строительство начато 31.12.2025 освобождено, 01.01.2026 уже нет (граница строгая); аренда: договор 31.12.2025 да, 01.01.2026 нет."""
    assert E.housing_sale_exempt(construction_started=date(2025, 12, 31)) is True
    assert E.housing_sale_exempt(construction_started=date(2026, 1, 1)) is False
    assert E.housing_lease_exempt(date(2025, 12, 31)) is True
    assert E.housing_lease_exempt(date(2026, 1, 1)) is False


def test_perechen_ст479_п1_подпункты():
    """НК ст. 479 п. 1: освобождены пп. 1)-8), 10)-15), 17), 18); пп. 9) и 16) вне перечня (ValueError)."""
    for sub in (1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 13, 14, 15, 17, 18):
        assert E.import_exempt(sub) is True, sub
    for sub in (9, 16, 19, 0):
        with pytest.raises(ValueError):
            E.import_exempt(sub)


def test_ст479_пп11_до_2029():
    """НК ст. 479 п. 1 пп. 11) (ст. 848 п. 2 пп. 3)): 2028 освобождён, 2029 нет."""
    assert E.import_exempt(11, year=2028) is True
    assert E.import_exempt(11, year=2029) is False
    assert E.import_exempt(1, year=2030) is True


def test_ст479_пп16_границы_срока():
    """НК ст. 479 п. 1 пп. 16): соглашение на 10 лет, оборудование: ровно 5 лет освобождено, 5,2 года нет (потолок 5, а не 5,5);
    запчасти по варианту Б: до 10 лет."""
    a = dict(listed_in_agreement=True, customs_docs_ok=True, used_in_agreement_activity_only=True, agreement_term_years=10)
    assert E.import_exempt_16(years_since_agreement_registration=5.0, **a) is True
    assert E.import_exempt_16(years_since_agreement_registration=5.2, **a) is False
    assert E.import_exempt_16(years_since_agreement_registration=7, item_kind='spare_parts', reading='B', **a) is True
    assert E.import_exempt_16(years_since_agreement_registration=7, item_kind='spare_parts', reading='A', **a) is False
    b = dict(a, agreement_term_years=3)
    assert E.import_exempt_16(years_since_agreement_registration=3.0, **b) is True
    assert E.import_exempt_16(years_since_agreement_registration=3.1, **b) is False


def test_ст479_подакцизные_пп13_пп14():
    """НК ст. 479 п. 1 пп. 13), 14): не для подакцизных; пп. 15) (гранты) подакцизность не снимает."""
    assert E.import_exempt(13, excise_goods=True) is False
    assert E.import_exempt(14, excise_goods=True) is False
    assert E.import_exempt(15, excise_goods=True) is True
