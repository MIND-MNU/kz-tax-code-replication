from nk.prefs.sez import *
import pytest


def test_org_conditions():
    assert is_priority_org(True, True, False, True, True)
    assert not is_priority_org(True, True, True, True, True)      # филиал при наличии инфраструктуры
    assert is_priority_org(True, True, True, False, True)         # инфраструктуры нет: филиалы допустимы
    assert not is_priority_org(True, False, False, True, True)


def test_eaeu_org_no_branches_at_all():
    assert not is_priority_org_or_ip_eaeu(True, True, True, True)
    assert is_priority_org_or_ip_eaeu(True, True, False, True)


def test_exclusions():
    assert excluded_from_sez(subsoil_user=True)
    assert excluded_from_sez(excisable_producer=True)
    assert not excluded_from_sez(excisable_producer=True, excisable_assembly_art536_6=True)
    assert excluded_from_sez(eaeu_sez=True, foreign_person=True)
    assert not excluded_from_sez(foreign_person=True)


def test_term():
    assert term_years('A', 2025) == 7 and term_years('C', 2025) == 25
    assert term_years('B', 2025, sez_remaining_years=9) == 9
    assert term_years('B', 2025, contract_remaining_years=4, sez_remaining_years=9) == 4
    assert term_years('A', 2023) is None


def test_mixed_use():
    r = property_land_preference(100, 200, 50, 30, 100, mixed_use=True)
    assert r['to_pay']['land_tax'] == pytest.approx(70) and r['preference'] == pytest.approx(105)
    assert property_land_preference(100, 200, 50)['preference'] == 350
    assert property_land_preference(100, 200, 50, active=False)['preference'] == 0


def test_kpn():
    r = kpn_reduction(10_000_000, 2_000_000)
    assert r['assessed'] == 2_400_000 and r['to_pay'] == 400_000
    r = kpn_reduction(10_000_000, 0, construction_social_infra=4_000_000)
    assert r['to_pay'] == 800_000
    r = kpn_reduction(10_000_000, 0, construction_social_infra=4_000_000, eaeu_sez=True)
    assert r['to_pay'] == 0
    assert kpn_reduction(10_000_000, 0, active=False)['to_pay'] == 2_000_000


def test_ip_mgmt_annul_stab():
    assert ip_reduction(100, 50, True)['to_pay'] == 50
    assert ip_reduction(100, 50, False)['to_pay'] == 150
    assert management_company(1, 2, 3)['preference'] == 6
    assert annulment(2026, [2025, 2026, 2027]) == [2026, 2027]
    assert stabilization_years_left(2027, 2040, 2036) and not stabilization_years_left(2027, 2040, 2037)
    assert not stabilization_years_left(2027, 2040, 2030, terminated_unilaterally=True)


def test_g21_dates():
    r = property_land_preference(1_200_000, 0, 0, contract_month=7)
    assert r['preference'] == pytest.approx(600_000) and r['to_pay']['land_tax'] == pytest.approx(600_000)
    # имущество: объект возник в апреле, договор в июле: с июля (не ранее договора)
    r = property_land_preference(0, 1_200_000, 0, contract_month=7, object_month=4)
    assert r['preference'] == pytest.approx(600_000)
    # объект возник в сентябре: с сентября
    assert property_land_preference(0, 1_200_000, 0, contract_month=7, object_month=9)['preference'] == pytest.approx(400_000)
    # плата за землю: договор июль, аренда до сентября: 3 месяца; СЭЗ до августа: 2 месяца
    assert property_land_preference(0, 0, 1_200_000, contract_month=7, lease_end_month=9)['preference'] == pytest.approx(300_000)
    assert property_land_preference(0, 0, 1_200_000, contract_month=7, lease_end_month=9, sez_end_month=8)['preference'] == pytest.approx(200_000)


def test_g22_other_100pct():
    from nk.kpn.reduction_337 import disabled_org_kpn_reduction, npo_social_kpn
    r = kpn_reduction(10_000_000, 5_000_000)
    assert r['to_pay'] == 1_000_000
    # организация лиц с инвалидностью (10 лиц) в СЭЗ: ст. 331 на 100% не применяется
    assert disabled_org_kpn_reduction(3_000_000, 10, 0.95, sez_participant=True) == 0
    assert disabled_org_kpn_reduction(3_000_000, 10, 0.95) == 3_000_000
    assert disabled_org_kpn_reduction(3_000_000, 5, 0.95, sez_participant=True) == 1_500_000   # 50%: не 100%, п. 8 не запрещает
    assert disabled_org_kpn_reduction(3_000_000, 5, 0.95, invest_holder=True) == 0               # ст. 736 п. 7: любое
    assert npo_social_kpn(10_000_000, True, True)[1] == 0
    assert npo_social_kpn(10_000_000, True, True, sez_participant=True)[1] == 500_000            # 5% социальной сферы
    assert not other_100pct_allowed(True) and other_100pct_allowed(False)
