"""В3-85 пп. 1, 2: СН КФХ по с/х деятельности (НК ст. 557 п. 4) и ставка 1,8% (п. 2) в indep."""
from indep.entrepreneur import ip_oyr_year
from indep.employee import sn_month

MRP = 4325


def test_kfh_sn_no_workers():
    r = ip_oyr_year(5_000_000, [0] * 12, agri_kfh=True)
    assert r["sn"] == 0.6 * MRP * 12 == 31_140


def test_kfh_sn_two_workers():
    r = ip_oyr_year(5_000_000, [2] * 12, agri_kfh=True)
    assert abs(r["sn"] - (0.6 * MRP * 12 + 0.3 * MRP * 24)) < 1e-6
    assert abs(r["sn"] - 62_280) < 1e-6


def test_ip_not_kfh_unchanged():
    r = ip_oyr_year(5_000_000, [0] * 12)
    assert r["sn"] == 2 * MRP * 12


def test_sn_agri_rate():
    assert abs(sn_month(1_000_000, 0, 0, agri=True) - 18_000) < 1e-9
    assert abs(sn_month(1_000_000, 0, 0) - 60_000) < 1e-9


def test_unused_construction_villages_not_x10():
    from indep.land import special_land_rate, other_cities_rate, OBLAST_ROWS
    assert special_land_rate("unused_construction", "поселок") == 0.96
    assert special_land_rate("unused_construction", "село") == 0.48
    assert abs(special_land_rate("unused_construction", "Актау") - 96.5) < 1e-9
    assert OBLAST_ROWS[26] == (5.02, 0.39)
    assert abs(other_cities_rate(27, 9.65)[0] - 8.2025) < 1e-9
    assert other_cities_rate(28, 9.65)[1] == 0.19


def test_excise_vehicle_disabled_exception_only_abz_2_3():
    from indep.excise import is_excise_vehicle, is_payer
    assert is_excise_vehicle(3500, passengers=10, adapted_disabled=True) is True
    assert is_excise_vehicle(3500, adapted_disabled=True) is False
    assert is_payer(individual=True, importer=True, import_third_country=True) is True
    assert is_payer(individual=True, importer=True, import_third_country=True, personal_norms_met=True) is False
    assert is_payer(individual=True, assembly=True) is True
    assert is_payer(confiscated_sale=True, state_body_special=True) is False


def test_nk_excise_individual_confiscated_estate_assembly():
    """НК ст. 535 п. 1 пп. 4)-6): плательщики и физические лица («физические и юридические лица, которые»)."""
    from nk.excise.tax import is_payer
    for act in ("confiscated", "estate", "assembly"):
        assert is_payer(act, individual=True) is True
    assert is_payer("confiscated", individual=True, state_body_selling_confiscated=True) is False


def test_excise_individual_producer_and_fuel_seller_b2_54():
    """НК ст. 535 п. 1 пп. 1), 3): физлицо (ИП), производящее подакцизные товары или торгующее топливом, плательщик.
    Пример: 10 000 л вина, ст. 537 п. 6 пп. 1) строка 9: 38 тг/л, акциз 380 000 тг."""
    from nk.excise.tax import is_payer
    from indep.excise import is_payer as ip
    for act in ("produce", "fuel_wholesale", "fuel_retail"):
        assert is_payer(act, individual=True) is True
    assert is_payer("produce", individual=True, state_body_selling_confiscated=True) is False
    assert ip(individual=True, producer=True) is True and ip(individual=True, fuel_seller=True) is True
    assert 10_000 * 38 == 380_000
