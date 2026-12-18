"""Е4-14, пачка 3 (С-6, доля исполнителя 4): строки таблицы A № 27, 35, 51, 83, 123: развилки Р3.9-A35, Р3.9-A123, ссылка на Р3.9-44 и два отклонения."""
from datetime import date
from pathlib import Path

import pytest

from nk.admin.registration import registration_deadline
from nk.kpn.deduct_interest import paid_obligation_deduction
from nk.nds.credit import credit_period_date
from nk.subsoil.ndpi_min import COST_UPLIFT, value, weighted_sale_price

R = Path(__file__).resolve().parents[1]


def _txt(n):
    return (R / "sources" / "nk" / f"st_{n:04d}.txt").read_text(encoding="utf-8")


def test_a123_mixed_ore_internal_transfer_two_readings():
    # НК ст. 780 п. 3 пп. 2), п. 7: реализовано 60 т по 150 000, передано подразделению 40 т, себестоимость 100 000 за тонну
    price = weighted_sale_price([(60, 150_000)], cost_per_unit=100_000)
    assert price == 150_000 and COST_UPLIFT == 1.2
    a = value('mixed', 60, price=price) + value('mixed', 40, price=100_000 * COST_UPLIFT)
    b = value('mixed', 100, price=price)
    assert a == 13_800_000 and b == 15_000_000 and b - a == 1_200_000
    t = _txt(780)
    assert "увеличенной на 20 процентов" in t
    assert "Средневзвешенная цена реализации применяется недропользователем ко всему облагаемому объему полезных ископаемых" in t


def test_a35_notice_deadline_only_before_start():
    # НК ст. 104 п. 5: три рабочих дня до события; для прекращения отдельного вида в ядре нет
    assert registration_deadline('activity_notice', date(2026, 6, 15)) == date(2026, 6, 10)
    with pytest.raises(Exception):
        registration_deadline('activity_termination_notice', date(2026, 6, 15))
    assert "не позднее трех рабочих дней до начала осуществления отдельного вида деятельности" in _txt(104)
    assert "до прекращения" not in _txt(104) and "до прекращения" not in _txt(105)


def test_a51_vat_correction_never_exceeds_payment():
    # НК ст. 265 п. 1 ч. 2, ст. 485 п. 2, 5: корректировка равна НДС в составе выплаты, поэтому выплата за вычетом корректировки положительна
    assert "в размере, соответствующем сумме оплаты" in _txt(485)
    for rate in (0.0, 0.05, 0.10, 0.12, 0.16):
        paid = 1_160_000.0
        corr = paid * rate / (1 + rate)
        assert corr < paid and paid_obligation_deduction(paid, corr) == pytest.approx(paid - corr)
    assert paid_obligation_deduction(1_160_000, 160_000) == 1_000_000


def test_a83_exception_returns_to_general_rule():
    # НК ст. 481 п. 1: общее правило части первой: период даты получения; вида для исправленного счёта-фактуры в ядре нет
    t = _txt(481)
    assert "учитывается в том налоговом периоде, на который приходится дата получения товаров, работ, услуг" in t
    assert "за исключением случаев, когда даты совершения оборота" in t
    assert credit_period_date('domestic', receipt=date(2026, 5, 20)) == date(2026, 5, 20)
