"""data/results/v5_varianty_pereklyuchateley.csv (tools/varianty_pereklyuchateley.py) равен свежему расчёту на четырёх строках.

Контроль (docs/v5/yadro/w1a_nds_eksport.md, строки 33, 44, 74): при неподтверждённом экспорте (16 % на весь оборот) НДС к уплате
по 1 000 субъектам 22,546 млрд тг; при подтверждённом экспорте и переносе превышения 11,628 млрд.
Р-39 (задание I9, решение владельца 10.12.2026): строка IP_CONTRIB_LOSS='after' при остальных умолчаниях; затронуты только ИП общего режима
с убытком прошлых лет (в популяции 28 из 181), нагрузка ниже умолчания (ОПВ и СО за себя падают больше, чем растёт ИПН).
"""
import importlib.util
import pathlib

import pandas as pd
import pytest

from nk import run as run1
from nk import total as total1
from nk import vat_pop
from nk.analysis import poisk

ROOT = pathlib.Path(__file__).resolve().parents[1]
CSV = ROOT / 'data' / 'results' / 'v5_varianty_pereklyuchateley.csv'


def _tool():
    spec = importlib.util.spec_from_file_location('varianty_pereklyuchateley', ROOT / 'tools' / 'varianty_pereklyuchateley.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope='module')
def svezhie():
    v = [('confirmed', 'carry', 'after'), ('unconfirmed', 'carry', 'after'), ('confirmed', 'refund', 'before'), ('confirmed', 'carry', 'after', 'after')]
    return _tool().build(v)


def test_csv_raven_svezhemu_raschetu(svezhie):
    d = pd.read_csv(CSV)
    # было 8 строк (три переключателя); с I9 девятая строка: Р-39 'after' при остальных умолчаниях
    assert len(d) == 9 and d.umolchanie.sum() == 1 and (d.ip_contrib_loss == 'after').sum() == 1
    key = ['vat_export', 'vat_excess', 'profit_basis', 'ip_contrib_loss']
    m = svezhie.merge(d, on=key, suffixes=('', '_csv'))
    assert len(m) == 4
    for c in svezhie.columns:
        if c in key:
            continue
        if pd.api.types.is_numeric_dtype(svezhie[c]) and not pd.api.types.is_bool_dtype(svezhie[c]):
            assert ((m[c] - m[c + '_csv']).abs() <= 0.01).all(), c
        else:
            assert (m[c] == m[c + '_csv']).all(), c


def test_kontrol_nds_eksport_ne_podtverzhden(svezhie):
    s = svezhie[svezhie.ip_contrib_loss == 'before'].set_index(['vat_export', 'vat_excess', 'profit_basis'])
    assert round(s.loc[('unconfirmed', 'carry', 'after'), 'nds_k_uplate'] / 1e9, 3) == 22.546     # запись w1a: 16 % на весь оборот
    assert round(s.loc[('confirmed', 'carry', 'after'), 'nds_k_uplate'] / 1e9, 3) == 11.628       # запись w1a: экспорт по нулевой ставке, перенос
    assert s.subektov_nagruzka.eq(1000).all()


def test_r39_posle_ubytka(svezhie):
    s = svezhie.set_index(['vat_export', 'vat_excess', 'profit_basis', 'ip_contrib_loss'])
    a, b = s.loc[('confirmed', 'carry', 'after', 'after')], s.loc[('confirmed', 'carry', 'after', 'before')]
    assert 0 < a.ip_contrib_zatronuto <= 28                       # только ИП общего режима с убытком прошлых лет
    assert a.ip_contrib_raznica < 0 and b.ip_contrib_raznica == 0 and b.ip_contrib_zatronuto == 0
    assert a.nagruzka_vsego - b.nagruzka_vsego == pytest.approx(a.ip_contrib_raznica)
    assert a.nagruzka_ip_general - b.nagruzka_ip_general == pytest.approx(a.ip_contrib_raznica)   # прочие формы не меняются


def test_pereklyuchateli_vozvrashcheny():
    # скрипт ядро не правит: значения переключателей модулей после расчёта прежние
    t = _tool()
    do = (total1.IP_CONTRIB_LOSS, run1.PROFIT_BASIS, vat_pop.VAT_EXPORT, vat_pop.VAT_EXCESS, poisk.VAT_MODE, poisk.IP_BASE, poisk.VAT_EXPORT, poisk.VAT_EXCESS)
    from nk.population.generator import subjects
    sub = subjects().head(20)
    t.burden('unconfirmed', 'refund', 'before', sub, contrib_loss='after')
    t.form_change('unconfirmed', 'refund', t.poisk_population().head(20))
    assert (total1.IP_CONTRIB_LOSS, run1.PROFIT_BASIS, vat_pop.VAT_EXPORT, vat_pop.VAT_EXCESS, poisk.VAT_MODE, poisk.IP_BASE, poisk.VAT_EXPORT, poisk.VAT_EXCESS) == do
