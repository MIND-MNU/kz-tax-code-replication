"""W1-C: nk.total.ip_simplified по норме (карточка docs/v5/pereprogon/6/nk.total__ip_simplified.csv). МРП 4 325, МЗП 85 000."""
import pytest
from nk.total import ip_simplified, P
A = pytest.approx
KEY = 'ИПН (упрощёнка)'


def test_over_limit_month_reading():
    # НК ст. 723 п. 1 пп. 1): предел 600 000 x 4 325 = 2 595 000 000; 250 000 000 в месяц: январь-октябрь 2 500 000 000 в пределе,
    # ноябрь доводит год до 2 750 000 000: с ноября общеустановленный порядок (ст. 716 п. 11). Упрощёнка: 4 % x 2 500 000 000 = 100 000 000 (было 120 000 000)
    r = ip_simplified([250_000_000] * 12)
    assert r['taxes'][KEY] == A(100_000_000)
    # общеустановленный порядок за ноябрь-декабрь: доход 500 000 000 - ОПВ 2 x 425 000 (50 МЗП) - ВОСМС 2 x 5 950 - базовый вычет 2 x 30 x 4 325
    # = 500 000 000 - 850 000 - 11 900 - 259 500 = 498 878 600; ИПН 10 % (ст. 363 пп. 4), до 230 000 МРП) = 49 887 860; СН 2 x 2 x 4 325 = 17 300 (ст. 557 п. 3)
    assert r['taxes']['ИПН (общеустановленный порядок)'] == A(49_887_860)
    assert r['taxes']['СН'] == A(17_300)


def test_over_limit_limit_reading():
    # вариант 'limit': часть ноября до предела (95 000 000) на упрощёнке: 4 % x 2 595 000 000 = 103 800 000 (верхняя граница карточки)
    assert ip_simplified([250_000_000] * 12, over_limit='limit')['taxes'][KEY] == A(103_800_000)
    with pytest.raises(ValueError):
        ip_simplified([1] * 12, over_limit='day')


def test_limit_exact_and_one_over():
    # ровно предел: 216 250 000 x 12 = 2 595 000 000 не превышает: 4 % = 103 800 000, общеустановленного порядка нет (совпало)
    r = ip_simplified([216_250_000] * 12)
    assert r['taxes'][KEY] == A(103_800_000) and 'ИПН (общеустановленный порядок)' not in r['taxes']
    # на 12 тг больше: декабрь по общеустановленному порядку, упрощёнка 4 % x 11 x 216 250 001 = 95 150 000,44
    assert ip_simplified([216_250_001] * 12)['taxes'][KEY] == A(95_150_000.44)


def test_within_limit_kept():
    # 200 000 000 x 12 = 2 400 000 000 в пределе: 4 % = 96 000 000 (не выполнено в карточке, совпадает с нормой)
    assert ip_simplified([200_000_000] * 12)['taxes'][KEY] == A(96_000_000)
    # 500 000 в месяц: ИПН 240 000, всего 240 000 + ОПВ 600 000 + СО 300 000 + ВОСМС 71 400 = 1 211 400 (совпало)
    r = ip_simplified([500_000] * 12)
    assert r['taxes'][KEY] == A(240_000) and r['total'] == A(1_211_400)


def test_opv_base_capped_by_tax_income():
    # Соцкодекс ст. 249 п. 1 пп. 2): база ОПВ не более дохода для налогообложения. Январь 104 000 000 (> 24 000 МРП = 103 800 000, ст. 724 п. 1 ч. 2),
    # оплата труда 9 000 000 в месяц с января: I полугодие 104 000 000 - 54 000 000 = 50 000 000, II полугодие 0 - 54 000 000 -> 0.
    # Доход для налогообложения 50 000 000, в месяц 4 166 666,67 < 50 МЗП: ОПВ 10 % x 50 000 000 = 5 000 000 (было 10 % x 50 МЗП x 12 = 5 100 000)
    r = ip_simplified([104_000_000] + [0] * 11, [9_000_000] * 12)
    assert r['taxes']['ОПВ за себя'] == A(5_000_000)


