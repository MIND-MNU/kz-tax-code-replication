"""В3-12 (запуск 35, исполнитель 7): развилка Р3.5-12 (Н3.5-40) по обороту между порогом и подачей заявления о постановке на учёт по НДС.
Свойства обоих вариантов: линейность по обороту, неотрицательность; вариант A штрафует весь оборот (КоАП ст. 275 ч. 5) независимо от срока подачи;
вариант B при подаче в срок переносит оборот в НДС (16%) без штрафа; при опоздании штраф по обоим вариантам, НДС нет."""
import pytest

from nk.nds.registration_window import turnover_before_registration

TURNOVERS = [0.0, 1.0, 5e5, 3.7e7, 1e9]


@pytest.mark.parametrize('reading', ['A', 'B'])
@pytest.mark.parametrize('filed_in_time', [True, False])
def test_non_negative_and_linear_in_turnover(reading, filed_in_time):
    for t in TURNOVERS:
        r = turnover_before_registration(t, filed_in_time, reading)
        assert r['vat'] >= 0 and r['fine'] >= 0
        assert r['vat'] + r['fine'] == pytest.approx((0.16 if reading == 'B' and filed_in_time else 0.15) * t)


def test_reading_a_fines_whole_turnover_even_when_filed_in_time():
    r = turnover_before_registration(1e7, filed_in_time=True, reading='A')
    assert r == {'vat': 0.0, 'fine': pytest.approx(1.5e6)}


def test_reading_b_in_time_moves_turnover_to_vat_without_fine():
    r = turnover_before_registration(1e7, filed_in_time=True, reading='B')
    assert r == {'vat': pytest.approx(1.6e6), 'fine': 0.0}


def test_late_filing_fined_under_both_readings_without_vat():
    for reading in ('A', 'B'):
        r = turnover_before_registration(1e7, filed_in_time=False, reading=reading)
        assert r == {'vat': 0.0, 'fine': pytest.approx(1.5e6)}
