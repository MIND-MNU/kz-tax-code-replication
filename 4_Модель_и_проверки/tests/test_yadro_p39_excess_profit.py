"""Пачка p39: налог на сверхприбыль (nk/subsoil/excess_profit.py), правки по карточкам перепроверки."""
from datetime import date

import pytest

from nk.subsoil.excess_profit import distribute, gross_income, kpn_on_contract, payment_due, tax, tax_period


# --- tax: НК ст. 799 п. 2 ---
def test_tax_keeps_payer_case():
    # НК ст. 807, 808: части 25, 5, 10, 10, 10, 10, 130; налог 0,5 + 2 + 3 + 4 + 5 + 78 = 92,5
    assert tax(200, 100)['tax'] == pytest.approx(92.5)


@pytest.mark.parametrize('kw', [dict(solid_only=True), dict(contract_art755_stable=True), dict(underground_structures=True)])
def test_tax_not_payer_art799_p2(kw):
    # НК ст. 799 п. 2 пп. 1)-3): плательщика нет, налог 0
    r = tax(200, 100, **kw)
    assert r['tax'] == 0.0 and r['parts'] == [0.0] * 7


# --- gross_income: НК ст. 803 п. 1 ---
def test_gross_income_keeps_split_inputs():
    # прочий СГД 5 000 000 + полная стоимость выбытия по ст. 244 3 000 000 = 8 000 000
    assert gross_income(5_000_000, 3_000_000, 0.0, True, 0.0, False, 'A') == 8_000_000


def test_gross_income_excludes_art244_left_in_sce():
    # НК ст. 803 п. 1, 2: СГД 6 000 000 с доходом ст. 244 1 000 000; полная стоимость 3 000 000: 6 000 000 - 1 000 000 + 3 000 000 = 8 000 000
    assert gross_income(6_000_000, 3_000_000, 0.0, True, 0.0, False, 'A', art244_297_in_sce=1_000_000) == 8_000_000


# --- tax_period: НК ст. 809 п. 2 ---
def test_tax_period_a_before_entry_into_force():
    # заключён 20.12.2026, в силу 15.01.2028: за 2027 год контракт не действует, периода нет
    assert tax_period(date(2028, 1, 15), None, 2027, date(2026, 12, 20), 'A') is None
    # за 2028 год (не год заключения) по варианту А полный календарный год
    assert tax_period(date(2028, 1, 15), None, 2028, date(2026, 12, 20), 'A') == (date(2028, 1, 1), date(2028, 12, 31))


def test_tax_period_a_keeps_next_year_case():
    assert tax_period(date(2027, 1, 15), None, 2027, date(2026, 12, 20), 'A') == (date(2027, 1, 1), date(2027, 12, 31))


# --- distribute: НК ст. 807 п. 2 пп. 3) ---
def test_distribute_negative_net_level1():
    # чистый доход -10 меньше предела уровня 1 (25): часть уровня 1 = -10, сумма частей = чистому доходу
    parts = distribute(-10, 100)
    assert parts == [-10, 0, 0, 0, 0, 0, 0] and sum(parts) == -10


def test_distribute_keeps_positive():
    assert distribute(10, 100) == [10, 0, 0, 0, 0, 0, 0]
    assert distribute(200, 100) == pytest.approx([25, 5, 10, 10, 10, 10, 130])


# --- kpn_on_contract: НК ст. 337, 339, 341, 342 ---
def test_kpn_charity_cap_4_percent():
    # ст. 337 п. 1 пп. 2): не более 4% от 1 000 000 = 40 000; (1 000 000 - 40 000) x 20% = 192 000
    assert kpn_on_contract(1_000_000, 100_000, 0, 0.2, 'B', art337_kind='charity') == pytest.approx(192_000)
    assert kpn_on_contract(1_000_000, 40_000, 0, 0.2, 'B', art337_kind='charity') == pytest.approx(192_000)


def test_kpn_charity_cap_3_percent_monitored():
    # ст. 337 п. 1 пп. 1): мониторинг крупных: 3% = 30 000; (1 000 000 - 30 000) x 20% = 194 000
    assert kpn_on_contract(1_000_000, 40_000, 0, 0.2, 'B', art337_kind='charity', monitored=True) == pytest.approx(194_000)


def test_kpn_lease_cap_50_percent():
    # ст. 337 п. 2 пп. 1): не более 50% дохода = 500 000; (1 000 000 - 500 000) x 20% = 100 000
    assert kpn_on_contract(1_000_000, 600_000, 0, 0.2, 'B', art337_kind='lease') == pytest.approx(100_000)


def test_kpn_loss_keeps_default():
    # (1 000 000 - 100 000) x 20% = 180 000
    assert kpn_on_contract(1_000_000, 0, 100_000, 0.2, 'B') == pytest.approx(180_000)
    assert kpn_on_contract(1_000_000, 0, 100_000, 0.2, 'B', loss_age=10) == pytest.approx(180_000)


@pytest.mark.parametrize('kw', [dict(loss_age=11), dict(bank_subsidiary=True), dict(loss_kind='securities'), dict(loss_kind='derivative')])
def test_kpn_loss_not_carried(kw):
    # ст. 339 п. 1 (десять периодов), п. 2 (дочерняя банка), ст. 341 п. 6 и 342 п. 2 (нет дохода того же вида): налог 1 000 000 x 20% = 200 000
    assert kpn_on_contract(1_000_000, 0, 100_000, 0.2, 'B', **kw) == pytest.approx(200_000)


def test_kpn_loss_same_kind_gain():
    # ст. 341 п. 6: убыток 100 000 по ценным бумагам при приросте того же вида 60 000: компенсируется 60 000; (1 000 000 - 60 000) x 20% = 188 000
    assert kpn_on_contract(1_000_000, 0, 100_000, 0.2, 'B', loss_kind='securities', same_kind_gain=60_000) == pytest.approx(188_000)


def test_kpn_switch_values():
    with pytest.raises(ValueError):
        kpn_on_contract(1_000_000, art337_kind='charty')
    with pytest.raises(ValueError):
        kpn_on_contract(1_000_000, loss_kind='other')


# --- payment_due: НК ст. 810, 64 п. 2, 74 п. 3 ---
def test_payment_due_keeps_workday():
    # 10.04.2026 пятница
    assert payment_due(2025) == date(2026, 4, 10)


def test_payment_due_moved_from_saturday():
    # 10.04.2027 суббота -> понедельник 12.04.2027 (ст. 64 п. 2 ч. 2)
    assert payment_due(2026) == date(2027, 4, 12)


def test_payment_due_switch_a139():
    # 2028 год: 31.03.2029 суббота; А: 10.04.2029 (вторник); Б: 02.04.2029 + 10 = 12.04.2029
    assert payment_due(2028) == date(2029, 4, 10)
    assert payment_due(2028, reading_a139='B') == date(2029, 4, 12)
    with pytest.raises(ValueError):
        payment_due(2028, reading_a139='Б')


def test_payment_due_liquidation():
    # ст. 74 п. 3: отчётность 15.01.2026 + 10 = 25.01.2026 воскресенье -> 26.01.2026
    assert payment_due(2025, liquidation_report_date=date(2026, 1, 15)) == date(2026, 1, 26)
