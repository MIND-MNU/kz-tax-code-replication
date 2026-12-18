import pytest
from nk.subsoil.general import *


def test_ant_available():
    assert ant_available(True)
    assert ant_available(False, 4600, 5200)
    assert not ant_available(False, 4600, 5200, top_at_least=False)
    assert ant_available(False, 4400, 5200, top_at_least=False) and not ant_available(False, 4400, 5200)
    assert not ant_available(False, 4600, 4900) and not ant_available(False)


def test_law_year():
    assert tax_law_year(2026) == 2026
    assert tax_law_year(2026, stable_by_art755=True, stability_year=2008) == 2008
    assert tax_law_year(2026, stable_by_art755=True, party_or_operator=False, stability_year=2008) == 2026
    assert tax_law_year(2026, stable_by_art755=True, withheld_at_source=True, stability_year=2008) == 2026
    assert tax_law_year(2026, contract_sign_year=2021, complex_project_provision=True) == 2021
    assert tax_law_year(2026, contract_sign_year=2021) == 2026


def test_cancelled():
    assert cancelled_tax_continues(True, True, stable_by_art755=True)
    assert cancelled_tax_continues(True, True, complex_provision=True, complex_project_not_onshore_gas=True)
    assert not cancelled_tax_continues(True, True, complex_provision=True)       # газовый проект на суше
    assert not cancelled_tax_continues(True, False, stable_by_art755=True)
    assert not cancelled_tax_continues(False, True, stable_by_art755=True)


def test_window():
    assert complex_window(2024, 2024, None, 2030) == (2024, 2050)
    assert complex_window(2024, 2020, 2024, 2030) == (2024, 2050)
    assert complex_window(2018, 2018, None, 2030) is None and not complex_active(2026, complex_window(2018, 2018, None, 2030))      # Г2-10
    assert complex_window(2019, 2018, 2023, 2030) == (2023, 2050)   # старый контракт: с даты дополнения
    assert complex_active(2050, (2024, 2050)) and not complex_active(2051, (2024, 2050))
    assert '743' in COMPLEX_PROVISIONS and len(SPECIAL_PAYMENTS) == 7


def test_termination_consortium_misc():
    assert after_termination(2030, 2030)['current_law'] is False and after_termination(2030, 2031)['current_law'] is True
    assert after_termination(2030, 2031)['clawback'] is False
    assert consortium_share(100, 0.3, 1)['participant_pays'] == 30
    assert consortium_share(100, 0.3, 2)['operator_pays'] == 100
    with pytest.raises(ValueError):
        consortium_share(1, 1, 3)
    assert nonresident_extra(True) == ('688', '689', '690', '691') and nonresident_extra(False) == ()
    assert outside_contract_regime_year(2026) == 2026
