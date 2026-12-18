"""W1-C: nk.total.self_employed и too_general по норме (карточки docs/v5/pereprogon/3/nk.total__self_employed.csv,
docs/v5/pereprogon/2/nk.total__too_general.csv). МРП 4 325, МЗП 85 000."""
import pytest
from nk.total import self_employed, too_general, P
A = pytest.approx
S = lambda **kw: self_employed(100_000, **kw)['taxes']


def test_self_employed_default_kept():
    # Соцкодекс ст. 101-1: ОПВ, ОПВР, СО, ВОСМС по 1 % x 100 000 x 12 = 12 000 каждый, всего 48 000 (совпало)
    assert self_employed(100_000)['total'] == A(48_000)


def test_self_employed_conditions_718():
    # НК ст. 718 п. 2: не гражданин и не кандас или ИП, вид деятельности вне перечня (пп. 1)), работники (пп. 2)): режима нет
    for kw in (dict(person_eligible=False), dict(activity_allowed=False), dict(has_employees=True)):
        with pytest.raises(ValueError):
            self_employed(100_000, **kw)


def test_self_employed_platform():
    # НК ст. 720 п. 2: доход через платформу, платежи удерживает Оператор: собственных платежей 0
    assert self_employed(100_000, via_platform=True)['total'] == 0


def test_self_employed_exemptions():
    # Соцкодекс ст. 248 п. 3 пп. 1)-4): ОПВ 0; ст. 243 ч. 2: пенсионный возраст СО 0; ОСМС ст. 28 п. 7 пп. 2)-5): военнослужащий ВОСМС 0
    assert S(category='pension_age')['ОПВ'] == 0 and S(category='pension_age')['СО'] == 0
    assert S(disability='inv12', disability12_indefinite=True)['ОПВ'] == 0
    assert S(disability='inv12')['ОПВ'] == A(12_000)
    t = S(category='military')
    assert t['ОПВ'] == 0 and t['ВОСМС'] == 0
    # ст. 248 п. 6 ч. 3 (Р-38): вариант Б (по умолчанию с I11a, было А; самозанятый сам агент, Соцкодекс ст. 1 пп. 119)) 0; вариант А ОПВР 12 000
    assert S(category='born_before_1975')['ОПВР'] == 0
    assert S(category='born_before_1975', opvr_self_reading='A')['ОПВР'] == A(12_000)
    # Р3.2-9 параметром: other, вариант Б: ВОСМС 0
    assert S(disability='other', other_reading='inv3')['ВОСМС'] == 0 and S(disability='other')['ВОСМС'] == A(12_000)
    with pytest.raises(ValueError):
        S(category='veteran')


TG = lambda act, **kw: too_general(10_000_000, 0.0, False, P, act, 0.0, **kw)['total']


def test_too_rates():
    # НК ст. 357 п. 2 пп. 2), ст. 16 п. 2: кооператив с землёй 6 % = 600 000 (совпало), без земли и пчеловодства 20 % = 2 000 000
    assert TG('agri_coop') == A(600_000)
    assert TG('agri_coop', coop_has_land=False) == A(2_000_000)
    # пп. 3): социальная сфера 5 % в 2026 (500 000), 10 % в 2027 (1 000 000)
    assert TG('social') == A(500_000) and TG('social', year=2027) == A(1_000_000)
    # ст. 330: некоммерческая организация социальной сферы: КПН 0
    assert TG('social', nonprofit=True) == 0
    # ст. 15 п. 1: доля социальных доходов 89 %: не социальная, 20 % = 2 000 000; п. 4: подакцизные товары, 2 000 000
    assert TG('social', social_share=0.89) == A(2_000_000)
    assert TG('social', excise_income=True) == A(2_000_000)
    # Р3.2-11: доля 90 %: А 5 % x 9 000 000 + 20 % x 1 000 000 = 650 000; Б 500 000
    assert TG('social', social_share=0.9) == A(500_000)
    assert TG('social', social_share=0.9, social_reading='A') == A(650_000)
    # пп. 4): банк 25 % = 2 500 000 (совпало); весь доход от кредитования субъектов предпринимательства: 20 % = 2 000 000
    assert TG('bank') == A(2_500_000)
    assert TG('bank', bank_business_loan_share=1.0) == A(2_000_000)


def test_too_dividends():
    # ст. 363 пп. 3): КПН 2 000 000 + ИПН 5 % x 8 000 000 = 2 400 000 (совпало); участник-юрлицо резидент: ИПН нет, 2 000 000;
    # нерезидент с долей менее 25 %: ст. 682 п. 1 пп. 5) 15 % x 8 000 000 = 1 200 000, всего 3 200 000
    f = lambda **kw: too_general(10_000_000, 0.0, True, P, 'other', 0.0, **kw)['total']
    assert f() == A(2_400_000)
    assert f(shareholder='legal_resident') == A(2_000_000)
    assert f(shareholder='nonresident_lt25') == A(2_000_000 + 0.15 * 8_000_000)
    with pytest.raises(ValueError):
        f(shareholder='nonresident')
