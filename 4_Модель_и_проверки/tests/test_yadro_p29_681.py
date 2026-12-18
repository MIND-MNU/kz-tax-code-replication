"""Пачка p29: nk/nonres/exemptions.py::not_taxed_681 (НК ст. 681, sources/nk/st_0681.txt)."""
import pytest
from nk.nonres.exemptions import not_taxed_681 as n


def test_pp1_pokupatel_nerezident():
    # НК ст. 681 пп. 1): «оплаченные при их покупке покупателями-резидентами»: покупатель-нерезидент не освобождается
    assert n('1', accrued_interest_paid_by_resident_buyer=True) is True
    assert n('1', accrued_interest_paid_by_resident_buyer=True, buyer_resident=False) is False


def test_pp3_ne_po_edinoj_sisteme():
    # НК ст. 681 пп. 3): нефть, транспортируемая «по единой трубопроводной системе за пределы» РК
    assert n('3', crude_quality_adjustment_pipeline_export=True) is True
    assert n('3', crude_quality_adjustment_pipeline_export=True, via_unified_pipeline_abroad=False) is False


def test_pp8_abz2_lyuboj_dohod_ot_aoo():
    # НК ст. 681 пп. 8) абз. 2: доход, полученный от АОО, без условия о виде работ
    assert n('8', payer='aoo_services', activity_by_art15_p2_pp9=True) is True
    assert n('8', payer='aoo_services', activity_by_art15_p2_pp9=False) is True
    assert n('8', payer='aoo') is True


def test_pp8_nko_ne_primenyaet_329():
    # НК ст. 681 пп. 8) абз. 3: НКО, «применяющей положения статьи 329»
    assert n('8', payer='nko_of_aoo') is True
    assert n('8', payer='nko_of_aoo', nko_applies_329=False) is False


def test_pp8_poluchatel_fizlico():
    # НК ст. 681 пп. 8): «доход юридического лица – нерезидента»
    assert n('8', payer='aoo', payee_legal_entity=False) is False
    assert n('8', payer='aifc', payee_legal_entity=False) is False


def test_pp8_payer_vne_perechnya():
    with pytest.raises(ValueError):
        n('8', payer='школа', activity_by_art15_p2_pp9=True)
    assert n('8', payer='') is False


def test_pp13_reading_vne_perechnya():
    kw = dict(payer_astana_hub=True, payee_legal_entity=True, payee_haven=False, for_priority_ict=True, year=2029)
    assert n('13', reading='B', **kw) is False
    assert n('13', reading='A', **kw) is True
    with pytest.raises(ValueError):
        n('13', reading='Б', **kw)
