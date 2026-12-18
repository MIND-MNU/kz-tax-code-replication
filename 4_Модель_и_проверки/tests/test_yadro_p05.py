"""Правки ядра по перепроверке, пачка p05: nk/compare.py. Ожидаемые числа посчитаны по нормам (формула в комментарии), а не вызовом функции.
МРП 4 325, МЗП 85 000 (2026). Запись по каждой функции: docs/v5/yadro/p05.md."""
import pytest

from nk import compare

MRP, MZP = 4325, 85000


# --- расхождения ---

def test_worker_form_ip_no_sn_without_salary():
    # НК ст. 556 п. 4 пп. 3): работник, которому не начислялся доход, не объект СН ИП: СН 0.
    # Остаются ОПВР и СО с минимума 1 МЗП (развилка Р-36, вариант А по умолчанию): 12 x (3,5% + 5%) x 85 000 = 86 700. Было 138 600 (СН 12 МРП = 51 900).
    assert compare.worker_form_ip(0)['tax'] == pytest.approx(12 * (0.035 + 0.05) * MZP)
    # при начисленной зарплате СН 1 МРП за работника в месяц (ст. 557 п. 3): поведение прежнее
    assert compare.worker_form_ip(6_711_900)['tax'] == pytest.approx(1_804_200, abs=1)


def test_farm_oyr_no_sn_without_income():
    # НК ст. 556 п. 4 пп. 2): глава КФХ без дохода за период не объект СН: СН 0 (было 0,6 x 4 325 x 12 = 31 140); ИПН 0.
    # Остаются ОПВ, СО, ВОСМС за себя с минимумов (12 x (8 500 + 4 250 + 5 950) = 224 400), их считает nk.total.ip_general.
    assert compare.farm_oyr(0, False, False)['tax'] == pytest.approx(12 * (0.10 * MZP + 0.05 * MZP + 0.05 * 1.4 * MZP))
    assert compare.farm_oyr(6_000_000, False, False)['tax'] == pytest.approx(1_115_688, abs=1)


def test_ip_simpl_limit_600000_mrp():
    # НК ст. 723 п. 1 пп. 1): упрощёнка при доходе за год не более 600 000 МРП = 2 595 000 000.
    assert compare.ip_simpl(600_000 * MRP) is not None
    assert compare.ip_simpl(600_000 * MRP + 1) is None
    t = compare.table((2_595_000_001.0,)).set_index('форма')
    assert not t.loc['ИП упрощёнка', 'доступна']
    t = compare.table((2_595_000_000.0,)).set_index('форма')
    assert t.loc['ИП упрощёнка', 'доступна']


# --- формы найма: общий расчёт _worker (условия работника, месяца, года, работодателя) ---
# Ожидаемые числа: зарплата g подобрана из равенства затрат R = 12 g + платежи работодателя по норме; формулы и числа в карточках
# docs/v5/pereprogon/{1,3,4,5}/nk.compare__*worker_form*.csv, _hire_form; здесь итог с округлением до 1 тг.

def _hf(R, **kw):
    return compare._hire_form(R, lambda g, sn: sn, **kw)


@pytest.mark.parametrize('kw, key, expected', [
    ({}, 'tax', 2_069_100),                                   # совпало: g = 500 000, ИПН 31 025, ОПВ 50 000, ВОСМС 10 000, ОПВР 17 500, СО 22 500, ООСМС 15 000, СН 26 400 в месяц
    ({'base_applied': False}, 'net', 4_752_000),              # НК ст. 437 п. 2 пп. 1): без заявления нет базового вычета 30 МРП: ИПН больше на 10% x 360 x 4 325 = 155 700
    ({'disability': 'inv3', 'osms_exempt_disabled': False}, 'tax', 1_696_800),   # НК ст. 404 п. 1 пп. 2): вычет 882 МРП гасит облагаемый доход 3 723 000: минус ИПН 372 300
    ({'exempt': {'ОПВ'}}, 'tax', 1_578_693),                  # Соцкодекс ст. 248 п. 3 пп. 1): без ОПВ (только это освобождение)
    ({'exempt': {'ВОСМС', 'ООСМС'}}, 'tax', 1_837_671),       # закон об ОСМС ст. 28 п. 7 пп. 1), ст. 27 п. 3 пп. 1)
    ({'year': 2027}, 'tax', 2_109_618),                       # Соцкодекс ст. 251 п. 1: ОПВР 4,5% в 2027
    ({'born_before_1975': True}, 'tax', 1_921_627),           # Соцкодекс ст. 248 п. 6: ОПВР нет
    ({'pensioner': True}, 'tax', 897_402),                    # нет ОПВ, ОПВР, СО, ВОСМС, ООСМС: остаются ИПН и СН
    ({'exempt': {'СО'}}, 'tax', 1_877_796),                   # Соцкодекс ст. 243 ч. 2
    ({'exempt': {'ООСМС'}}, 'tax', 1_943_253),                # закон об ОСМС ст. 27 п. 3 пп. 1)
])
def test_hire_form_conditions(kw, key, expected):
    assert _hf(6_976_800, **kw)[key] == pytest.approx(expected, abs=1)


