from datetime import date
import pytest
from nk.subsoil.accounting import *


def test_required():
    assert separate_accounting_required('hydrocarbons') is True
    assert separate_accounting_required('groundwater') is False
    assert separate_accounting_required('groundwater', tax='ndpi') is True
    assert separate_accounting_required('other_special', True, True) and not separate_accounting_required('other_special', True, False)


def test_share_and_allocate():
    assert share_percent(1, 3) == 33.33 and share_percent(2, 3) == 66.67 and share_percent(1, 0) == 0
    a = allocate(1000, {'A': 1, 'B': 1, 'C': 1})
    assert a['A'] == pytest.approx(333.3) and sum(a.values()) == pytest.approx(999.9)   # Н2-4-10: остаток от округления теряется
    assert sum(allocate(1000, {'A': 1, 'B': 1}).values()) == pytest.approx(1000)


def test_classify():
    r = classify_and_allocate({'A': 100}, 60, {'A': 1, 'B': 1}, 100, {'A': 1, 'non_contract': 1})
    assert r == {'A': pytest.approx(100 + 30 + 50), 'B': pytest.approx(30), 'non_contract': pytest.approx(50)}
    with pytest.raises(ValueError):
        classify_and_allocate({}, 1, {'A': 1, 'non_contract': 1}, 0, {})


def test_kpn_total():
    r = kpn_taxable_total({'A': 100, 'B': -60}, 20)
    assert r['taxable_total'] == 120 and r['loss_carry'] == {'B': 60}
    assert kpn_taxable_total({'A': -5}, -3)['taxable_total'] == -3
    assert geology_loss_window(2026) == (2026, 2031)


def test_cost_and_income():
    assert production_cost_excludes(10, 5, 3, 2, 100) == 80
    assert contract_income_from_sale(900, 1000) == 1000 and contract_income_from_sale(1200, 1000) == 1200
    assert contract_income_from_sale(900, 1000, world_price_below_cost_export=True, art239_income=950) == 950
    with pytest.raises(ValueError):
        contract_income_from_sale(1, 1, state_preemptive_gas=True)
    assert internal_transfer_income(1000) == 1200 and non_contract_addition(1500, 1200) == 300
    assert strategic_partner_income_is_contract(5) == 5 and techno_mineral_to_non_contract() == 'non_contract'


def test_reissue():
    assert combined_contract_on_reissue(0) == 1 and combined_contract_on_reissue(3) == 3
    assert reissue_notification_deadline(2026) == date(2027, 3, 31)
    assert reissue_method(3, date(2027, 3, 31), 2026) == 3
    assert reissue_method(3, date(2027, 4, 1), 2026) == 1 and reissue_method(None, None, 2026) == 1
    assert reissue_method(6, date(2027, 1, 1), 2026, for_balances=True) == 1 and reissue_method(6, date(2027, 1, 1), 2026) == 6
    assert reissue_split(100, {'L1': 1}) == {'L1': 100} and sum(reissue_split(100, {'L1': 1, 'L2': 3}).values()) == 100


def test_reissue_fund_income():
    from nk.subsoil.accounting import reissue_fund_income, license_gross_income_with_fund
    r = reissue_fund_income(50_000_000, {'L1': 60, 'L2': 40}, 2027, 2027)
    assert round(r['L1']) == 30_000_000 and round(r['L2']) == 20_000_000
    assert reissue_fund_income(50_000_000, {'L1': 1}, 2027, 2027) == {'L1': 50_000_000}
    assert reissue_fund_income(50_000_000, {'L1': 1}, 2027, 2028) == {'L1': 0.0}
    assert license_gross_income_with_fund(10_000_000, 30_000_000) == 40_000_000
