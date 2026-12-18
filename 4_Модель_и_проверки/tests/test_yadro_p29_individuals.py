"""Пачка p29: nk/nonres/individuals.py::source_tax_individual (НК ст. 692, 682, 429 пп. 3), 848 п. 2 пп. 3))."""
import pytest
from nk.nonres.individuals import source_tax_individual as f

CAP = 8_500 * 4_325   # 36 762 500, НК ст. 682 п. 1 пп. 8)


def test_r2_3_3_pereklyuchatel():
    # А: нарастающим итогом: 100 000 сверх порога x 15% = 15 000; Б: к каждой выплате: 100 000 x 10% = 10 000
    assert f(100_000, 'art692_p3', ytd_before=CAP) == pytest.approx(15_000)
    assert f(100_000, 'art692_p3', ytd_before=CAP, threshold_reading='B') == pytest.approx(10_000)
    with pytest.raises(ValueError):
        f(100_000, 'art692_p3', threshold_reading='Б')


def test_astana_hub_do_2029():
    # ст. 429 пп. 3) действует до 01.01.2029 (ст. 848 п. 2 пп. 3)): 2028 налог 0, 2029: 1 000 000 x 10% = 100 000
    assert f(1_000_000, 'art692_p3', astana_hub_worker=True, year=2028) == 0
    assert f(1_000_000, 'art692_p3', astana_hub_worker=True, year=2029) == pytest.approx(100_000)


def test_astana_hub_tolko_dohod_rabotnika():
    # дивиденды работника: не доход работника, ст. 682 п. 1 пп. 5): 1 000 000 x 15% = 150 000
    assert f(1_000_000, 'art692_p3', astana_hub_worker=True) == 0
    assert f(1_000_000, 'other', astana_hub_worker=True, category='gain_dividend_interest_royalty') == pytest.approx(150_000)


def test_st693_p1_isklyuchen():
    assert f(1_000_000, 'art692_p3') == pytest.approx(100_000)
    assert f(1_000_000, 'art692_p3', directed_by_unregistered_nonresident=True) is None


def test_group_vne_perechnya():
    with pytest.raises(ValueError):
        f(1_000_000, 'art692')


def test_haven_i_dogovor_dlya_pp8():
    # ст. 682 п. 2: лицо льготного государства 20%: 200 000; ставка договора 5%: 50 000
    assert f(1_000_000, 'art692_p3', haven=True) == pytest.approx(200_000)
    assert f(1_000_000, 'art692_p3', treaty_rate=0.05) == pytest.approx(50_000)