def test_hire_form_month_and_forks():
    # НК ст. 556 п. 3 ч. 2: месяц найма: СН января с фактического объекта 44 000 x 6% = 2 640, не с 14 МРП (3 633)
    assert _hf(748_296)['tax'] == pytest.approx(220_296, abs=1)
    assert _hf(748_296, hire_month=True)['tax'] == pytest.approx(219_451, abs=1)
    # Р-19: Б (по умолчанию) с 14 МРП сравнивается объект после ОПВ и ВОСМС; А начисленный доход
    assert _hf(896_616)['tax'] == pytest.approx(241_896, abs=1)
    assert _hf(896_616, min_object='A')['tax'] == pytest.approx(238_391, abs=1)
    # Р-36: А (по умолчанию) ОПВР 2 975 + СО 4 250 в месяц при нулевом доходе = 86 700; Б объекта нет
    assert _hf(0)['tax'] == pytest.approx(86_700)
    assert _hf(0, zero_reading='B')['tax'] == 0
    with pytest.raises(ValueError):
        _hf(1e6, zero_reading='Б')
    with pytest.raises(ValueError):
        _hf(1e6, exempt={'ОПВ работника'})


@pytest.mark.parametrize('kw, expected', [
    ({}, 1_179_180),
    ({'year': 2027}, 1_203_491.05),                           # ОПВР 4,5% (Соцкодекс ст. 251 п. 1)
    ({'born_before_1975': True}, 1_090_696.23),               # ст. 248 п. 6
    ({'pensioner': True}, 476_161.13),
    ({'exempt': {'СО'}}, 1_064_397.39),                       # Р-28 вариант Б (женщина 55 лет, 5 детей): СО нет
    # было 1 064 397,39 и 744 988,86 (ВОСМС иностранца оставался); по норме ВОСМС нет (закон об ОСМС ст. 14 п. 2 ч. 2), I11a, tests/test_yadro_i11a.py
    ({'foreigner_temp': True}, 1_000_241.66),                 # ст. 243 ч. 3: СО нет; ВОСМС нет; ОПВ по Р3.6-4 вариант А
    ({'foreigner_temp': True, 'foreigner_opv': 'B'}, 681_516.00),
    ({'osms_exempt_other': True}, 1_040_322.86),              # закон об ОСМС ст. 26 п. 1 пп. 13)
    ({'sn_429': True}, 1_043_555.35),                         # НК ст. 556 п. 2 пп. 3): доход ст. 429 вне объекта СН
    ({'employer': 'ip'}, 1_080_586.70),                       # НК ст. 557 п. 3: 1 МРП за работника
    ({'employer': 'agri'}, 1_085_578.47),                     # НК ст. 557 п. 2: 1,8%
    ({'pension_in_tax': False}, 693_180),                     # Р4.T3-1 вариант А: 1 179 180 - ОПВ 360 000 - ОПВР 126 000
])
def test_worker_form_conditions(kw, expected):
    assert compare.worker_form(4_186_080, **kw)['tax'] == pytest.approx(expected, abs=0.05)


def test_worker_form_hire_month_min_object_zero():
    assert compare.worker_form(748_296, hire_month=True)['tax'] == pytest.approx(219_451.22, abs=0.05)
    assert compare.worker_form(921_336)['tax'] == pytest.approx(245_496, abs=0.05)
    assert compare.worker_form(921_336, min_object='A')['tax'] == pytest.approx(243_020.82, abs=0.05)
    assert compare.worker_form(0, zero_reading='B')['tax'] == 0
    with pytest.raises(ValueError):
        compare.worker_form(1e6, employer='ТОО')


@pytest.mark.parametrize('kw, expected', [
    ({}, 1_804_200),
    ({'kfh': True}, 1_778_278),                               # НК ст. 557 п. 4, ст. 558 п. 2 пп. 1): 0,3 МРП за работника
    ({'year': 2027}, 1_846_629),
    ({'pensioner': True}, 562_200),                           # остаются ИПН и СН 1 МРП
    ({'born_before_1975': True}, 1_649_484),
    ({'osms_exempt_other': True}, 1_561_200),                 # обучающийся очно, ОСМС ст. 26 п. 1 пп. 13)
])
def test_worker_form_ip_conditions(kw, expected):
    assert compare.worker_form_ip(6_711_900, **kw)['tax'] == pytest.approx(expected, abs=1)


def test_worker_form_ip_zero_reading_b():
    # Р-36 вариант Б и ст. 556 п. 4 пп. 3): при R = 0 платежей нет
    assert compare.worker_form_ip(0, zero_reading='B')['tax'] == 0


