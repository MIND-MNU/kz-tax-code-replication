from nk.analysis.semya_poln import silver_vs_gold, adopter_vs_birth_parent, divorce_gift_gain, notary_relatives, alimony_neutrality
from nk.ipn.reductions import social_deduction_full


def test_silver_vs_gold():
    r = silver_vs_gold()
    assert r['transport_both'] == 0.0 and r['transport_no_benefit'] == 16475.0
    assert r['diff_property'] == 12812.5 and r['property_silver'] == 26100.0


def test_adopter_readings():
    assert adopter_vs_birth_parent(reading='A')['ipn_gain_adopter'] == 381465.0
    assert adopter_vs_birth_parent(reading='B')['ipn_gain_adopter'] == 0.0
    assert social_deduction_full(adopted_under_18=1, adoption_reading='B', adopted_disabled=1) == 882 * 4325


def test_divorce_gift():
    r = divorce_gift_gain()
    assert r['basis_after_gift'] == 16_000_000.0 and r['gain_after_divorce_gift'] == 9_000_000.0 and r['tax_gift'] == 900_000.0 and r['diff'] == 400_000.0 and divorce_gift_gain(assessed_share=1.0)['diff'] == 0.0


def test_notary_and_alimony():
    n = notary_relatives()
    assert n['diff_real_estate'] == 8650.0 and n['diff_vehicle'] == 12975.0
    assert alimony_neutrality()['ipn_payer'] == alimony_neutrality()['ipn_payer_after_alimony']
