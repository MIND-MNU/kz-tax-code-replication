"""12.T11б: проверка связей T11 с T9 (CEQ) и T7 (FARI). Фиксирует факты, на которых стоит docs/v4/t11b_proverka.md."""
import csv
import pathlib

from nk.applied.intl import ceq, fari

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _header():
    with open(ROOT / 'data' / 'results' / 'v3_nagruzka.csv', encoding='utf-8') as f:
        return next(csv.reader(f))


def test_populyaciya_imeet_imushchestvennye_nalogi_fizlic():
    # налог на имущество физлиц, земля при жилье и транспорт есть в популяции (колонки w2:), ИПН с имущества отдельно
    head = _header()
    assert {'w2:Имущество физлица', 'w2:Земля при жилье', 'w2:Транспорт физлица'} <= set(head)


def test_populyaciya_bez_pensionnyh_vyplat():
    cols = [c for c in _header() if any(s in c.lower() for s in ('выплат', 'трансф', 'пенс'))]
    assert cols == []


def test_ceq_schitaet_imushchestvennye_nalogi_fizlic():
    assert set(ceq.PROPERTY_HH) == {'w2:Имущество физлица', 'w2:Земля при жилье', 'w2:Транспорт физлица'}


def test_fari_produkty_bez_serebra_eksporta_i_gaza():
    assert fari.PRODUCTS == ('gold', 'copper', 'oil')


def test_fari_nefть_stupen_2027_po_russkomu_tekstu():
    # ст. 778 п. 1 пп. 2): до 10 000 000 т 29%, свыше 32%; обрыв у порога +3 п.п.
    assert fari.oil_ndpi_rate(20, 10_000_000) == 0.29
    assert fari.oil_ndpi_rate(20, 10_000_001) == 0.32
    assert fari.oil_ndpi_rate(20, 12_000_000) == 0.32
