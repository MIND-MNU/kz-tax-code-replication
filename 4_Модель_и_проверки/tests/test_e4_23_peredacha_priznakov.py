"""Е4-23 (аудит 5, запуск 15): признаки популяции доходят до ядра.
1) nk/run.py::person_burden передаёт инвалидность работника в total.worker (раньше только у самозанятых и ИП).
   НК ст. 404 п. 1 пп. 1): «5000-кратный размер месячного расчетного показателя ... является лицом с инвалидностью первой, второй группы»;
   пп. 2): «882-кратный размер ... лицом с инвалидностью третьей группы»; Закон об ОСМС ст. 26 п. 1 пп. 12) «лица с инвалидностью»,
   ст. 27 п. 3 пп. 1) «От уплаты отчислений освобождаются работодатели за: 1) лиц, указанных в подпунктах 1), 5), 7), 11), 12) и 13) пункта 1 статьи 26».
Числа посчитаны вручную: МРП 4 325, зарплата 300 000 в месяц, ОПВ 10 % = 30 000, ВОСМС 2 % = 6 000, базовый вычет 30 МРП = 129 750."""
from types import SimpleNamespace
import pandas as pd
import pytest
from nk import run, total
from nk.analysis import nagruzka


def _row(**kw):
    d = dict(status='worker', income_month=300_000.0, disability_group=None, property_gain=0.0, property_held_years=0.0, dividends_year=0.0,
             scholarship_year=0.0, pension_year=0.0, side_status='', side_income_month=0.0)
    d.update(kw)
    return SimpleNamespace(**d)


def test_rabotnik_bez_invalidnosti_ruchnoy_schet():
    b = run.person_burden(_row())
    assert b['tax:ИПН'] == pytest.approx((300_000 - 30_000 - 6_000 - 129_750) * 0.10 * 12)     # 161 100
    assert b['tax:ВОСМС'] == pytest.approx(72_000) and b['tax:ООСМС'] > 0


def test_rabotnik_inv12_vychet_5000_mrp_i_osms():
    """Падал до правки: ИПН был 161 100, ВОСМС 72 000. Вычет 5000 МРП = 21 625 000 в год больше дохода: ИПН 0; ВОСМС и ООСМС не платятся."""
    b = run.person_burden(_row(disability_group='inv12'))
    assert b['tax:ИПН'] == 0.0
    assert b['tax:ВОСМС'] == 0.0 and b['tax:ООСМС'] == 0.0
    assert b['tax:ОПВ'] == pytest.approx(360_000)                    # ОПВ платится: срок инвалидности в популяции не задан (допущение)
    w = total.worker(300_000.0, disability='inv12')
    assert b['total'] == pytest.approx(w['total'])


def test_rabotnik_other_vychet_882_mrp():
    """Группа 'other' (чтение по умолчанию 'veteran', Р3.2-9): вычет 882 МРП = 3 814 650 в год; облагаемый доход года без него
    (300 000 - 30 000 - 6 000 - 129 750) x 12 = 1 611 000 меньше вычета: ИПН 0; ОСМС платится."""
    b = run.person_burden(_row(disability_group='other'))
    assert b['tax:ИПН'] == 0.0
    assert b['tax:ВОСМС'] == pytest.approx(72_000) and b['tax:ООСМС'] > 0
    hi = run.person_burden(_row(disability_group='other', income_month=1_000_000.0))
    lo = run.person_burden(_row(income_month=1_000_000.0))
    assert lo['tax:ИПН'] - hi['tax:ИПН'] == pytest.approx(882 * 4325 * 0.10)       # 381 465: весь вычет использован по ставке 10 %


def test_nagruzka_ne_daet_lgotu_dvazhdy():
    """Связная правка: nk/analysis/nagruzka.py::member_burden больше не добавляет льготу поверх person_burden."""
    for g in ('inv12', 'inv3', 'other'):
        r = pd.DataFrame([vars(_row(disability_group=g, hh_id=1, member=0, children=0, resident=True))]).itertuples().__next__()
        m = nagruzka.member_burden(r)['taxes']
        w = total.worker(300_000.0, disability=g)['taxes']
        for k in ('ИПН', 'ОПВ', 'ВОСМС', 'ОПВР', 'СО', 'ООСМС', 'СН'):
            assert m[k] == pytest.approx(w[k]), (g, k)


def test_prodazha_zhilya_vyshe_poroga_vychet_ne_vozvraschaetsya():
    """Работник inv12 с облагаемой продажей жилья 50 млн: совокупный доход 53,6 млн выше 8500 МРП (36 762 500), вычеты применяются в декларации (ст. 411 п. 1):
    53 600 000 - ОПВ 360 000 - базовый 12 x 129 750 - социальный 21 625 000 = 30 058 000, налог 10 % = 3 005 800, агент удержал 0."""
    b = run.person_burden(_row(disability_group='inv12', property_gain=50_000_000.0, property_held_years=0.5))
    assert b['tax:ИПН'] == 0.0
    assert b['tax:ИПН имущ. доход'] == pytest.approx(3_005_800)


