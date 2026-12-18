from nk.applied.intl import tci


def test_hundred_countries_and_identity():
    d = tci.load()
    assert len(d) == 100
    assert tci.tci_identity_violations(d) == []


def test_published_means_reproduced():
    # статья (раздел Results): средние подиндексов кода 0,43 и рамки 0,30
    m = tci.means(tci.load())
    assert round(m['code'], 2) == 0.43 and round(m['frame'], 2) == 0.30


def test_kazakhstan_values_and_rank():
    d = tci.load()
    k = d['Kazakhstan']
    assert (k['tci'], k['code'], k['frame']) == (0.42, 0.49, 0.35)
    assert tci.rank_desc(d, 'Kazakhstan', 'tci') == 17  # 16 стран сложнее
    assert k['tci'] > tci.means(d)['tci']


def test_waves_kz_and_means_2016_match_table():
    from nk.applied.intl import tci
    w = tci.load_waves()
    m16 = tci.wave_means(w, '2016')
    assert m16['n'] == 100
    assert round(m16['code'], 3) == 0.429 and round(m16['frame'], 3) == 0.304
    # средние 2016 из волн совпадают с таблицей 1 (округление до 0,01 по статье)
    t1 = tci.means(tci.load())
    assert abs(m16['code'] - t1['code']) < 0.005 and abs(m16['frame'] - t1['frame']) < 0.005
    assert round(tci.wave_tci(w, '2016')['Kazakhstan'], 3) == 0.416
    assert tci.wave_rank(w, '2016') == 24 and tci.wave_rank(w, '2016', digits=2) == 17


def test_waves_kz_series_2016_2024():
    from nk.applied.intl import tci
    w = tci.load_waves()
    exp = {'2016': (100, 0.416, 0.366), '2018': (58, 0.419, 0.376), '2020': (69, 0.333, 0.366),
           '2022': (64, 0.355, 0.371), '2024': (71, 0.453, 0.380)}
    for wave, (n, kz, mean) in exp.items():
        m = tci.wave_means(w, wave)
        assert m['n'] == n
        assert round(tci.wave_tci(w, wave)['Kazakhstan'], 3) == kz
        assert round(m['tci'], 3) == mean
    assert tci.wave_rank(w, '2024') == 14
    # 2016: код 13 из 15 подпоказателей выше среднего, audits ниже среднего
    kz = w[('Kazakhstan', '2016')]
    above = [p for (b, p), v in kz.items() if b == tci.BLOK_KOD and p and v > tci.sub_means(w, '2016', b, p)]
    assert len(above) == 13
    assert kz[(tci.BLOK_RAMKA, 'Audits')] < tci.sub_means(w, '2016', tci.BLOK_RAMKA, 'Audits')