def test_worker_form_simpl_conditions():
    assert compare.worker_form_simpl(6_660_000)['tax'] == pytest.approx(1_752_300, abs=1)
    assert compare.worker_form_simpl(0, zero_reading='B')['tax'] == 0
    # пенсионер: только ИПН 10% x (12 x 555 000 - 1 557 000) = 510 300 (g = R / 12, платежей работодателя нет)
    assert compare.worker_form_simpl(6_660_000, pensioner=True)['tax'] == pytest.approx(510_300, abs=1)
    # инвалидность 1, 2 группы: ОСМС нет, вычет 5000 МРП гасит ИПН; 1,08 g = 555 000, net = 12 x 0,9 g = 5 550 000
    assert compare.worker_form_simpl(6_660_000, disability='inv12')['net'] == pytest.approx(5_550_000, abs=1)
    # НК ст. 723: право работодателя на режим
    assert compare.worker_form_simpl(6_660_000, employer_income=600_000 * MRP + 1) is None
    assert compare.worker_form_simpl(6_660_000, employer_income=600_000 * MRP) is not None
    assert compare.worker_form_simpl(6_660_000, employer_income=1e8, regime={'forbidden_activity': True}) is None
    assert compare.worker_form_simpl(6_660_000, employer_income=1e8, regime={'legal_share_over_25': True}) is None
    assert compare.worker_form_simpl(6_660_000, employer_income=1e8, regime={'resident': False}) is None
    # Р3.9-145 вариант Б: ИП-нерезидент вправе
    r = compare.worker_form_simpl(6_660_000, employer_income=1e8, regime={'resident': False, 'is_ip': True, 'reading_145': 'B'})
    assert r['tax'] == pytest.approx(1_752_300, abs=1)
    # НК ст. 840 п. 3: без уведомления до 01.03.2026 общеустановленный порядок
    assert compare.worker_form_simpl(6_660_000, transition_no_notice=True) is None


def test_worker_form_hub_conditions():
    # совпало: при затратах 581 400 в месяц g = 581 400 / 1,134, нагрузка 23,4% g (ОПВ 10, ОПВР 3,5, СО 4,5, СН 5,4)
    assert compare.worker_form_hub(6_976_800)['tax'] == pytest.approx(12 * 0.234 * 581_400 / 1.134, abs=1)
    # НК ст. 739 п. 4: нарушение условий ст. 17: общий порядок, как у обычного работника 2 069 100
    assert compare.worker_form_hub(6_976_800, conforms=False)['tax'] == pytest.approx(2_069_100, abs=1)
    # НК ст. 848 п. 2 пп. 3): с 2029 года льготы ст. 429 пп. 3) нет: как worker_form того же года (ОПВР 5%, Соцкодекс ст. 251 п. 1)
    assert compare.worker_form_hub(6_976_800, year=2029)['tax'] == pytest.approx(compare.worker_form(6_976_800, year=2029)['tax'])
    assert compare.worker_form_hub(6_976_800, year=2029)['tax'] > 2_069_100
    # НК ст. 556 п. 2 пп. 3) абзац третий только для граждан РК: иностранец: СН 0, g = 567 000 / 1,08, нагрузка 18% g
    assert compare.worker_form_hub(6_804_000, citizen=False)['tax'] == pytest.approx(12 * 0.18 * 567_000 / 1.08, abs=1)
    # Р-19 вариант А: начисленный доход 65 000 > 60 550: СН с 58 500 = 3 510
    assert compare.worker_form_hub(908_820, min_object='A')['tax'] == pytest.approx(12 * (6_500 + 2_975 + 4_250 + 3_510), abs=1)
    # месяц найма (ст. 556 п. 3 ч. 2)
    assert compare.worker_form_hub(850_296, hire_month=True)['tax'] == pytest.approx(1.254 * (850_296 - 126_663) / 12.054 + 126_663, abs=1)
    assert compare.worker_form_hub(0, zero_reading='B')['tax'] == 0


EP_R = 12 * 100_000 * (1 + 0.248 * 0.443)      # расход работодателя при доходе работника 100 000 в месяц (доли работодателя 44,3% ставки 24,8%)
# было ('opv', 'opvr', 'vosms', 'oosms'): пенсионер платил долю СО; по норме СО нет (Соцкодекс ст. 243 ч. 2, как PENSIONER в _worker), I11a
EP_PENS = ('opv', 'opvr', 'so', 'vosms', 'oosms')