def test_populyaciya_70_rabotnikov():
    """На исходной популяции: 70 работников с признаком; сумма их нагрузки первой волны равна расчёту total.worker с признаком и меньше расчёта без него на 21 216 546,75 тг."""
    from nk.population.generator import households
    h = households()
    w = h[(h.status == 'worker') & h.disability_group.isin(['inv12', 'inv3', 'other'])]
    assert len(w) == 70
    # было: без натурального дохода и без ключа 'ИПН прочие доходы'; по правке w_run person_burden читает in_kind_year (НК ст. 372 п. 2 пп. 2)) и доходы,
    # облагаемые самостоятельно (ст. 382 п. 3 пп. 6), 7), ст. 397): сравнение с total.worker от дохода месяца с натуральным, без ключей декларации
    got = sum(run.person_burden(r)['total'] - run.person_burden(r).get('tax:ИПН имущ. доход', 0.0) - run.person_burden(r).get('tax:ИПН прочие доходы', 0.0)
              for r in w.itertuples())
    with_d = sum(total.worker(r.income_month + r.in_kind_year / 12, disability=r.disability_group)['total'] for r in w.itertuples())
    without = sum(total.worker(r.income_month + r.in_kind_year / 12)['total'] for r in w.itertuples())
    assert got == pytest.approx(with_d)
    assert without - with_d == pytest.approx(21_330_893.48, abs=0.01)   # было 21 216 546,75 без натурального дохода (w_run)


def test_poisk_hh_varianty_s_tem_zhe_priznakom():
    """Шаг 2б: перебор форм (nk/analysis/poisk_hh.py) считает варианты с тем же признаком инвалидности, что и свою нагрузку.
    Работник inv12, 300 000 в месяц: R = 3 600 000 + ОПВР, СО, СН (ООСМС 0); ИП на ОУР с тем же R и вычетом 5000 МРП платит ИПН 0."""
    from nk.analysis import poisk_hh
    r = _row(disability_group='inv12')
    R, w = poisk_hh.person_R(r)
    w0 = total.worker(300_000.0)
    assert w['taxes']['ООСМС'] == 0.0 and w0['taxes']['ООСМС'] > 0
    assert R == pytest.approx(3_600_000 + w['taxes']['ОПВР'] + w['taxes']['СО'] + w['taxes']['СН'])
    f = poisk_hh.forms(R, 'worker', w, 'inv12')
    f0 = poisk_hh.forms(R, 'worker', w)
    assert f['ИП общий'][0] == pytest.approx(total.ip_general(R, disability='inv12')['total'])
    assert f['ИП общий'][0] < f0['ИП общий'][0]            # до правки варианты считались без признака
    assert f['самозанятый'][0] == pytest.approx(total.self_employed(R / 12, disability='inv12')['total'])
    assert f['ТОО с дивидендами'] == f0['ТОО с дивидендами']   # у дивидендов льготы по инвалидности нет
    h = pd.DataFrame([vars(_row(disability_group='inv12', hh_id=1, member=0, children=0))])
    s = poisk_hh.household_search(h).iloc[0]
    own = run.person_burden(r)['total']
    assert s.baseline_tax == pytest.approx(own)
    assert s.gain_forms == pytest.approx(own - min(v[0] for v in f.values()))


def test_poisk_hh_ozhidanie_snimaet_nalog_iz_nagruzki():
    """Шаг 2в: выигрыш от ожидания с продажей жилья равен налогу с продажи в расчёте нагрузки. Работник 300 000 в месяц, прирост 10 млн, владение 0,5 года:
    совокупный доход 13,6 млн ниже 8500 МРП, по умолчанию (Р-6 Б) налог года 1 360 000 минус удержанные агентом 161 100 = 1 198 900 (не 1 000 000 по шкале с одного прироста)."""
    from nk.analysis import poisk_hh
    r = _row(property_gain=10_000_000.0, property_held_years=0.5, hh_id=1, member=0, children=0)
    pb = run.person_burden(r)
    assert pb['tax:ИПН имущ. доход'] == pytest.approx(1_198_900)
    s = poisk_hh.household_search(pd.DataFrame([vars(r)])).iloc[0]
    assert s.gain_property_wait == pytest.approx(1_198_900)


def test_dividendy_uchreditelyu_ne_oblagayutsya_dvazhdy():
    """Шаг 3: у ТОО с заданной выплатой дивидендов учредителю (архетип too_dividends_founder) ИПН по НК ст. 363 пп. 3) берётся только с заданной выплаты.
    Субъект 1400 добавки: прибыль 57 531 895, КПН 20 % = 11 506 379, чистая прибыль 46 025 516, выплата учредителю 23 012 758 (40 % прибыли до налога):
    ИПН 5 % = 1 150 637,90. До правки к нему прибавлялся ИПН со всей чистой прибыли 2 301 275,80: дивидендов облагалось 69 038 274 при чистой прибыли 46 025 516."""
    a = pd.read_csv(nagruzka.ROOT / 'data/population/awkward_subjects.csv')
    r = next(a[a.subject_id == 1400].itertuples())
    assert (r.profit_before_tax, r.dividends_to_founder) == (57_531_895, 23_012_758.0)
    row = nagruzka.subject_row(r)
    assert row['tax:КПН'] == pytest.approx(11_506_379)
    assert row['tax:ИПН дивиденды учредителю'] == pytest.approx(1_150_637.90)
    assert 'tax:ИПН с дивидендов' not in row
    net = r.profit_before_tax - row['tax:КПН']
    assert r.dividends_to_founder <= net                      # облагаемые дивиденды не больше чистой прибыли
    # без признака допущение прежнее: вся чистая прибыль выплачена (оговорка в data/population/README.md)
    r0 = r._replace(dividends_to_founder=0.0)
    row0 = nagruzka.subject_row(r0)
    assert row0['tax:ИПН с дивидендов'] == pytest.approx(0.05 * net) and 'tax:ИПН дивиденды учредителю' not in row0
