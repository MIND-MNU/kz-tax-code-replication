"""12.15 (9.8): роялти нерезиденту: ручной расчёт против модуля nk.applied.royalti_is и свойства."""
import math
from dataclasses import replace

import pytest

from nk.applied.royalti_is.model import scheme, Params, variants, SCHEMES, wht_royalty

P = Params()


def tot(name, p=P):
    return scheme(name, p)['нагрузка_РК']


def test_hand_rates_royalty():
    # НК ст. 682 п. 1 пп. 5): 15%; п. 2: 20%; договор 10% (ст. 12 п. 2 пяти конвенций): 1 000 000 -> 150 000, 200 000, 100 000
    assert scheme('nerezident')['налог_у_источника'] == 150_000
    assert scheme('lgotnoe')['налог_у_источника'] == 200_000
    assert scheme('dogovor')['налог_у_источника'] == 100_000
    # территория из перечня в государстве с договором: меньшая из ставок (Р3.9-К682 вариант А)
    assert scheme('lgotnoe_dogovor_vzaimosv')['налог_у_источника'] == 100_000


def test_hand_264_cap():
    # ст. 264 п. 1: вычет не более 3% от 10 000 000 = 300 000; не вычитается 700 000; КПН 20% = 140 000; всего 200 000 + 140 000
    r = scheme('lgotnoe_vzaimosv')
    assert r['невычитаемая_часть'] == 700_000 and math.isclose(r['КПН_покупателя_сверх'], 140_000) and math.isclose(r['нагрузка_РК'], 340_000)


def test_vat_reverse_charge_and_credit():
    r = scheme('nerezident')       # ст. 459 п. 2 пп. 4), ст. 454 п. 1, ст. 502 п. 4: 160 000; ст. 480 п. 7 пп. 2): в зачёт
    assert math.isclose(r['НДС_начислен'], 160_000) and r['НДС_затрата'] == 0
    r = scheme('pokupatel_ne_nds_nerezident')   # ст. 454 п. 1: покупатель не плательщик НДС -> оборота нет
    assert r['НДС_начислен'] == 0
    r = scheme('pokupatel_ne_nds_rezident')     # счёт резидента с НДС 16%, зачёта нет
    assert math.isclose(r['НДС_затрата'], 160_000)


def test_n4_15_3_gap_160000():
    # Н4.15-3: покупатель не плательщик НДС: НДС-затрата у отечественного лицензиара больше на 160 000
    assert scheme('pokupatel_ne_nds_rezident')['НДС_затрата'] - scheme('pokupatel_ne_nds_nerezident')['НДС_затрата'] == pytest.approx(160_000)
    a = scheme('ip_ne_nds_ploshchadka', replace(P, ip_as_individual_826=True))['НДС_затрата']
    b = scheme('ip_ne_nds_ploshchadka', replace(P, ip_as_individual_826=False))['НДС_затрата']
    assert a == pytest.approx(160_000) and b == 0


def test_n4_15_1_vessel_reversal():
    # НК 2025: без экипажа 20% (аренда, ст. 679 п. 1 пп. 16)), с экипажем роялти 15%; НК 2017: наоборот
    assert tot('sudno_bez_ekipazha') == pytest.approx(200_000) and tot('sudno_bez_ekipazha_2017') == pytest.approx(150_000)
    assert tot('sudno_s_ekipazhem') == pytest.approx(150_000) and tot('sudno_s_ekipazhem_2017') == pytest.approx(200_000)
    assert tot('sudno_s_ekipazhem', replace(P, crew_reading='B')) == pytest.approx(50_000)


def test_n4_15_2_software_forms():
    # слитно 15% от 1 000 000; раздельно 15% от 700 000 = 105 000, сопровождение за рубежом освобождено (ст. 681 пп. 5)); как пп. 3) +60 000
    assert tot('paket_po_slitno') == pytest.approx(150_000)
    assert tot('paket_po_razdelno') == pytest.approx(105_000)
    assert tot('paket_po_razdelno', replace(P, support_kind='pp3')) == pytest.approx(165_000)
    assert tot('polnoe_otchuzhdenie') == 0 and tot('usluga_za_rubezhom') == 0 and tot('konsult_za_rubezhom') == pytest.approx(200_000)


def test_astana_hub_zero():
    assert tot('astana_hub') == 0


@pytest.mark.parametrize('a', [1.0, 1_000.0, 1_000_000.0, 50_000_000.0])
def test_monotone_and_linear(a):
    # налог у источника линеен по выплате, ставка не зависит от суммы (у роялти шкалы нет)
    for s in ('nerezident', 'dogovor', 'lgotnoe'):
        r1 = scheme(s, replace(P, amount=a))['налог_у_источника']
        r2 = scheme(s, replace(P, amount=2 * a))['налог_у_источника']
        assert math.isclose(r2, 2 * r1)


def test_treaty_never_raises_tax():
    for t in (0.0, 0.05, 0.10, 0.15, 0.25):
        assert wht_royalty(1_000_000, treaty=t) <= wht_royalty(1_000_000) + 1e-9


def test_264_cap_boundary():
    # предел 3%: при доходе 33 333 333,33 и выше вычет полный
    for ti, nd in ((5_000_000, 850_000), (10_000_000, 700_000), (100_000_000, 0)):
        assert scheme('lgotnoe_vzaimosv', replace(P, payer_taxable_before_264=ti))['невычитаемая_часть'] == pytest.approx(nd)


def test_licensor_margin_boundary_vs_nonresident():
    # вывод «резидент легче нерезидента без договора» держится при доле прибыли до 75%, на 75% равенство
    assert tot('rezident', replace(P, licensor_margin=0.75)) == pytest.approx(tot('nerezident'))
    assert tot('rezident', replace(P, licensor_margin=0.2)) < tot('nerezident') < tot('rezident', replace(P, licensor_margin=1.0))


def test_all_schemes_run_and_bad_switch():
    assert len([scheme(s) for s in SCHEMES]) == len(SCHEMES) and variants()
    with pytest.raises(ValueError):
        scheme('sudno_s_ekipazhem', replace(P, crew_reading='C'))
