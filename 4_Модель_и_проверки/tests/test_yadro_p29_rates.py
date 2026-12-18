"""Пачка p29: nk/nonres/rates.py (НК ст. 679 п. 1, ст. 682, ст. 692 п. 3, ст. 693)."""
import pytest
from nk.nonres.rates import category_of_679 as c


@pytest.mark.parametrize('pp', [23, 25, 26, 27, 29, 30])
def test_dohody_st692_p3(pp):
    # ст. 692 п. 3: трудовой договор, гонорары органа управления, надбавки, материальная выгода от работодателя, пенсионный аннуитет, выплаты НПФ: ставка ст. 682 п. 1 пп. 8)
    assert c(pp) == 'art693_p3'


def test_prochie_20():
    assert c(31) == 'other' and c(33) == 'other' and c(38) == 'other'


def test_immigrant_r2_3_4():
    assert c(24) == 'other'
    assert c(24, immigrant_reading='B') == 'art693_p3'


def test_pif_dividend():
    # ст. 682 п. 1 пп. 6): доля в «капитале юридического лица – резидента, выплачивающего дивиденды»; дивиденд ПИФ: пп. 5) 15%
    assert c(12, share_25=True) == 'dividend_25'
    assert c(12, share_25=True, pif_dividend=True) == 'gain_dividend_interest_royalty'


def test_st693_napravlennyj():
    # ст. 693 п. 1, 3: материальная выгода от не-работодателя у направленного иностранца по ставке пп. 8)
    assert c(28) == 'other'
    assert c(28, directed_art693=True) == 'art693_p3'


def test_zashchita():
    with pytest.raises(ValueError):
        c(40)
    with pytest.raises(ValueError):
        c(12, share25=True)
    with pytest.raises(ValueError):
        c(24, immigrant_reading='Б')


from nk.nonres.rates import _tiered, tax_at_source as t

CAP8 = 8_500 * 4_325   # 36 762 500


def test_tiered_dolya_kazhdogo():
    # ст. 693 п. 3: 80 000 000 на двоих по 40 000 000: 2 x (3 676 250 + 3 237 500 x 15%) = 2 x 4 161 875 = 8 323 750
    assert _tiered(80_000_000, 8_500, 0.10, 0.15, 4325) == pytest.approx(CAP8 * 0.10 + (80_000_000 - CAP8) * 0.15)   # 10 161 875
    assert _tiered(80_000_000, 8_500, 0.10, 0.15, 4325, persons=2) == pytest.approx(8_323_750)


def test_tiered_narastayushchij():
    # вторая выплата 30 000 000 после 10 000 000: налог за год 4 161 875 минус 1 000 000 = 3 161 875
    assert _tiered(30_000_000, 8_500, 0.10, 0.15, 4325) == pytest.approx(3_000_000)
    assert _tiered(30_000_000, 8_500, 0.10, 0.15, 4325, ytd_before=10_000_000) == pytest.approx(3_161_875)


def test_astana_tolko_akcii_i_dividendy():
    # ст. 682 п. 3: 5% только приросту акций, долей и дивидендам; роялти от того же лица 15%
    assert t('gain_dividend_interest_royalty', 1_000_000, 4325, False, True) == pytest.approx(50_000)
    assert t('gain_dividend_interest_royalty', 1_000_000, 4325, False, True, astana_shares_or_dividends=False) == pytest.approx(150_000)


def test_dogovor_pravo():
    # ст. 682 п. 1 посл. часть, ст. 22 п. 5: договор 0% к дивидендам участника ст. 17: 0; договор 3% к перевозке: 30 000; договор 10% выше 5% Кодекса: 50 000
    assert t('dividend_25', 1_000_000, 4325, False, False, False, 2026, 0.0) == 0
    assert t('dividend_25', 1_000_000, 4325, False, True, False, 2026, 0.0) == 0
    assert t('carriage', 1_000_000, 4325, False, False, False, 2026, 0.03) == pytest.approx(30_000)
    assert t('carriage', 1_000_000, 4325, False, False, False, 2026, 0.10) == pytest.approx(50_000)


def test_dividend_25_narastayushchij():
    # 230 000 МРП = 994 750 000; налог(1 200 000 000) = 49 737 500 + 205 250 000 x 15% = 80 525 000; минус налог(600 000 000) 30 000 000 = 50 525 000
    assert t('dividend_25', 600_000_000) == pytest.approx(30_000_000)
    assert t('dividend_25', 600_000_000, ytd_before=600_000_000) == pytest.approx(50_525_000)
