"""В3-34: выжившие мутанты nk/nds/turnover.py (полный прогон 07.12.2026: 113 мест, выжили 33).
Закрыты границы и логические связки по НК ст. 453, 456, 460. Не закрыты как эквивалентные: номера видов в справочниках
GOODS_SALE_KINDS, SERVICE_KINDS (метки без вычислений), умолчание года 2026 -> 2027 и нулевые умолчания сумм."""
import pytest
from datetime import date
from nk.nds import turnover as T


def test_ne_oborot_ad_i_tara_granicy_ст453_пп3_пп5():
    """НК ст. 453 пп. 3): рекламный товар не дороже 5 МРП: ровно 5 x 4 325 = 21 625 не оборот, 21 626 оборот.
    Пп. 5): возвратная тара не более 6 месяцев: 6 не оборот, 7 оборот; по договору на 4 месяца: 4 не оборот, 5 оборот."""
    assert T.is_not_sale_453('ad_goods_gift', unit_value=21_625) is True
    assert T.is_not_sale_453('ad_goods_gift', unit_value=21_626) is False
    assert T.is_not_sale_453('returnable_container', container_months=6) is True
    assert T.is_not_sale_453('returnable_container', container_months=7) is False
    assert T.is_not_sale_453('returnable_container', container_months=4, contract_months=4) is True
    assert T.is_not_sale_453('returnable_container', container_months=5, contract_months=4) is False
    assert T.is_not_sale_453('returnable_container', container_months=7, contract_months=12) is False


def test_ne_oborot_raspredelenie_uchastniku_ст453_пп2():
    """НК ст. 453 пп. 2): передача участнику в пределах оплаченного уставного капитала не оборот; ровно предел: не оборот; на 1 тг больше: оборот.
    Без заданного предела ответа нет (ValueError)."""
    assert T.is_not_sale_453('distribution_to_participant', amount=1_000_000, charter_capital_limit=1_000_000) is True
    assert T.is_not_sale_453('distribution_to_participant', amount=1_000_001, charter_capital_limit=1_000_000) is False
    # было: без заданного предела True; по норме у всех случаев пп. 2) предел «в пределах ...» (ст. 453 пп. 2)): ValueError
    with pytest.raises(ValueError):
        T.is_not_sale_453('distribution_to_participant', amount=5_000_000)
    assert T.is_not_sale_453('loan_principal_and_fx') is True
    assert T.is_not_sale_453('personal_property_of_ip') is True
    assert T.is_not_sale_453('grant_conditions') is True


def test_ne_oborot_neizvestnyj_vid_oshibka():
    with pytest.raises(ValueError):
        T.is_not_sale_453('нет такого')


def test_prevyshenie_raspredeleniya_ст453_пп2():
    """Превышение 1 150 000 над 1 000 000 = 150 000 остаётся оборотом; без превышения 0."""
    assert T.excess_distribution_is_sale(1_150_000, 1_000_000) == 150_000
    assert T.excess_distribution_is_sale(900_000, 1_000_000) == 0
    assert T.excess_distribution_is_sale(1_000_000, 1_000_000) == 0


def test_komissioner_svyazki_ст456():
    """НК ст. 456 п. 2: оборот у комиссионера только при сочетании условий."""
    assert T.commission_turnover('sale_for_principal', principal_nonresident_not_payer=True, is_goods=True) is True
    assert T.commission_turnover('sale_for_principal', principal_nonresident_not_payer=True, is_goods=False) is False
    assert T.commission_turnover('sale_for_principal', principal_nonresident_not_payer=False, is_goods=True) is False
    assert T.commission_turnover('sale_for_principal', nonresident_service_exception=True) is False
    assert T.commission_turnover('third_party_for_principal', nonresident_service_exception=True) is True
    assert T.commission_turnover('third_party_for_principal', nonresident_service_exception=False) is False
    assert T.commission_turnover('third_party_for_principal', principal_nonresident_not_payer=True) is False


def test_data_oborota_tovarov_ст460_п1():
    """НК ст. 460 п. 1, 2: помесячный вариант только при фактической передаче (конец месяца); без него дата по пп. 1) или 2)."""
    h, s, m, a = date(2026, 3, 5), date(2026, 3, 9), date(2026, 3, 12), date(2026, 3, 15)
    assert T.goods_turnover_date(True, handover_or_loading=h, monthly_option=True, actual_transfer=a) == date(2026, 3, 31)
    assert T.goods_turnover_date(True, handover_or_loading=h, monthly_option=True) == h
    assert T.goods_turnover_date(True, handover_or_loading=h, actual_transfer=a) == h
    assert T.goods_turnover_date(False, signed_doc=s, made_available=m) == s
    assert T.goods_turnover_date(False, made_available=m) == m


def test_data_oborota_uslug_ст460_п3_п6():
    """При нескольких датах: общее правило и железная дорога берут позднюю, нерезидент позднюю из подписанных, игровые раннюю из двух."""
    d1, d2 = date(2026, 2, 3), date(2026, 2, 20)
    assert T.service_turnover_date('general', signed_dates=[d1, d2]) == d2
    assert T.service_turnover_date('rail_docs', rail_dates=[d1, d2]) == d2
    assert T.service_turnover_date('nonresident', signed_dates=[d1, d2], accounting_date=date(2026, 2, 28)) == d2
    assert T.service_turnover_date('nonresident', accounting_date=date(2026, 2, 28)) == date(2026, 2, 28)
    assert T.service_turnover_date('bank_like', first_payment=d2, accounting_date=d1) == d1
    assert T.service_turnover_date('monthly', performed=d1) == date(2026, 2, 28)
