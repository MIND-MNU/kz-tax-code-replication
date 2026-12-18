from nk.nds import exempt as E

P = (10, 15, 60, 100)


def test_list_and_sunset():
    assert len(E.EXEMPT_474) == 48
    assert E.is_exempt(11) and E.is_exempt(33, year=2028) and not E.is_exempt(33, year=2029) and not E.is_exempt(40, year=2028) and E.is_exempt(40, year=2027)
    assert not E.is_exempt(11, place_in_kz=False) and not E.is_exempt(23, condition_met=False)


def test_disabled_employer():
    assert E.is_exempt(7, periods=[P] * 5)
    assert not E.is_exempt(7, periods=[P] * 4) and not E.is_exempt(7, periods=[P] * 4 + [(9, 12, 60, 100)])
    assert not E.is_exempt(7, periods=[P] * 4 + [(10, 21, 60, 100)]) and not E.is_exempt(7, periods=[P] * 4 + [(10, 15, 40, 100)])
    assert not E.is_exempt(7, periods=[P] * 5, excise_goods=True)
    assert E.input_vat_offset_allowed(False) and not E.input_vat_offset_allowed(True)


def test_a105_long_term_contract_474_7():
    from nk.nds.exempt import disabled_employer_exempt
    good, bad = (24, 40, 600, 1000), (18, 40, 600, 1000)
    periods = [good, bad, good, good, good, good, good]
    assert disabled_employer_exempt(periods)
    assert not disabled_employer_exempt(periods, long_term_contract=True)


def test_audit2_b11_b12():
    assert E.is_exempt(7, periods=[P] * 5)
    bad = (9, 20, 60, 100)   # 45% в одном из периодов контракта
    assert E.is_exempt(7, periods=[P] * 4 + [P]) and not E.is_exempt(7, periods=[bad] + [P] * 6, long_term_contract=True)
    assert not E.is_exempt(9, on_exchange=False, special_party=False)        # слиток между двумя ТОО вне биржи: облагается
    assert E.is_exempt(9, on_exchange=True) and E.is_exempt(9, special_party=True) and not E.is_exempt(9, on_exchange=True, art_472_applies=True)
    assert E.is_exempt(8, free_of_charge=True, in_warranty_period=True, warranty_in_deal=True) and not E.is_exempt(8, free_of_charge=True, in_warranty_period=False, warranty_in_deal=True)
    assert E.is_exempt(29, materials_exempt_479=True, imported_by_seller=True, in_list=True) and not E.is_exempt(29, materials_exempt_479=True, in_list=True)
    assert E.is_exempt(36, bought_from_producer_no_vat=True, in_rep_list=True) and not E.is_exempt(36, in_rep_list=True)
    assert E.is_exempt(40, year=2027, seller_role='producer', in_list=True, materials_exempt=True)
    assert not E.is_exempt(40, year=2027, seller_role='representative', in_list=True, bought_no_vat=True)
    assert E.is_exempt(40, year=2027, seller_role='other', in_list=True, bought_no_vat=True, in_rep_list=True)