def test_rate_and_wage_reading():
    # ст. 726 ч. 2: ставка маслихата 2 %: 2 % x 6 000 000 = 120 000
    assert ip_simplified([500_000] * 12, rate=0.02)['taxes'][KEY] == A(120_000)
    with pytest.raises(ValueError):
        ip_simplified([500_000] * 12, rate=0.01)
    # Р3.3-3: 10 000 000 в месяц, оплата труда 1 000 000; превышение 103 800 000 в ноябре (110 000 000).
    # А: 4 % x (120 000 000 - 2 000 000) = 4 720 000; Б: ещё ОПВР 35 000 + СО 29 750 (5 % x 7 МЗП) + ООСМС 30 000 за 2 месяца = 189 500: 4 712 420
    args = ([10_000_000] * 12, [1_000_000] * 12)
    assert ip_simplified(*args)['taxes'][KEY] == A(4_720_000)
    assert ip_simplified(*args, wage_reading='B')['taxes'][KEY] == A(4_712_420)


def test_regime_not_allowed():
    # ст. 723 п. 2 (участник ТОО на упрощёнке, «Астана Хаб» и др.): режим недоступен
    with pytest.raises(ValueError):
        ip_simplified([500_000] * 12, regime_allowed=False)


def test_opv_exemptions_and_right():
    # Соцкодекс ст. 248 п. 3 пп. 1): пенсионный возраст: ОПВ 0; пп. 2) бессрочная инвалидность 1, 2 группы: ОПВ 0
    assert ip_simplified([500_000] * 12, opv_exempt='pension_age')['taxes']['ОПВ за себя'] == 0
    assert ip_simplified([500_000] * 12, disability='inv12', disability12_indefinite=True)['taxes']['ОПВ за себя'] == 0
    assert ip_simplified([500_000] * 12, disability='inv12')['taxes']['ОПВ за себя'] == A(600_000)
    # ст. 249 п. 1 пп. 2) ч. 4: право ОПВ с 1 МЗП не использовано: 10 % x 50 000 x 12 = 60 000 (по умолчанию 102 000)
    assert ip_simplified([50_000] * 12)['taxes']['ОПВ за себя'] == A(102_000)
    assert ip_simplified([50_000] * 12, opv_min_mzp=False)['taxes']['ОПВ за себя'] == A(60_000)
    with pytest.raises(ValueError):
        ip_simplified([500_000] * 12, opv_exempt='old')


def test_osms_variants():
    # Закон об ОСМС ст. 28 п. 4, 6: приостановивший отчётность ИП: 5 % x 85 000 x 12 = 51 000 (обычно 5 % x 1,4 МЗП x 12 = 71 400)
    assert ip_simplified([500_000] * 12, suspended=True)['taxes']['ВОСМС за себя'] == A(51_000)
    # Р3.2-9 параметром: группа other, вариант Б ('inv3'): ВОСМС 0; вариант А: 71 400
    assert ip_simplified([500_000] * 12, disability='other', other_reading='inv3')['taxes']['ВОСМС за себя'] == 0
    assert ip_simplified([500_000] * 12, disability='other')['taxes']['ВОСМС за себя'] == A(71_400)
    with pytest.raises(ValueError):
        ip_simplified([500_000] * 12, disability='inv4')


def test_employer_contrib_and_import():
    # НК ст. 722 п. 1 ч. 2: за работника с зарплатой 500 000: ОПВР 3,5 % x 6 000 000 = 210 000; СО 5 % x 450 000 x 12 = 270 000; ООСМС 3 % x 6 000 000 = 180 000
    # итого 10 288 400 + 660 000 = 10 948 400 (СН нет, ст. 722 п. 4 пп. 1))
    args = ([10_000_000] * 12, [500_000] * 12)
    assert ip_simplified(*args)['total'] == A(10_288_400)
    assert ip_simplified(*args, employer_contrib=True)['total'] == A(10_948_400)
    # ст. 722 п. 4 пп. 2): НДС на импорт 16 % (ст. 503 п. 1) x 1 000 000 = 160 000
    assert ip_simplified([500_000] * 12, import_value=1_000_000)['total'] == A(1_211_400 + 160_000)
