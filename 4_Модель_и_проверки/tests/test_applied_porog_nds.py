"""12.14 (подраздел 9.7): порог НДС 10 000 МРП и ставка 16%: ручной счёт против модуля nk.applied.porog_nds и свойства."""
import math

import pytest

from nk.applied.porog_nds.model import (Subekt, koef_k, lovushka, marzha_vybora_uproshchenki, mertvaya_zona, obryv, ostatki,
                                        platelshchik, porog, tochka_bezubytochnosti_sc)


def test_porogi_v_tenge():
    assert porog('2025') == 10_000 * 4325 == 43_250_000          # НК ст. 99 п. 4 пп. 2)
    assert porog('2017') == 20_000 * 4325 == 86_500_000          # НК 2017 ст. 82 п. 4 ч. 1


def test_obryv_b2c_bez_zakupok_ruchnoy():
    # 43 250 001 тг населению, цена прежняя: НДС = 43 250 001 x 16 / 116
    o = obryv(Subekt(0, 0.0, 0.0, 1.0))
    assert math.isclose(o['skachok_do_kpn'], 43_250_001 * 16 / 116)
    assert round(o['skachok_do_kpn']) == 5_965_517
    assert round(o['dolya_vyruchki'] * 100, 2) == 13.79
    o17 = obryv(Subekt(0, 0.0, 0.0, 1.0), '2017')
    assert round(o17['skachok_do_kpn']) == round(86_500_001 * 12 / 112) == 9_267_857


def test_yadro_i_formula_sovpadayut():
    x = Subekt(50_000_000, 0.3, 0.5, 0.8, 0.1)
    p = platelshchik(x)
    r = 0.16
    k_upl = r * (0.3 * 50e6 + 0.6 * 50e6 / 1.16) - 0.8 * 0.5 * 50e6 * r / 1.16
    assert math.isclose(p['k_uplate'], k_upl)
    assert math.isclose(p['nagruzka'], koef_k(0.3, 0.4, e=0.1) * 50e6)


def test_bezubytochnost_ne_zavisit_ot_stavki():
    for b in (0.0, 0.3, 0.7):
        sc = tochka_bezubytochnosti_sc(b)
        for kod in ('2017', '2025'):
            assert abs(koef_k(b, sc, kod)) < 1e-12


def test_monotonnost_skachka():
    # скачок убывает с долей B2B и с долей закупок с зачётом
    for kod in ('2017', '2025'):
        ks = [koef_k(b, 0.4, kod) for b in (0, 0.25, 0.5, 0.75, 1)]
        assert all(a > c for a, c in zip(ks, ks[1:]))
        ks = [koef_k(0.2, sc, kod) for sc in (0, 0.2, 0.4, 0.6)]
        assert all(a > c for a, c in zip(ks, ks[1:]))


def test_dolya_skachka_vyshe_v_2025():
    for b in (0, 0.5):
        for sc in (0, 0.2, 0.4):
            if koef_k(b, sc, '2017') > 0:
                assert koef_k(b, sc, '2025') > koef_k(b, sc, '2017')


def test_mertvaya_zona_ruchnoy():
    # маржа 10%, b = 0, s x c = 0,6: k = 0,16 / 1,16 x 0,4; R2 = 0,1 x 43 250 000 / (0,1 - k)
    k = 0.16 / 1.16 * 0.4
    assert math.isclose(mertvaya_zona(0.1, 0, 0.6), 0.1 * 43_250_000 / (0.1 - k))
    assert round(mertvaya_zona(0.1, 0, 0.6)) == 96_480_769
    assert round(mertvaya_zona(0.1, 0, 0.6, '2017')) == 151_375_000
    assert mertvaya_zona(0.05, 0, 0.6) is None and mertvaya_zona(0.05, 0, 0.6, '2017') is not None
    assert mertvaya_zona(0.1, 1.0, 0.2) == porog('2025')     # скачка нет: зоны нет


def test_pokupatel_neset_nds_skachka_net():
    for sc in (0, 0.4):
        assert obryv(Subekt(0, 0, sc, 1.0), '2025', 'buyer')['skachok_do_kpn'] <= 0


def test_vybor_uproshchenki():
    # m* = (0,04 - 0,8 k) / 0,2; при b = 1, s x c = 0: k = 0, m* = 20%
    assert math.isclose(marzha_vybora_uproshchenki(1.0, 0.0), 0.20)
    assert marzha_vybora_uproshchenki(0, 0) < 0                 # продавцу населению без закупок упрощёнка выгоднее при любой марже


def test_lovushka_ruchnoy():
    lv = lovushka(45_000_000, 40_000_000, 0.0, 0.6)
    assert math.isclose(lv['nds_k_uplate_v_god'], 0.16 / 1.16 * (40_000_000 - 24_000_000))
    assert round(lv['nds_k_uplate_v_god']) == 2_206_897 and round(lv['nagruzka_za_let']) == 8_827_586
    with pytest.raises(AssertionError):
        lovushka(43_250_000, 40_000_000, 0, 0.6)                 # ровно порог: учёта нет (ст. 101 п. 1)


def test_ostatki_ruchnoy():
    o = ostatki(20_000_000, 20_000_000)
    assert o['zachet_zapasy'] == 2_400_000 and o['nds_zapasy'] == 3_200_000 and o['sverh_zacheta_zapasy'] == 800_000
    assert o['sverh_zacheta_os'] == 0
    assert ostatki(20_000_000, variant_snr='A')['nds_zapasy'] == 0
    assert ostatki(20_000_000, variant_snr='B')['nds_zapasy'] == 3_200_000
    with pytest.raises(ValueError):
        ostatki(1, variant_snr='C')


def test_nevernye_dannye():
    with pytest.raises(ValueError):
        platelshchik(Subekt(1e6, 0.8, 0.1, 1.0, 0.5))
    with pytest.raises(ValueError):
        platelshchik(Subekt(1e6), bearer='x')