def test_worker_form_ep_conditions():
    assert compare.worker_form_ep(EP_R)['tax'] == pytest.approx(12 * 100_000 * 0.248)
    assert compare.worker_form_ep(EP_R, resident=False) is None                       # НК ст. 821: доход нерезидента не объект ЕП
    assert compare.worker_form_ep(EP_R, agent={'micro_small_medium': True}) is None   # НК ст. 820 п. 2: нет основания агента ЕП
    assert compare.worker_form_ep(EP_R, agent={'micro_small_medium': True, 'simplified_or_farm_regime': True}) is not None
    # НК ст. 822 п. 1, 2 по годам: 2027 ставка 25,8%, доли агента 46,4%; 2028 26,3% и 47,5%
    assert compare.worker_form_ep(EP_R, year=2027)['tax'] == pytest.approx(1_331_836.8 / (1 + 0.258 * 0.464) * 0.258)
    assert compare.worker_form_ep(EP_R, year=2028)['tax'] == pytest.approx(1_331_836.8 / (1 + 0.263 * 0.475) * 0.263)
    assert compare.worker_form_ep(EP_R, year=2027)['net'] == pytest.approx(1_331_836.8 / (1 + 0.258 * 0.464) * (1 - 0.258 * (0.070 + 0.388 + 0.078)))
    # пенсионер: ставка снижается на доли ОПВ, ОПВР, СО, ВОСМС, ООСМС (ст. 822 п. 1 абз. 2; СО: Соцкодекс ст. 243 ч. 2): остаётся ИПН 7,3%,
    # своих долей у работодателя нет, доход = R: 1 331 836,8 x 0,248 x 0,073 = 24 111,57 (было 80 290,96 с долей СО 18,1%)
    assert compare.worker_form_ep(EP_R, exempt=EP_PENS)['tax'] == pytest.approx(1_331_836.8 * 0.248 * 0.073)
    # лицо с инвалидностью (ОСМС ст. 26 п. 1 пп. 12)): снимаются доли ВОСМС и ООСМС
    assert compare.worker_form_ep(EP_R, art26_subpoint=12)['tax'] == pytest.approx(1_331_836.8 / (1 + 0.248 * 0.322) * 0.248 * 0.798)
    # родился до 1975: снимается доля ОПВР 14,1%
    assert compare.worker_form_ep(EP_R, exempt=('opvr',))['tax'] == pytest.approx(1_331_836.8 / (1 + 0.248 * (0.181 + 0.121)) * 0.248 * (1 - 0.141))
    # НК ст. 823 п. 5: за январь не позднее 25.02.2026
    import datetime
    assert compare.worker_form_ep(EP_R, with_deadlines=True)['deadlines'][0] == datetime.date(2026, 2, 25)
    with pytest.raises(ValueError):
        compare.worker_form_ep(EP_R, variant='Г')


def test_worker_form_ep_months_and_forks():
    # ст. 824: при потолках (Р-11 вариант B) важна раскладка: равные месяцы 2 799 450,93; всё в одном месяце 2 112 921,10
    assert compare.worker_form_ep(13_318_368.0, 'B')['tax'] == pytest.approx(2_799_450.9256663816)
    assert compare.worker_form_ep(13_318_368.0, 'B', month_shares=[1] + [0] * 11)['tax'] == pytest.approx(2_112_921.100665837)
    # Р3.9-174: пенсионер, доход 100 000 в месяц; А доля ИПН от 24,8%, Б от сниженной ставки 24,8% x 25,4%
    R = 12 * 100_000              # было 12 x 100 000 x (1 + 0,248 x 0,181): доля СО работодателя; у пенсионера её нет (ст. 243 ч. 2)
    assert compare.worker_form_ep(R, exempt=EP_PENS)['net'] == pytest.approx(12 * 100_000 * (1 - 0.248 * 0.073))
    assert compare.worker_form_ep(R, exempt=EP_PENS, ipn_share_reading='B')['net'] == pytest.approx(12 * 100_000 * (1 - 0.248 * 0.073 * 0.073))   # было x 0,254: сниженная ставка без доли СО 25,4%, теперь 7,3%
    # Р-11 вариант Г: доля СО не больше 7 МЗП x 4,5% = 26 775 в месяц (Соцкодекс ст. 244 п. 3)
    R = 12 * (1_000_000 + 1_000_000 * 0.248 * (0.141 + 0.121) + 26_775)
    assert compare.worker_form_ep(R, 'G')['tax'] == pytest.approx(12 * (1_000_000 * 0.248 * 0.819 + 26_775))


# --- ТОО: общий расчёт дивидендов _div_tax (ст. 363 пп. 3), ст. 439 п. 5, ст. 682) и НДС в цене _vat_in_price ---

