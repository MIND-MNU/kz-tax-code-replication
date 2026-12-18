from datetime import date
import pytest
from nk.transition import *


def test_held():
    assert held_at_least(date(2025, 1, 1), date(2026, 1, 1), 1) and not held_at_least(date(2025, 1, 2), date(2026, 1, 1), 1)


def test_housing_cliff():
    sale = date(2027, 1, 1)
    assert housing_exempt(date(2025, 12, 31), sale)            # регистрация до 1.1.2026: один год
    assert not housing_exempt(date(2026, 1, 1), sale)          # регистрация с 1.1.2026: два года (Н2-4-36)
    assert housing_exempt(date(2026, 1, 1), date(2028, 1, 1))
    assert not housing_exempt(date(2025, 12, 31), date(2026, 6, 30))
    assert housing_exempt(date(2025, 12, 31), date(2028, 6, 1))   # 2,4 года: основная норма два года


def test_ddu_and_land():
    assert housing_ddu_exempt(date(2025, 6, 1), None, date(2026, 7, 1))
    assert not housing_ddu_exempt(date(2026, 2, 1), None, date(2027, 1, 1))
    assert housing_ddu_exempt(None, date(2025, 5, 1), date(2027, 6, 1)) and not housing_ddu_exempt(None, date(2026, 5, 1), date(2028, 4, 1))
    assert housing_ddu_exempt(None, date(2026, 5, 1), date(2029, 5, 1)) and not housing_ddu_exempt(None, date(2026, 5, 1), date(2028, 4, 30))
    assert land_exempt(date(2025, 3, 1), date(2026, 5, 1)) and not land_exempt(date(2026, 3, 1), date(2027, 3, 1)) and land_exempt(date(2026, 3, 1), date(2028, 3, 1))
    assert not land_exempt(date(2020, 3, 1), date(2026, 5, 1), purpose_ok=False)
    assert ddu_assignment_exempt(date(2025, 5, 1), date(2027, 5, 1)) and not ddu_assignment_exempt(date(2026, 5, 1), date(2028, 4, 30))
    assert ddu_assignment_exempt(date(2026, 5, 1), date(2029, 5, 1))


def test_gain_taxable_mirror():
    assert real_estate_gain_taxable(date(2026, 1, 1), date(2027, 1, 1)) and not real_estate_gain_taxable(date(2025, 12, 31), date(2027, 1, 1))
    assert real_estate_gain_taxable(date(2026, 1, 1), date(2027, 1, 1), 'land')
    assert ddu_gain_taxable(date(2026, 5, 1), date(2028, 4, 30)) and not ddu_gain_taxable(date(2025, 5, 1), date(2027, 5, 1))


def test_small():
    assert vat_credit_car(date(2026, 1, 1)) and not vat_credit_car(date(2025, 12, 31))
    assert not n3_registration_fee_applies(True, 7, True, date(2027, 12, 31)) and n3_registration_fee_applies(True, 7, True, date(2028, 1, 1))
    assert n3_registration_fee_applies(True, 8, True, date(2026, 1, 1)) and n3_registration_fee_applies(True, 3, False, date(2026, 1, 1))
    assert radio_spectrum_reduction('7', date(2030, 12, 31), True, True) == 0.1 and radio_spectrum_reduction('7', date(2031, 1, 1), True, True) == 1.0
    assert radio_spectrum_reduction('9', date(2027, 1, 1), True, True) == 0.1 and radio_spectrum_reduction('9', date(2028, 1, 1), True, True) == 1.0
    assert radio_spectrum_reduction('7', date(2027, 1, 1), True, False) == 1.0
    assert not ecommerce_vat_due(True) and ecommerce_vat_due(False) and ecommerce_vat_due(True, protocol_in_force=True)
    assert private_practice_vat_deregistered(date(2026, 1, 1)) and not private_practice_vat_deregistered(date(2025, 12, 31))
    assert strategic_preferences_survive(True, date(2026, 6, 1), date(2030, 1, 1)) and not strategic_preferences_survive(False, date(2026, 6, 1), date(2030, 1, 1))
    r = investment_contract_terms_survive(date(2020, 1, 1), date(2026, 6, 1), date(2030, 1, 1))
    assert r['stability'] and r['preferences']
    assert not investment_contract_terms_survive(date(2026, 3, 1), date(2026, 6, 1), date(2030, 1, 1))['stability']
    assert snr_transition('x', True) == 'simplified' and snr_transition('x', False, True) == 'self_employed' and snr_transition('x', False) == 'general'
    assert snr_transition('x', False, farm=True) == 'farm'
    assert insurer_2026_adjustments(100, 20, 30, 10) == {'income': 130, 'deduction': 30, 'net': 100}
    assert insurer_2026_adjustments(100, year=2027)['net'] == 0
    assert must_file_2025_return(True) and not must_file_2025_return(False)


def test_refund():
    assert ipn_refund_deadline(date(2026, 4, 1)) == date(2027, 9, 15)
    assert ipn_refund_deadline(date(2026, 10, 1)) == date(2027, 10, 1)
    assert ipn_refund_amount(100, 80, 30) == {'confirmed': 80, 'offset_debt': 30, 'refund': 50, 'blocked_by_agent_debt': False}
    assert ipn_refund_amount(100, None, 0, 5)['refund'] == 0 and ipn_refund_amount(100, None, 0, 5)['blocked_by_agent_debt']
    assert ipn_refund_amount(100, 150)['confirmed'] == 100


