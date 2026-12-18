"""W1-C: nk.total.ip_general и _close по норме (карточки docs/v5/pereprogon/7/nk.total__ip_general.csv, docs/v5/pereprogon/5/nk.total___close.csv).
МРП 4 325, МЗП 85 000."""
import pytest
from nk.total import ip_general, worker, _close
A = pytest.approx


def test_zero_income_no_self_social_tax():
    # НК ст. 556 п. 4 пп. 2): сам ИП без дохода за период не объект СН. Доход 0: ОПВ 10 % x 85 000 x 12 = 102 000, СО 5 % x 85 000 x 12 = 51 000,
    # ВОСМС 5 % x 1,4 x 85 000 x 12 = 71 400; всего 224 400 (было 328 200 с СН 2 x 4 325 x 12 = 103 800)
    r = ip_general(0)
    assert r['taxes']['СН'] == 0 and r['total'] == A(224_400)
    assert ip_general(0, year_income=0)['taxes']['СН'] == 0
    # доход 10 000 000: СН за себя 2 x 4 325 x 12 = 103 800 (совпало); прибыль 0 при доходе 3 000 000: доход был, СН 103 800
    assert ip_general(10_000_000, year_income=10_000_000)['taxes']['СН'] == A(103_800)
    assert ip_general(0, year_income=3_000_000)['taxes']['СН'] == A(103_800)


def test_rate_undefined_at_zero_or_loss():
    # доля нагрузки при доходе 0 или убытке не определена: None (было 0.0 и -0,3282)
    assert ip_general(0)['rate'] is None
    assert ip_general(-1_000_000)['rate'] is None
    assert _close({'taxes': {'СН': 103_800.0}, 'refs': {}}, 1_000_000)['rate'] == A(0.1038)


def test_close_opv_switch():
    # Соцкодекс ст. 248 п. 12: ОПВ накопления самого лица; без ОПВ доля (1 179 180 - 360 000) / 3 600 000 = 0,22755; по умолчанию 0,32755
    taxes = {'ИПН': 161_100.0, 'ОПВ': 360_000.0, 'ВОСМС': 72_000.0, 'ОПВР': 126_000.0, 'СО': 162_000.0, 'ООСМС': 108_000.0, 'СН': 190_080.0}
    assert _close({'taxes': dict(taxes), 'refs': {}}, 3_600_000)['rate'] == A(0.32755)
    r = _close({'taxes': dict(taxes), 'refs': {}}, 3_600_000, opv_in_burden=False)
    assert r['rate'] == A(0.22755) and r['total'] == A(1_179_180)


def test_social_tax_objects():
    # ст. 556 п. 4 пп. 3): три работника без начисленного дохода не объект: СН только за себя 103 800 (было 5 x 4 325 x 12 = 259 500)
    assert ip_general(10_000_000, employees=3)['taxes']['СН'] == A(259_500)
    assert ip_general(10_000_000, employees=3, employees_paid=0)['taxes']['СН'] == A(103_800)
    # пп. 1): весь год отчётность приостановлена: сам ИП не объект, 0
    assert ip_general(10_000_000, suspended=True)['taxes']['СН'] == 0
    with pytest.raises(ValueError):
        ip_general(10_000_000, employees=3, employees_paid=4)


def test_ipn_base_parameters():
    # ст. 411 п. 2: 10 000 000 - ОПВ 1 000 000 - ВОСМС 71 400 - базовый вычет 1 557 000 = 7 371 600, ИПН 737 160 (совпало)
    assert ip_general(10_000_000)['taxes']['ИПН'] == A(737_160)
    # уменьшение ст. 400 п. 1 на 1 000 000: 10 % x 6 371 600 = 637 160
    assert ip_general(10_000_000, reductions=1_000_000)['taxes']['ИПН'] == A(637_160)
    # ст. 409 п. 2: вычет за год применён у агента: 10 % x (2 000 000 - 200 000 - 71 400) = 172 860 (было 17 160)
    assert ip_general(2_000_000)['taxes']['ИПН'] == A(17_160)
    assert ip_general(2_000_000, base_deduction_used=1_557_000)['taxes']['ИПН'] == A(172_860)
    # ст. 403: 6 месяцев: вычет 6 x 30 x 4 325 = 778 500; 10 % x (10 000 000 - 1 071 400 - 778 500) = 815 010
    assert ip_general(10_000_000, months=6)['taxes']['ИПН'] == A(815_010)


def test_disability_guard():
    # ст. 404 п. 1 пп. 2): inv3 882 МРП = 3 814 650 и ВОСМС 0: 10 % x (10 000 000 - 1 000 000 - 1 557 000 - 3 814 650) = 362 835 (совпало)
    assert ip_general(10_000_000, disability='inv3')['taxes']['ИПН'] == A(362_835)
    with pytest.raises(ValueError):
        ip_general(10_000_000, disability='inv1')


def test_worker_rate_kept():
    # знаменатель worker: начисленная зарплата 3 600 000; доля 1 179 180 / 3 600 000 (tests/test_total.py)
    assert worker(300_000)['rate'] == A(1_179_180 / 3_600_000)