@pytest.mark.parametrize('kw, expected', [
    ({}, 1_440_000),                                          # совпало: КПН 20% = 1 200 000, дивиденды 4 800 000 x 5% = 240 000
    ({'other_dividends': 994_750_000}, 1_200_000 + 0.15 * 4_800_000),   # ст. 363 пп. 3): порог 230 000 МРП = 994 750 000 по всем дивидендам года
    ({'activity': 'agri'}, 0.03 * 6e6 + 0.05 * 0.97 * 6e6),   # ст. 357 п. 2 пп. 1): 3%
    ({'activity': 'agri_coop'}, 0.06 * 6e6 + 0.05 * 0.94 * 6e6),   # пп. 2): 6%
    ({'activity': 'social'}, 0.05 * 6e6 + 0.05 * 0.95 * 6e6),       # пп. 3): 5% за 2026
    ({'activity': 'social', 'year': 2027}, 870_000),          # пп. 3): 10% с 2027: 600 000 + 5% x 5 400 000
    ({'activity': 'casino'}, 0.25 * 6e6 + 0.05 * 0.75 * 6e6),   # пп. 4): 25%
    ({'distribute_dividends': False}, 1_200_000),             # ст. 13 п. 2 пп. 3): прибыль не распределена
    ({'owner_disability': 'inv12'}, 1_200_000),               # ст. 439 п. 5, ст. 404 п. 1 пп. 1): минус 5000 МРП = 21 625 000, ИПН 0
    ({'owner_disability': 'inv3'}, 1_200_000 + 0.05 * (4_800_000 - 882 * MRP)),   # пп. 2): 882 МРП, 1 249 267,5
    ({'owner_deduction': 2 * 882 * MRP}, 1_200_000),          # пп. 3): родитель двух детей с инвалидностью
    ({'director_no_salary': True}, 0.24 * (6_000_000 - 86_700) + 86_700),   # Р-36 А: ОПВР 2 975 и СО 4 250 в месяц, вычитаются из базы КПН
    ({'director_no_salary': True, 'zero_reading': 'B'}, 1_440_000),
    ({'shareholder': 'nonresident'}, 1_200_000 + 0.15 * 4_800_000),   # ст. 682 п. 1 пп. 5)
    ({'shareholder': 'tax_haven'}, 1_200_000 + 0.20 * 4_800_000),     # ст. 682 п. 2
])
def test_too_conditions(kw, expected):
    assert compare.too(6_000_000, **kw)['tax'] == pytest.approx(expected)


def test_too_vat_in_price_and_errors():
    # ст. 101 п. 1, ст. 503 п. 1: выше 43 250 000 и цена с НДС: НДС 16/116 R и 24% от остатка
    assert compare.too(120_000_000, price_includes_vat=True)['tax'] == pytest.approx(120_000_000 * 16 / 116 + 0.24 * 120_000_000 / 1.16)
    assert compare.too(120_000_000)['tax'] == pytest.approx(28_800_000)
    assert compare.too(24_000_000, price_includes_vat=True)['tax'] == pytest.approx(0.24 * 24_000_000)   # ниже порога НДС нет
    with pytest.raises(ValueError):
        compare.too(6e6, activity='банк')
    with pytest.raises(ValueError):
        compare.too(6e6, shareholder='нерезидент')


@pytest.mark.parametrize('kw, expected', [
    ({}, 975_000),                                            # совпало: 5% = 500 000, дивиденды 9 500 000 x 5% = 475 000
    ({'year': 2027}, 1_450_000),                              # ст. 357 п. 2 пп. 3): 10% с 2027
    ({'nonprofit': True}, 0),                                 # ст. 330: КПН уменьшается на 100%, дивидендов нет
    ({'social_share': 0.89}, 2_400_000),                      # ст. 15 п. 1: меньше 90%: 20% (пп. 5))
    ({'social_share': 0.90}, 975_000),                        # ровно 90%: социальная сфера
    ({'excise_income': 1.0}, 2_400_000),                      # ст. 15 п. 4
    ({'social_share': 0.88, 'art15_p3_share': 0.03}, 975_000),   # ст. 15 п. 3: 88% + 3% = 91%
    ({'social_share': 0.88}, 2_400_000),
    ({'social_share': 0.95, 'reading': 'A'}, 1_046_250),     # Р3.2-11 А: 475 000 + 100 000, дивиденды 9 425 000 x 5%
    ({'shareholder': 'tax_haven'}, 500_000 + 0.20 * 9_500_000),     # ст. 682 п. 2
    ({'shareholder': 'nonresident'}, 500_000 + 0.15 * 9_500_000),   # ст. 682 п. 1 пп. 5)
    ({'shareholder': 'nonresident_25'}, 975_000),             # ст. 682 п. 1 пп. 6): шкала как у резидента
])
def test_too_social_conditions(kw, expected):
    assert compare.too_social(10_000_000, **kw)['tax'] == pytest.approx(expected)


