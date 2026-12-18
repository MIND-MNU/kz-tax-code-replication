"""А3-96 п. 1: НК ст. 576, зона вне п. 2 и 3 не считается молча по таблице п. 3."""
import pytest

from nk.land import tax


def test_listed_zones_unchanged():
    assert tax.bonitet_rate('steppe', 50) == 193
    assert tax.bonitet_rate('desert', 50) == 96.5
    assert tax.bonitet_rate('dry_steppe', 50) == 193
    assert tax.bonitet_rate('foothill_desert', 50) == 96.5


def test_unlisted_zone_is_error_by_default():
    with pytest.raises(ValueError):
        tax.bonitet_rate('forest_steppe', 50)


def test_unlisted_zone_switch(monkeypatch):
    monkeypatch.setattr(tax, 'UNLISTED_ZONE_AS', 'desert')
    assert tax.bonitet_rate('forest_steppe', 50) == 96.5
    monkeypatch.setattr(tax, 'UNLISTED_ZONE_AS', 'steppe')
    assert tax.bonitet_rate('forest_steppe', 50) == 193


def test_example_parcel_difference_is_twofold(monkeypatch):
    # участок 100 га, балл 50: по п. 2 19 300 тг, по таблице п. 3 9 650 тг
    assert 100 * tax.bonitet_rate('steppe', 50) == 19300
    assert 100 * tax.bonitet_rate('desert', 50) == 9650
