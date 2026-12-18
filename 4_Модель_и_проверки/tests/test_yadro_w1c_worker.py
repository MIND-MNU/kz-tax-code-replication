"""W1-C: nk.total.worker по норме (карточка docs/v5/pereprogon/5/nk.total__worker.csv). МРП 4 325, МЗП 85 000, зарплата 500 000 в месяц, если не сказано иное."""
import pytest
from nk.total import worker
A = pytest.approx
T = lambda **kw: worker(500_000, **kw)['taxes']


def test_defaults_kept():
    # совпавшие строки: ОПВ 10 % x 6 000 000 = 600 000; ОПВР 3,5 % = 210 000; СО 5 % x 450 000 x 12 = 270 000; ООСМС 3 % = 180 000;
    # СН 6 % x (500 000 - 50 000 - 10 000) x 12 = 316 800; ВОСМС 2 % = 120 000
    t = T()
    assert (t['ОПВ'], t['ОПВР'], t['СО'], t['ООСМС'], t['СН'], t['ВОСМС']) == (A(600_000), A(210_000), A(270_000), A(180_000), A(316_800), A(120_000))


def test_social_deduction_count():
    # НК ст. 404 п. 1 пп. 3) «за каждого такого ребенка»: зарплата 3 000 000, облагаемая до вычета (3 000 000 - 300 000 - 34 000 - 129 750) x 12 = 30 435 000;
    # два ребёнка: 10 % x (30 435 000 - 2 x 882 x 4 325) = 2 280 570; один: 2 662 035; права нет (опекун по трудовому договору): 3 043 500
    f = lambda **kw: worker(3_000_000, disability='other', **kw)['taxes']['ИПН']
    assert f() == A(2_662_035)
    assert f(other_count=2) == A(2_280_570)
    assert f(other_count=0) == A(3_043_500)


def test_opv_exemptions():
    # Соцкодекс ст. 248 п. 3 пп. 1), 3), 4): ОПВ 0; пп. 2) по заявлению лица ОПВ платятся: 600 000
    for c in ('pension_age', 'military', 'service_pension'):
        assert T(category=c)['ОПВ'] == 0
    assert T(disability='inv12', disability12_indefinite=True)['ОПВ'] == 0
    assert T(disability='inv12', disability12_indefinite=True, opv_by_application=True)['ОПВ'] == A(600_000)
    # Р3.6-4: иностранец без постоянного проживания: А платит 600 000, Б нет
    assert T(category='foreign_temp')['ОПВ'] == A(600_000)
    assert T(category='foreign_temp', foreign_opv_reading='B')['ОПВ'] == 0
    with pytest.raises(ValueError):
        T(category='pensioner')


def test_opvr_exemptions_and_year():
    # ст. 248 п. 6 пп. 1), 3)-6): ОПВР 0, в том числе работник 1970 года рождения (пп. 6) родившиеся до 1 января 1975 года)
    for c in ('pension_age', 'military', 'service_pension', 'judge_retired', 'born_before_1975'):
        assert T(category=c)['ОПВР'] == 0
    # ст. 251 п. 1: 2027 год 4,5 % x 6 000 000 = 270 000
    assert T(year=2027)['ОПВР'] == A(270_000)


def test_so():
    # Соцкодекс ст. 243 ч. 2: пенсионный возраст не подлежит страхованию, ч. 3: иностранец без постоянного проживания: СО 0
    assert T(category='pension_age')['СО'] == 0 and T(category='foreign_temp')['СО'] == 0
    # Р-36: нет начислений: А ОПВР 3,5 % x 85 000 x 12 = 35 700, СО 5 % x 85 000 x 12 = 51 000; Б 0
    assert worker(0)['taxes']['ОПВР'] == A(35_700) and worker(0)['taxes']['СО'] == A(51_000)
    z = worker(0, zero_reading='B')['taxes']
    assert z['ОПВР'] == 0 and z['СО'] == 0


def test_osms():
    # Закон об ОСМС ст. 26 п. 1 пп. 7) получатель пенсионных выплат, пп. 11) многодетная мать с подвеской: ВОСМС 0 (ст. 28 п. 7 пп. 1)), ООСМС 0 (ст. 27 п. 3 пп. 1))
    for g in ('7', '11', '5'):
        t = T(osms_ground=g)
        assert t['ВОСМС'] == 0 and t['ООСМС'] == 0
    # пп. 3) (не входит в ст. 27 п. 3 пп. 1)): ВОСМС 0, ООСМС 3 % = 180 000
    t = T(osms_ground='3')
    assert t['ВОСМС'] == 0 and t['ООСМС'] == A(180_000)
    # ст. 27 п. 3 пп. 2)-5): военнослужащие и сотрудники: ООСМС 0
    assert T(category='military')['ООСМС'] == 0
    # Р3.2-9 параметром: группа other, вариант Б: ВОСМС 0; А: 120 000
    assert T(disability='other', other_reading='inv3')['ВОСМС'] == 0
    assert T(disability='other')['ВОСМС'] == A(120_000)


def test_social_tax():
    # НК ст. 556 п. 3 ч. 2: месяц найма: СН с фактического объекта 6 % x (50 000 - 5 000 - 1 000) = 2 640, не с 14 МРП (3 633)
    assert worker(50_000, 1)['taxes']['СН'] == A(0.06 * 14 * 4325)
    assert worker(50_000, 1, hire_or_dismissal_months=1)['taxes']['СН'] == A(2_640)
    # Р-19: 65 000: Б объект после ОПВ и ВОСМС 57 200 <= 14 МРП, СН с 60 550 x 12 = 43 596; А: 65 000 > 14 МРП, СН с 57 200 x 12 = 41 184
    assert worker(65_000)['taxes']['СН'] == A(43_596)
    assert worker(65_000, sn_min_object='A')['taxes']['СН'] == A(41_184)
    # ст. 557 п. 2: сельхозпроизводитель 1,8 % x 440 000 x 12 = 95 040; ст. 555 п. 2 пп. 1): работодатель на упрощёнке не плательщик: 0
    assert T(agri=True)['СН'] == A(95_040)
    assert T(employer_regime='simplified')['СН'] == 0
    with pytest.raises(ValueError):
        T(employer_regime='ip')