@pytest.mark.parametrize('kw, expected', [
    ({}, 500_000),                                            # совпало: КПН уменьшен на 100% (ст. 739 п. 1 пп. 3)), дивиденды 5%
    ({'registered': False}, 2_400_000),                       # ст. 17 п. 1 пп. 1): не участник
    ({'priority_income': 8_900_000}, 2_400_000),              # пп. 2): доля 89%
    ({'conforms': False}, 2_400_000),                         # ст. 739 п. 4
    ({'ip_income': 10_000_000, 'k': 0.5}, 1_000_000 + 0.05 * 9_000_000),   # ст. 740 п. 2, Р2-4-2 Б: уменьшение 10 000 000 x 0,5 x 20%
    ({'ip_income': 10_000_000, 'k': 0.5, 'literal': True}, 500_000),         # Р2-4-2 А: уменьшение min(5 000 000, 2 000 000)
    ({'info_income': {'testing': 10_000_000}}, 2_400_000),    # ст. 741 п. 2: условия не выполнены
    ({'info_income': {'testing': 10_000_000}, 'info_conditions': dict.fromkeys(
        ('contract_lawful', 'labor_contracts_ok', 'staff_sufficient', 'staff_qualified', 'expenses_match'), True)}, 500_000),
])
def test_too_hub_conditions(kw, expected):
    assert compare.too_hub(10_000_000, 2026, **kw)['tax'] == pytest.approx(expected)


def test_too_simpl_conditions():
    import datetime
    assert compare.too_simpl(10_000_000)['tax'] == pytest.approx(880_000)   # совпало: 4% = 400 000, дивиденды 9 600 000 x 5%
    # ст. 726 ч. 2-4: решение маслихата 2%, принято до 1 декабря 2025: КПН 200 000, дивиденды 9 800 000 x 5%
    assert compare.too_simpl(10_000_000, local_rate=0.02, local_rate_adopted=datetime.date(2025, 11, 20))['tax'] == pytest.approx(690_000)
    # Р-33: решение 09.12.2025 (после 1 декабря): А не действует (880 000), Б действует (690 000)
    late = datetime.date(2025, 12, 9)
    assert compare.too_simpl(10_000_000, local_rate=0.02, local_rate_adopted=late)['tax'] == pytest.approx(880_000)
    assert compare.too_simpl(10_000_000, local_rate=0.02, local_rate_adopted=late, late_decision='valid')['tax'] == pytest.approx(690_000)
    # ст. 723 п. 1 пп. 1): доход КФХ-режима в предел не входит
    assert compare.too_simpl(2_600_000_000) is None
    assert compare.too_simpl(2_600_000_000, farm_income=100_000_000) is not None
    for facts in ({'resident': False}, {'forbidden_activity': True}, {'legal_share_over_25': True}, {'founder_in_other_regime_entity': True},
                  {'founder_uses_regime': True}, {'nonprofit': True}, {'sez_participant': True}):
        assert compare.too_simpl(10_000_000, regime=facts) is None, facts
    assert compare.too_simpl(10_000_000, transition_no_notice=True) is None      # ст. 840 п. 3
    # ст. 723 п. 2 пп. 7): весь доход по договору о совместной деятельности: режима нет; часть: она в общем порядке (КПН 20%)
    assert compare.too_simpl(10_000_000, joint_activity_income=10_000_000) is None
    r = compare.too_simpl(10_000_000, joint_activity_income=2_000_000)
    assert r['tax'] == pytest.approx(0.04 * 8_000_000 + 0.20 * 2_000_000 + 0.05 * (10_000_000 - 320_000 - 400_000))


# --- КФХ и сельхозпроизводители: agri_vat_credit, farm_oyr, farm_special ---

@pytest.mark.parametrize('kw, expected', [
    ({}, 50_000_000 * 0.16 * 0.8),                            # совпало: ст. 490 п. 4: (16% x R - 0 - 0) x 80%
    ({'taxable_turnover': 40_000_000}, 0),                    # ст. 99 п. 4 пп. 1): облагаемый оборот ниже 43 250 000: постановки нет
    ({'mrp_jan1': 5_100}, 0),                                 # ст. 99 п. 4 пп. 2): порог 10 000 МРП на 1 января года (51 000 000)
    ({'own_production': False}, 0),                           # ст. 490 п. 1 пп. 1): только товары собственного производства
    ({'person': 'processor_legal_entity', 'catering': True}, 0),   # п. 1 пп. 2): кроме общественного питания
    ({'person': 'agri_cooperative', 'coop_service_listed': False}, 0),   # п. 1 пп. 3)
    ({'excise_goods': True}, 0),                              # п. 1: кроме подакцизных
    ({'separate_accounting': False}, 0),                      # п. 2
    ({'foreigner': True}, 0),                                 # п. 3
    ({'mixed_vat': 1_000_000, 'p1_turnover_share': 0.5}, (8_000_000 - 500_000) * 0.8),   # п. 2: НДСрз 1 по доле оборота
    ({'vat_purchases': 2_000_000}, (8_000_000 - 2_000_000) * 0.8),   # п. 4: НДСрз
    ({'excess_carried': 1_000_000}, (8_000_000 - 1_000_000) * 0.8),  # п. 4: НДСпр
    ({'export_share': 1.0}, 0),                               # ст. 503 п. 4: экспорт по нулевой ставке
    ({'turnover_before_registration': 43_250_000}, (50_000_000 - 43_250_000) * 0.16 * 0.8),   # ст. 99 п. 5, ст. 101 п. 6
])
def test_agri_vat_credit_conditions(kw, expected):
    assert compare.agri_vat_credit(50_000_000, False, **kw) == pytest.approx(expected)


