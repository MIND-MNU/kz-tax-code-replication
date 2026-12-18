"""А3-96 п. 2: НК ст. 578 п. 2, 3: оборонные земли во временном несельхозном использовании другими землепользователями, ставка не названа."""
import pytest

from nk.land import tax


def _p():
    return tax.Parcel('defense_other_use', 10, bonitet=30)


def test_category_listed():
    assert 'defense_other_use' in tax.CATEGORIES


def test_default_is_error():
    with pytest.raises(ValueError):
        tax.base_rate(_p())


def test_switch_industry_and_zero(monkeypatch):
    monkeypatch.setattr(tax, 'DEFENSE_OTHER_USE_AS', 'industry')
    assert tax.base_rate(_p()) == tax.industry_rate(30)
    assert round(10 * tax.base_rate(_p()), 2) == round(10 * tax.industry_rate(30), 2)
    monkeypatch.setattr(tax, 'DEFENSE_OTHER_USE_AS', 'zero')
    assert tax.base_rate(_p()) == 0.0


def test_agri_use_and_plain_defense_unchanged():
    assert tax.base_rate(tax.Parcel('defense', 10, bonitet=30)) == tax.industry_rate(30)
    assert tax.base_rate(tax.Parcel('defense_agri_use', 10, bonitet=30, zone='steppe')) == tax.bonitet_rate('steppe', 30)
