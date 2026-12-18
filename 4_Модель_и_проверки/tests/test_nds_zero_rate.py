import pytest
from nk.nds import zero_rate as Z


def test_export():
    assert Z.export_is_zero_rate(False, {'contract', 'declaration_with_marks', 'shipping_docs'})
    assert not Z.export_is_zero_rate(False, {'contract'}) and not Z.export_is_zero_rate(True, {'contract', 'declaration_with_marks', 'shipping_docs'})
    assert not Z.export_is_zero_rate(False, {'contract'}, electronic_declaration_notified=True)     # п. 4: товаросопроводительные остаются
    assert Z.export_is_zero_rate(False, {'contract', 'shipping_docs'}, electronic_declaration_notified=True)
    assert not Z.export_is_zero_rate(False, {'contract', 'shipping_docs'}, electronic_declaration_notified=True, further_export_after_tolling=True)
    assert Z.export_is_zero_rate(False, {'contract', 'shipping_docs', 'foreign_import_decl', 'foreign_change_decl'}, electronic_declaration_notified=True, further_export_after_tolling=True)
    assert Z.export_is_zero_rate(False, {'contract', 'declaration_with_marks'}, pipeline_or_power_line=True, act_of_acceptance=True)
    assert not Z.export_is_zero_rate(False, {'contract', 'declaration_with_marks'}, pipeline_or_power_line=True)
    assert not Z.export_is_zero_rate(False, {'contract', 'declaration_with_marks', 'shipping_docs'}, ip_object=True)


def test_transport_and_fuel():
    assert Z.intl_transport_kind(transit=True) and not Z.intl_transport_kind(transit=True, unified_docs=False) and not Z.intl_transport_kind()
    assert Z.intl_carrier_leg_is_international(True) and not Z.intl_carrier_leg_is_international(False)
    assert Z.intl_carrier_leg_is_international(False, True, True)
    assert Z.is_international_flight('KZ', 'DE') and not Z.is_international_flight('KZ', 'KZ', ('RU',)) and Z.is_international_flight('RU', 'RU', ('KZ',))
    assert Z.aircraft_fuel_is_zero_rate('airport', True, True) and not Z.aircraft_fuel_is_zero_rate('airport', False, True)


def test_gold_and_vat():
    assert Z.refined_gold_is_zero_rate(True, True, True) and not Z.refined_gold_is_zero_rate(True, False, True)
    assert Z.zero_rate_vat(1000, True) == 0 and Z.zero_rate_vat(1000, False) == pytest.approx(160)
    assert Z.zero_rate_applies('export_goods', True) and not Z.zero_rate_applies('export_goods', False)
    with pytest.raises(ValueError):
        Z.zero_rate_applies('x', True)


def test_a103_aircraft_docs():
    ok = {'contract', 'fuel_order', 'payment_doc'}
    assert Z.aircraft_fuel_is_zero_rate('airport', True, True, docs=ok)
    assert not Z.aircraft_fuel_is_zero_rate('airport', True, True, docs={'contract', 'payment_doc'})
    assert Z.aircraft_fuel_is_zero_rate('airport', True, True, docs={'contract', 'payment_doc'}, no_customs_clearance_flight=True) is False
    assert Z.aircraft_fuel_is_zero_rate('airport', True, True, docs={'contract', 'payment_doc', 'aviation_conclusion'}, no_customs_clearance_flight=True)
    assert Z.aircraft_fuel_is_zero_rate('airport', True, True, docs={'request', 'fuel_order', 'payment_doc'}, regular_flight=False)
    assert not Z.aircraft_fuel_is_zero_rate('airport', True, True, docs={'request', 'fuel_order', 'payment_doc'}, regular_flight=True)


def test_a104_subsoil_supplier():
    assert Z.subsoil_supplier_zero_rate(True, True, True, True)
    assert not Z.subsoil_supplier_zero_rate(True, False, True, True)       # нет сертификата происхождения
    assert not Z.subsoil_supplier_zero_rate(True, True, True, True, goods_in_contract_list=False)
    assert not Z.subsoil_supplier_zero_rate(True, True, True, True, docs={'contract'})
    assert Z.subsoil_supplier_zero_rate(True, True, True, True, goods_in_contract_list=True, docs={'contract', 'shipping_docs', 'receipt_docs'})


def test_periodic_declaring_needs_change_decl():
    from nk.nds.zero_rate import export_is_zero_rate as f
    base = {'contract', 'shipping_docs'}
    assert not f(False, base, electronic_declaration_notified=True, periodic_declaring=True)
    assert f(False, base | {'periodic_change_decl'}, electronic_declaration_notified=True, periodic_declaring=True)


def test_razvilki_r20_r21():
    docs = {'payment_doc', 'fuel_order'}
    kw = dict(docs=docs, regular_flight=False, force_majeure=True)
    assert not Z.aircraft_fuel_is_zero_rate('airport', True, True, **kw)
    assert Z.aircraft_fuel_is_zero_rate('airport', True, True, reading='B', **kw)
    assert not Z.refined_gold_is_zero_rate(False, True, True, refiner_owner=True)
    assert Z.refined_gold_is_zero_rate(False, True, True, refiner_owner=True, reading='B')