@pytest.mark.parametrize('args, kw, expected', [
    ((6_000_000, False, False), {}, 1_115_688),               # совпало
    ((6_000_000, False, False), {'agri_share': 0.0}, 1_115_688 + 0.7 * 377_160),   # ст. 363: без дохода от своей сельхозпродукции уменьшения нет
    ((6_000_000, False, False), {'is_farm': False}, 1_115_688 + 0.7 * 377_160 + (2 - 0.6) * MRP * 12),   # не КФХ: ни уменьшения, ни ставки п. 4
    ((6_000_000, False, False), {'sn_agri': False}, 1_115_688 + (2 - 0.6) * MRP * 12),   # ст. 557 п. 3 вместо п. 4
    ((6_000_000, False, False), {'employees': 1}, 1_115_688 + 0.3 * MRP * 12),           # ст. 557 п. 4: 0,3 МРП за работника
    ((6_000_000, False, False), {'mrp_pay': 4_500}, 1_115_688 + 0.6 * (4_500 - MRP) * 12),   # МРП на дату уплаты
    ((6_000_000, True, True), {}, 347_688),                   # совпало: зачёт 0,8 x 16% x 6 000 000 = 768 000
    ((6_000_000, True, True), {'excess_carried': 100_000}, 1_115_688 - 0.8 * (0.16 * 6_000_000 - 100_000)),
    ((6_000_000, True, True), {'foreigner': True}, 1_115_688),       # ст. 490 п. 3
    ((6_000_000, True, True), {'separate_accounting': False}, 1_115_688),   # ст. 490 п. 2
    ((6_000_000, True, True), {'excise_goods': True}, 1_115_688),    # ст. 490 п. 1
    ((43_250_001, False, True), {'turnover_before_registration': 43_250_000}, 5_903_438.127 - 0.128),   # ст. 99 п. 5: зачёт только с оборота после постановки
])
def test_farm_oyr_conditions(args, kw, expected):
    assert compare.farm_oyr(*args, **kw)['tax'] == pytest.approx(expected, abs=0.01)


FS = 1_688_400      # совпало: 0,5% x 12 000 000 + 12 x (ОПВ 100 000 + СО 29 750 + ВОСМС 5 950)


@pytest.mark.parametrize('kw, expected', [
    ({}, FS),
    ({'ip_base': 'min'}, 60_000 + (8_500 + 4_250 + 5_950) * 12),          # Р-7 вариант 'min': база 1 МЗП
    ({'members': 1}, FS + 8_500 * 12 + 4_250 * 12),                       # Соцкодекс ст. 245 п. 2, ст. 248 п. 4 пп. 1): член КФХ с базой 1 МЗП
    ({'exempt': {'ОПВ'}}, FS - 1_200_000),                                # ст. 248 п. 3
    ({'exempt': {'СО'}}, FS - 29_750 * 12),                               # ст. 243 ч. 2
    ({'exempt': {'ВОСМС'}}, FS - 5_950 * 12),                             # ОСМС ст. 28 п. 7 пп. 1)
    ({'other_income': 2_000_000}, FS - 2_000_000 * 0.005 + 2_000_000 * 0.04),   # ст. 728 п. 6 пп. 1): прочий доход по упрощёнке 4%
    ({'other_income': 2_000_000, 'other_regime': 'general'}, FS - 2_000_000 * 0.005 + 2_000_000 * 0.10 + 2 * MRP * 12),   # пп. 2): ИПН 10% и СН 2 МРП
    ({'import_value': 1_000_000}, FS + 160_000),                          # ст. 731 п. 1 пп. 6): НДС на импорт
    ({'other_taxes': 19_300}, FS + 19_300),                               # ст. 731 п. 1 пп. 1) (участок с нарушением), п. 2
    ({'adjustments': 1_000_000}, FS + 5_000),                             # ст. 729 п. 1-3: субсидия, экспорт, списанное обязательство
    ({'adjustments': -1_000_000}, FS - 5_000),                            # ст. 729 п. 4-6: возврат, скидка, двойной учёт
])
def test_farm_special_conditions(kw, expected):
    assert compare.farm_special(12_000_000, **kw)['tax'] == pytest.approx(expected)


