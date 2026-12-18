"""12.16: база НДПИ и рентный налог на экспорт (nk/applied/nedra_ndpi)."""
import math

import pytest

from nk.applied.nedra_ndpi import model as m
from nk.applied.nedra_ndpi import run
from nk.subsoil import rent_export
from nk.subsoil.ndpi_tables import PRICES, ROWS


def test_ruchnoy_raschet_nefti_2026():
    # 1 000 000 т x 7,3 барр./т x 69,14 долл. x 456,93 тг = 230 622 623 460 тг; 2026, добыча 1,5 млн т: НДПИ 9%, рентный 14% (до 70 долл.)
    v = 1_000_000 * 7.3 * 69.14 * 456.93
    r = m.oil_case(69.14, 2026, 1_500_000)
    assert math.isclose(r['стоимость'], v)
    assert math.isclose(r['НДПИ'], 0.09 * v) and math.isclose(r['рентный'], 0.14 * v)
    assert round(r['всего']) == 53_043_203_396


def test_2027_nдпи_plateshchik_ne_platit_rentnyy_napryamuyu():
    r = m.oil_case(69.14, 2027, 1_500_000)
    assert r['рентный'] == 0 and math.isclose(r['доля_НДПИ'], 0.37)


def test_treider_prochteniya_746():
    # 2027: прочтение А (по происхождению объёма) освобождает и экспорт трейдера, Б (ядро) - нет
    a = m.oil_case(69.14, 2027, 1_500_000, channel='trader', reading_746='A')
    b = m.oil_case(69.14, 2027, 1_500_000, channel='trader', reading_746='B')
    assert a['рентный'] == 0
    assert round(b['рентный']) == 32_287_167_284 and round(b['всего']) == 117_617_537_965
    # 2026: НДПИ-плательщик не исключён (ст. 835), прочтения совпадают; плательщик АНН - расходятся
    assert m.oil_case(69.14, 2026, 1_500_000, channel='trader', reading_746='B')['рентный'] == m.oil_case(69.14, 2026, 1_500_000)['рентный']
    assert m.oil_case(69.14, 2026, 1_500_000, producer='ant', channel='trader', reading_746='A')['рентный'] == 0
    assert m.oil_case(69.14, 2026, 1_500_000, producer='ant', channel='trader', reading_746='B')['рентный'] > 0
    with pytest.raises(ValueError):
        m.rent_taxable(1.0, 2027, 'ndpi', 'trader', 'C')


def test_shkala_2027_ravna_2026_plyus_14_plyus_749_do_110():
    # ст. 778 п. 1 пп. 2) = ставка 2026 года по строке (пп. 1)) + 14 п. п. + ставка ст. 749 по цене, при цене до 110 долл.
    from nk.subsoil.ndpi_hc import RATES_2026
    for (ub, rates), (_, r26) in zip(ROWS, RATES_2026):
        for p, r in zip(PRICES, rates):
            if p <= 110:
                assert r == r26 + 14 + round(rent_export.rate_for_price(p) * 100)


def test_obryv_40_01_v_oba_goda():
    for y in (2026, 2027):
        lo, hi = m.oil_case(40, y, 200_000), m.oil_case(40.01, y, 200_000)
        assert math.isclose(hi['доля_всего'] - lo['доля_всего'], 0.07)


def test_neft_baza_ne_zavisit_ot_ceny_sdelki_hrom_zavisit():
    rows = run.raznica_baz()
    assert len({r['нефть_НДПИ_и_рентный_тг'] for r in rows}) == 1
    hrom = [r['хром_НДПИ_тг'] for r in rows]
    assert all(a >= b for a, b in zip(hrom, hrom[1:]))           # монотонно не растёт со скидкой
    assert hrom[-1] == hrom[-2] == 17_321_302_440                  # граница себестоимость x 1,2 = 180 долл.


def test_hrom_svyazannyi_ruchnoy():
    # 1 000 000 т x 290 долл. x 456,93 = 132 509 700 000; 21,06% = 27 906 542 820; по 180 долл.: 17 321 302 440
    r = m.related_trader()
    assert round(r['НДПИ_рынок']) == 27_906_542_820 and round(r['НДПИ_связанному']) == 17_321_302_440
    assert round(r['экономия_НДПИ']) == 10_585_240_380 and round(r['экономия_после_КПН']) == 8_468_192_304
    assert r['роялти_рынок'] == r['роялти_связанному_ТЦ']         # ст. 793 п. 1: цена с учётом трансфертного ценообразования


def test_hrom_granica_sebestoimosti():
    # цена связанному ниже себестоимости x 1,2 не снижает базу ниже границы (ст. 780 п. 7)
    a = m.related_trader(related_price_usd=100.0)
    b = m.related_trader(related_price_usd=180.0)
    assert math.isclose(a['НДПИ_связанному'], b['НДПИ_связанному'])


def test_ruda_koncentrat():
    a = m.chrome_ore_base(2_000_000, yield_=0.5, reading='A')
    b = m.chrome_ore_base(2_000_000, yield_=0.5, reading='B')
    assert round(a['НДПИ']) == 55_813_085_640 and round(b['НДПИ']) == 27_906_542_820
    assert math.isclose(a['НДПИ'] / b['НДПИ'], 2.0)                # отношение 1 / выход
    assert math.isclose(b['НДПИ_к_выручке'], 0.2106)
    c = m.chrome_ore_base(1_000_000, yield_=1.0, reading='A')
    assert math.isclose(c['НДПИ'], m.chrome_ore_base(1_000_000, yield_=1.0, reading='B')['НДПИ'])   # без обогащения прочтения совпадают


def test_poteri_sverh_normy_uvelichivayut_bazu():
    a = m.chrome_ore_base(2_000_000, reading='B')
    b = m.chrome_ore_base(2_000_000, reading='B', losses_actual=140_000, losses_norm=100_000)
    assert math.isclose(b['база'] / a['база'], 2_040_000 / 2_000_000)


def test_monotonnost_nagruzki_po_cene_vnutri_stupeni():
    for y in (2026, 2027):
        xs = [m.oil_case(p, y, 1_500_000)['всего'] for p in (60.5, 61, 65, 69.14, 70)]
        assert all(a < b for a, b in zip(xs, xs[1:]))


def test_obshcheraspr():
    assert m.common_minerals(100_000, 'sedimentary') == 100_000 * 0.015 * 4325


def test_risunok_ryady_iz_csv():
    # рисунок 9.9 строится из docs/v4/nedra_ndpi/*.csv без пересчёта; ряд «через трейдера, прочтение Б» сверен с neft_treider.csv
    from nk.applied.nedra_ndpi import ris
    ceny, g26, g27, tr27 = ris.ryady()
    i = ceny.index(69.14)
    assert (g26[i], g27[i], tr27[i]) == (23.0, 37.0, 51.0)
    assert ris.brent_2025() == 69.14