def test_in_force():
    assert code_in_force('x', date(2026, 1, 1)) and not code_in_force('189', date(2026, 6, 30)) and code_in_force('189', date(2026, 7, 1))
    assert not code_in_force('глава 90', date(2026, 12, 31)) and code_in_force('92', date(2027, 1, 1))
    assert norm_in_force('17', date(2028, 12, 31)) and not norm_in_force('17', date(2029, 1, 1))
    assert norm_in_force('320/2/4', date(2026, 12, 31)) and not norm_in_force('320/2/4', date(2027, 1, 1))


def test_extra():
    assert pension_withholding_waived(True) and not pension_withholding_waived(False)
    assert pension_recalc_window(date(2021, 6, 1), date(2025, 12, 31)) and not pension_recalc_window(date(2021, 6, 1), date(2026, 1, 1))
    assert pension_recalc_window(date(2024, 6, 1), date(2027, 12, 31)) and not pension_recalc_window(date(2024, 6, 1), date(2028, 1, 1))
    # выплата 10.03.2023: А до 31.12.2026, Б до 10.03.2026
    assert pension_recalc_window(date(2023, 3, 10), date(2026, 12, 31)) and not pension_recalc_window(date(2023, 3, 10), date(2027, 1, 1))
    assert pension_recalc_window(date(2023, 3, 10), date(2026, 3, 10), 'B') and not pension_recalc_window(date(2023, 3, 10), date(2026, 3, 11), 'B')
    assert vat_refund_regime(date(2025, 12, 31)) == 'прежний кодекс' and vat_refund_regime(date(2026, 1, 1)) == 'действующий кодекс'
    assert old_code_provision_in_force('68/1-1', date(2026, 6, 1)) and not old_code_provision_in_force('68/1-1', date(2027, 1, 1))
    assert old_code_provision_in_force('26/23', date(2028, 12, 31)) and not old_code_provision_in_force('x', date(2026, 1, 1))


def test_boundary_20260101():
    from nk.transition import housing_exempt, land_exempt, ddu_assignment_exempt
    sale = date(2027, 1, 2)
    assert not housing_exempt(date(2026, 1, 1), sale) and housing_exempt(date(2026, 1, 1), sale, 'B')
    assert housing_exempt(date(2025, 12, 31), sale) and not housing_exempt(date(2026, 1, 2), sale)
    assert not land_exempt(date(2026, 1, 1), sale) and land_exempt(date(2026, 1, 1), sale, True, 'B')
    from nk.transition import housing_ddu_exempt
    assert not housing_ddu_exempt(date(2026, 1, 1), None, sale) and housing_ddu_exempt(date(2026, 1, 1), None, sale, 'B')


def test_investment_instruments_and_farm_snr():
    from datetime import date
    from nk.transition import investment_contract_terms_survive as f, snr_transition
    r = f(date(2020, 1, 1), date(2026, 6, 1), date(2030, 1, 1), instrument='investment_contract_vat')
    assert not r['stability'] and not r['preferences'] and r['vat_import_exemption']
    r2 = f(date(2022, 1, 1), date(2026, 6, 1), date(2030, 1, 1), instrument='obligations_agreement')
    assert r2['stability'] and not r2['preferences'] and not r2['vat_import_exemption']
    r3 = f(date(2017, 1, 1), date(2026, 6, 1), date(2030, 1, 1), instrument='priority_contract')
    assert r3['stability'] and not r3['preferences']
    assert snr_transition('farm', True, farm=True) == 'simplified' and snr_transition('farm', False, farm=True) == 'farm'


def test_ipn_refund_deadline_additional_and_no_account():
    from datetime import date
    from nk.transition import ipn_refund_deadline as f
    assert f(date(2026, 6, 1), additional=True) == date(2027, 6, 1)
    assert f(date(2026, 6, 1), bank_account_given=False) == date(2027, 6, 1)
    assert f(date(2026, 4, 1)) == date(2027, 9, 15) and f(date(2026, 10, 1)) == date(2027, 10, 1)


def test_snr_transition_art723_conditions():
    from nk.transition import snr_transition
    from nk.regimes.rules import simplified_conditions
    ok = simplified_conditions(10_000_000, legal_share_over_25=True)
    assert not ok
    assert snr_transition('x', True, art723_conditions_met=ok) == 'general'
    # было 'self_employed'; по норме ст. 840 п. 1 снимает с учёта ИП только не представивших уведомление, подавший уведомление без
    # условий ст. 723 идёт по п. 3: общеустановленный порядок (ст. 840 п. 1, 3)
    assert snr_transition('x', True, was_patent_mobile=True, art723_conditions_met=ok) == 'general'
    assert snr_transition('x', True, art723_conditions_met=simplified_conditions(10_000_000)) == 'simplified'


def test_real_estate_gain_ddu_reading_185():
    """Р3.9-185, НК ст. 841 и ст. 842: ДДУ от 01.03.2023, регистрация 15.02.2026, продажа 01.06.2026."""
    from datetime import date as d
    from nk.transition import real_estate_gain_taxable
    reg, contract, sale = d(2026, 2, 15), d(2023, 3, 1), d(2026, 6, 1)
    assert real_estate_gain_taxable(reg, sale, contract_or_assignment=contract) is False
    assert real_estate_gain_taxable(reg, sale, contract_or_assignment=contract, reading_185='B') is True
    # без даты договора поведение прежнее
    assert real_estate_gain_taxable(reg, sale) is True