def test_farm_special_opv_right_land_vat_deadlines():
    import datetime
    # Соцкодекс ст. 249 п. 1 пп. 2) ч. 4: ОПВ с 1 МЗП при доходе ниже это право: без него ОПВ 5 000 с дохода 50 000
    assert compare.farm_special(600_000, opv_min_mzp=False)['tax'] == pytest.approx(600_000 * 0.005 + (5_000 + 4_250 + 5_950) * 12)
    assert compare.farm_special(12_000_000, land={2: 3_500})['tax'] == pytest.approx(FS)
    for land in ({}, {1: 5_001}, {2: 3_501}, {3: 1_501}, {4: 501}, {2: 3_000, 4: 600}):   # ст. 728 п. 1, 2
        with pytest.raises(ValueError):
            compare.farm_special(12_000_000, land=land)
    with pytest.raises(ValueError):                                       # ст. 728 п. 7
        compare.farm_special(60_000_000, other_income=50_000_000)
    with pytest.raises(ValueError):
        compare.farm_special(12_000_000, vat_obligation_other=True)
    d = compare.farm_special(12_000_000, with_deadlines=True)['deadlines']
    assert d['ИПН январь-сентябрь'] == datetime.date(2026, 11, 10)        # ст. 732 п. 1 пп. 1), вторник
    assert d['ИПН октябрь-декабрь'] == datetime.date(2027, 4, 12)         # пп. 2): 10.04.2027 суббота, перенос ст. 64 п. 2
    assert d['декларация'] == datetime.date(2027, 3, 31)                  # ст. 733 п. 2


# --- таблица форм: form_kw передаёт условия функциям форм ---

def test_table_form_kw():
    import datetime
    def cell(form, col, R=6_000_000.0, **kw):
        return compare.table((R,), form_kw=kw).set_index('форма').loc[form, col]
    g = 500_000                                                           # затраты в месяц
    # Соцкодекс ст. 251 п. 1: ОПВР 5% с 2028: g / 1,1778, человеку остаётся меньше
    assert cell('найм', 'остаётся', **{'найм': {'year': 2028}}) == pytest.approx(
        12 * (0.88 * g / 1.1778) - 0.1 * (12 * 0.88 * g / 1.1778 - 360 * MRP), abs=0.01)
    # ст. 248 п. 6: родился до 1975, без ОПВР: множитель 1,1278
    assert cell('найм', 'налоги', **{'найм': {'born_before_1975': True}}) == pytest.approx(
        12 * (g - g / 1.1278) + 12 * 0.12 * g / 1.1278 + 0.1 * (12 * 0.88 * g / 1.1278 - 360 * MRP), abs=0.01)
    # НК ст. 718 п. 2: иностранец не самозанятый
    assert not cell('самозанятый', 'доступна', **{'самозанятый': {'conditions': {'citizen': False, 'allowed_activity': True, 'uses_workers': False}}})
    # ст. 726: ставка маслихата 2%
    simpl_soc = 12 * 0.1 * g + 12 * 0.05 * g + 12 * 0.05 * 1.4 * MZP
    assert cell('ИП упрощёнка', 'налоги', **{'ИП упрощёнка': {'local_rate': 0.02, 'local_rate_adopted': datetime.date(2025, 11, 1)}}) == pytest.approx(
        6_000_000 * 0.02 + simpl_soc)
    # Р-7 'min': база 1 МЗП
    assert cell('ИП упрощёнка', 'налоги', **{'ИП упрощёнка': {'ip_base': 'min'}}) == pytest.approx(
        6_000_000 * 0.04 + 12 * 0.1 * MZP + 12 * 0.05 * MZP + 12 * 0.05 * 1.4 * MZP)
    # ст. 723: ИП-нерезидент (Р3.9-145 А) и запрет
    assert not cell('ИП упрощёнка', 'доступна', **{'ИП упрощёнка': {'regime': {'resident': False}}})
    # Р3.4-1 Б: СО за себя вычитается, ИПН меньше на 10% x 300 000
    base = 6_000_000 - 12 * 0.1 * g - 12 * 0.05 * 1.4 * MZP - 360 * MRP
    other = 12 * 0.1 * g + 12 * 0.05 * g + 12 * 0.05 * 1.4 * MZP + 12 * 2 * MRP
    assert cell('ИП общий', 'налоги', **{'ИП общий': {'so_deductible': True}}) == pytest.approx(0.1 * (base - 12 * 0.05 * g) + other)
    # ст. 101 п. 1: выше порога и цена с НДС: доход без НДС R x 100/116
    R = 60_000_000.0
    inc = R * 100 / 116
    exp_net = inc - (0.1 * (inc - 12 * 0.1 * 50 * MZP - 12 * 0.05 * 1.4 * MZP - 360 * MRP) + 12 * 0.1 * 50 * MZP + 12 * 0.05 * 7 * MZP
                     + 12 * 0.05 * 1.4 * MZP + 12 * 2 * MRP)
    assert cell('ИП общий', 'остаётся', R=R, **{'ИП общий': {'price_includes_vat': True}}) == pytest.approx(exp_net)
    # ст. 357 п. 2 пп. 3): ТОО социальной сферы 5%
    assert cell('ТОО с дивидендами', 'налоги', **{'ТОО с дивидендами': {'activity': 'social'}}) == pytest.approx(6_000_000 * 0.05 + 6_000_000 * 0.95 * 0.05)
    with pytest.raises(ValueError):
        compare.table((1e6,), form_kw={'ИП': {}})
