import pytest
from datetime import date
from nk.gambling import tax as G

M = 4325


def test_payer():
    assert G.is_payer(True, 'casino') and not G.is_payer(False, 'casino') and not G.is_payer(True, 'lottery')


def test_rates():
    assert G.monthly_tax('game_table') == 1660 * M and G.monthly_tax('slot_machine') == 60 * M
    assert G.monthly_tax('totalizator_desk') == 300 * M and G.monthly_tax('totalizator_electronic_desk') == 4000 * M
    assert G.monthly_tax('bookmaker_desk') == 300 * M and G.monthly_tax('bookmaker_electronic_desk') == 3000 * M
    assert G.quarter_tax('slot_machine') == 3 * 60 * M


def test_month_fraction_cliff():
    assert G.month_fraction(15, 'commissioned') == 1.0 and G.month_fraction(16, 'commissioned') == 0.5
    assert G.month_fraction(15, 'retired') == 0.5 and G.month_fraction(16, 'retired') == 1.0
    # ввод 15 числа первого месяца: 3 месяца; 16 числа: 2,5 месяца
    assert G.quarter_tax('game_table', commission=(1, 15)) == 3 * 1660 * M
    assert G.quarter_tax('game_table', commission=(1, 16)) == 2.5 * 1660 * M
    assert G.quarter_tax('game_table', retirement=(3, 15)) == 2.5 * 1660 * M
    assert G.quarter_tax('game_table', retirement=(3, 16)) == 3 * 1660 * M
    assert G.quarter_tax('game_table', commission=(2, 20)) == 1.5 * 1660 * M


def test_same_month():
    # введён 10 числа и выбыл 20 числа одного месяца: 1 - 1 + 1 = 1 доля (по п. 2: ввод до 15 полная ставка, выбытие после 15 полная ставка)
    assert G.quarter_tax('slot_machine', commission=(1, 10), retirement=(1, 20)) == 1.0 * 60 * M
    # введён 20 и выбыл 25: 0,5 - 1 + 1 = 0,5
    assert G.quarter_tax('slot_machine', commission=(1, 20), retirement=(1, 25)) == 0.5 * 60 * M


def test_dates():
    d = G.period_end_dates(2026, 1)
    assert d['declaration'] == date(2026, 5, 15) and d['payment'] == date(2026, 5, 25)
    d4 = G.period_end_dates(2026, 4)
    assert d4['declaration'] == date(2027, 2, 15) and d4['payment'] == date(2027, 2, 25)
