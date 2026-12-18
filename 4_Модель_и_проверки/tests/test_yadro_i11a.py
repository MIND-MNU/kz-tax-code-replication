"""Задание I11a: правки ядра по возвратам аудиторов узкого перепрогона (формы занятости, взносы, НДС популяции). Запись: docs/v5/yadro/i11a.md.

Ожидаемые числа посчитаны по тексту нормы (формула в комментарии), функцию с тем же умолчанием для ожидаемого значения не вызываем.
МРП 4 325, МЗП 85 000 (2026)."""
import pytest

MRP, MZP = 4325, 85000
BASE = 30 * MRP          # базовый вычет НК ст. 403: 30 МРП в месяц


# --- 1. nk/compare.py::_worker(foreigner_temp): ВОСМС иностранца (закон об ОСМС ст. 14 п. 2 ч. 2) ---
# Иностранец без постоянного проживания: СО нет (Соцкодекс ст. 243 ч. 3), ВОСМС нет (ОСМС ст. 14 п. 2 ч. 2, sources/osms/st_0014.txt:21
# «Плательщиками взносов не являются иностранцы и лица без гражданства, за исключением лиц, постоянно проживающих ...»), ООСМС 3 % есть
# (ст. 27 п. 3 исключения нет). Работник: ИПН 10 % x (g - ОПВ 10 % - 30 МРП), ОПВ 10 %; работодатель: ОПВР 3,5 %, ООСМС 3 %,
# СН 6 % x (g - ОПВ) (НК ст. 556 п. 2 пп. 1)), у ИП 1 МРП (ст. 557 п. 3), на упрощёнке 0 (ст. 722 п. 4 пп. 1)).

def _ft(g, employer):
    ipn = 0.1 * (0.9 * g - BASE)
    return 12 * (ipn + 0.1 * g + 0.035 * g + 0.03 * g + employer)


def test_i11a_1_worker_form_foreigner_no_vosms():
    from nk import compare
    g = 4_186_080 / 12 / (1 + 0.035 + 0.03 + 0.06 * 0.9)                 # R = 12 g (1 + 0,119)
    assert _ft(g, 0.054 * g) == pytest.approx(1_000_241.66, abs=0.01)
    assert compare.worker_form(4_186_080, foreigner_temp=True)['tax'] == pytest.approx(_ft(g, 0.054 * g), abs=0.05)   # было 1 064 397,39
    # Р3.6-4 вариант Б: и ОПВ нет; СН с g: R = 12 g x 1,125
    g = 4_186_080 / 12 / 1.125
    assert compare.worker_form(4_186_080, foreigner_temp=True, foreigner_opv='B')['tax'] == pytest.approx(
        12 * (0.1 * (g - BASE) + 0.125 * g), abs=0.05)                     # 681 516, было 744 988,86


def test_i11a_1_hire_forms_foreigner_no_vosms():
    from nk import compare
    g = 6_976_800 / 12 / 1.119
    assert compare._hire_form(6_976_800, lambda g, sn: sn, foreigner_temp=True)['tax'] == pytest.approx(_ft(g, 0.054 * g), abs=1)   # 1 770 869, было 1 877 796
    g = (6_711_900 / 12 - MRP) / 1.065                                     # ИП: 12 g x 1,065 + 12 МРП = R
    assert compare.worker_form_ip(6_711_900, foreigner_temp=True)['tax'] == pytest.approx(_ft(g, MRP), abs=1)                        # 1 490 848, было 1 603 411
    g = 6_660_000 / 12 / 1.065
    assert compare.worker_form_simpl(6_660_000, foreigner_temp=True)['tax'] == pytest.approx(_ft(g, 0.0), abs=1)                     # 1 438 948, было 1 551 511


def test_i11a_1_worker_form_saved_behaviour():
    from nk import compare
    # совпало (карточка nk.compare__worker_form): обычный работник 1 179 180; Р-28 Б (только СО снят) 1 064 397,39: правка их не меняет
    assert compare.worker_form(4_186_080)['tax'] == pytest.approx(1_179_180, abs=0.05)
    assert compare.worker_form(4_186_080, exempt={'СО'})['tax'] == pytest.approx(1_064_397.39, abs=0.05)


# --- 2. nk/compare.py::worker_form_ep: пенсионер без доли СО (Соцкодекс ст. 243 ч. 2, НК ст. 822 п. 1 ч. 2) ---
# Соцкодекс ст. 243 ч. 2 (sources/social/st_0243.txt:11): «Лица, достигшие возраста, предусмотренного статьей 207 настоящего Кодекса, не подлежат
# обязательному социальному страхованию»; НК ст. 822 п. 1 ч. 2: ставка ЕП снижается на долю социальных платежей, от которых работник освобождён.
# Пенсионер: снимаются все пять долей (ОПВ, ОПВР, СО, ВОСМС, ООСМС), как PENSIONER в _worker. Остаётся доля ИПН 7,3 % (ст. 822 п. 2) от 24,8 %.

def test_i11a_2_worker_form_ep_pensioner_no_so():
    from nk import compare
    pens = ('opv', 'opvr', 'so', 'vosms', 'oosms')
    R = 12 * 100_000 * (1 + 0.248 * 0.443)                  # 1 331 836,8; у работодателя своих долей нет, доход работника = R
    assert compare.worker_form_ep(R, exempt=pens)['tax'] == pytest.approx(R * 0.248 * 0.073)      # 24 111,57 (было 80 290,96 без 'so')
    assert compare.worker_form_ep(R, exempt=pens)['tax'] == pytest.approx(24_111.57, abs=0.01)
    # Р3.9-174: А доля ИПН от номинальной ставки, Б от сниженной 24,8 % x 7,3 %
    assert compare.worker_form_ep(1_200_000, exempt=pens)['net'] == pytest.approx(1_200_000 * (1 - 0.248 * 0.073))           # 1 178 275,20
    assert compare.worker_form_ep(1_200_000, exempt=pens, ipn_share_reading='B')['net'] == pytest.approx(1_198_414.09, abs=0.01)
    # согласовано с _worker(pensioner=True): там СО тоже снят
    assert compare.PENSIONER >= {'СО'}
    # совпало (карточка): обычный работник 12 x 100 000 x 24,8 % = 297 600
    assert compare.worker_form_ep(R)['tax'] == pytest.approx(297_600)


# --- 3, 9. nk/total.py::worker(osms_exempt_disabled), nk/ipn/worker.py::withhold_year, ::social_deduction('inv3') ---
# Закон об ОСМС ст. 26 п. 1 пп. 12) (sources/osms/st_0026.txt:16) «лица с инвалидностью» (любая группа); ст. 28 п. 7 пп. 1): освобождены от взносов;
# ст. 27 п. 3 пп. 1): работодатель освобождён от отчислений. НК ст. 404 п. 1 пп. 2) абз. 2 (sources/nk/st_0404.txt:5): 882 МРП «лицом с инвалидностью
# третьей группы». Зарплата 500 000: ВОСМС 2 % = 10 000 в месяц, ООСМС 3 % = 15 000.

@pytest.mark.parametrize('dis', ['inv12', 'inv3'])
def test_i11a_3_worker_disabled_osms_by_norm(dis):
    from nk import total
    t = total.worker(500_000, disability=dis)['taxes']          # по норме (умолчание True): оба 0
    assert t['ВОСМС'] == 0 and t['ООСМС'] == 0


@pytest.mark.parametrize('dis', ['inv12', 'inv3'])
def test_i11a_9_osms_exempt_disabled_false_same_for_all_groups(dis):
    from nk import total
    # False: расчёт «как без освобождения» (не норма) одинаково для групп: ВОСМС 12 x 10 000, ООСМС 12 x 15 000
    # было: inv12 ВОСМС 0 и ООСМС 180 000 (смешанно), inv3 120 000 и 180 000
    t = total.worker(500_000, disability=dis, osms_exempt_disabled=False)['taxes']
    assert t['ВОСМС'] == pytest.approx(120_000) and t['ООСМС'] == pytest.approx(180_000)


def test_i11a_9_inv12_false_vosms_and_ipn():
    from nk import total
    # E7: 2 500 000 в месяц, inv12, False: ВОСМС 2 % с предела 20 МЗП = 34 000 в месяц, 408 000 за год (было 0)
    t = total.worker(2_500_000, disability='inv12', osms_exempt_disabled=False)['taxes']
    assert t['ВОСМС'] == pytest.approx(12 * 0.02 * 20 * MZP)


def test_i11a_3_social_deduction_inv3_and_withhold_year():
    from nk.ipn.worker import social_deduction, withhold_year
    assert social_deduction('inv3') == pytest.approx(882 * MRP)          # 3 814 650, было ValueError
    rows = withhold_year([500_000] * 12, social_group='inv3')
    assert sum(r.vosms for r in rows) == 0                                # ст. 28 п. 7 пп. 1): было 120 000 (освобождался только 'inv12')
    # ИПН: 10 % x (12 x (500 000 - ОПВ 50 000 - 30 МРП) - 882 МРП) = 10 % x (3 843 000 - 3 814 650) = 2 835
    assert sum(r.ipn_withheld for r in rows) == pytest.approx(2_835)
    # 'other' (иные основания пп. 2), 3)): освобождения нет, как было
    assert sum(r.vosms for r in withhold_year([500_000] * 12, social_group='other')) == pytest.approx(120_000)
    with pytest.raises(ValueError):
        social_deduction('inv4')


# --- 4. nk/social/sn.py::sn_employer: 0,6 МРП только у КФХ (НК ст. 558 п. 2 пп. 1), sources/nk/st_0558.txt:7-8) ---

def test_i11a_4_sn_employer_kfh_only():
    from nk.social.sn import sn_employer
    # ЧП: ставки ст. 557 п. 3 (ст. 558 п. 2 пп. 2)): за себя 2 МРП = 8 650 при любом agri (было 2 595 = 0,6 МРП)
    assert sn_employer(0, True, payer='private_practice') == pytest.approx(2 * MRP)
    # ИП, не КФХ, с одним работником: 2 + 1 МРП = 12 975 при agri=True (было 0,9 МРП = 3 892,5)
    assert sn_employer(0, True, payer='ip', employees_with_income=1) == pytest.approx(3 * MRP)
    # КФХ по сельхоздеятельности: ст. 557 п. 4: 0,6 + 0,3 МРП = 3 892,5; без agri ставки п. 3
    assert sn_employer(0, True, payer='kfh', employees_with_income=1) == pytest.approx(0.9 * MRP)
    assert sn_employer(0, False, payer='kfh', employees_with_income=1) == pytest.approx(3 * MRP)
    # юрлицо: 1,8 % (ст. 557 п. 2, ст. 558 п. 1) без изменения
    assert sn_employer(1_000_000, True) == pytest.approx(18_000)


# --- 5. ОПВР самозанятого (развилка Р-38): одна константа nk.social.rules.OPVR_SELF_READING = 'B' ---
# Соцкодекс ст. 1 пп. 119) (sources/social/st_0001.txt:138): агент по уплате ОПВР, в том числе «физическое лицо, применяющее специальный налоговый
# режим для самозанятых»; ст. 248 п. 6 ч. 3 пп. 6) (sources/social/st_0248.txt:26, 32): «освобождается агент за: ... лиц, родившихся до 1 января 1975 года».
# Самозанятый 1970 года рождения, доход 100 000 в месяц: ставка ОПВР 1 % (ст. 101-1 п. 5) не применяется: 0; вариант А: 12 x 1 000 = 12 000.

def test_i11a_5_opvr_self_one_default():
    from datetime import date
    from nk import total
    from nk.social import rules
    from nk.social.contrib import opvr, employer_cost
    assert rules.OPVR_SELF_READING == 'B'
    b70 = date(1970, 1, 1)
    # все четыре места дают одно и то же по умолчанию
    assert total.self_employed(100_000, category='born_before_1975')['taxes']['ОПВР'] == 0          # было 12 000 (А)
    assert rules.self_employed_contrib(100_000, birth=b70)['opvr'] == 0                             # было 1 000 (А)
    assert opvr(100_000, payee_kind='self_employed', birth=b70) == 0
    assert employer_cost(100_000, payee_kind='self_employed', birth=b70).opvr == 0
    # вариант А переключателем везде
    assert total.self_employed(100_000, category='born_before_1975', opvr_self_reading='A')['taxes']['ОПВР'] == pytest.approx(12_000)
    assert rules.self_employed_contrib(100_000, birth=b70, opvr_exempt_reading='A')['opvr'] == pytest.approx(1_000)
    assert opvr(100_000, payee_kind='self_employed', birth=b70, opvr_self_reading='A') == pytest.approx(1_000)
    assert employer_cost(100_000, payee_kind='self_employed', birth=b70, opvr_self_reading='A').opvr == pytest.approx(1_000)
    # совпало: самозанятый без освобождения 1 %; работник 1970 года (агент за работника) 0 при любом прочтении
    assert opvr(50_000, payee_kind='self_employed') == pytest.approx(500)
    assert opvr(500_000, birth=b70, opvr_self_reading='A') == 0
    with pytest.raises(ValueError):
        opvr(50_000, payee_kind='self_employed', opvr_self_reading='Б')


# --- 6. nk/regimes/core.py::unified_payment(medium_vosms): ВОСМС и ООСМС среднего предприятия одним прочтением; vosms(ep_employer) и Р-11 ---
# Закон об ОСМС ст. 28 п. 5-1 (sources/osms/st_0028.txt:20) и ст. 27 п. 2-1 (st_0027.txt:15): объект ВОСМС и ООСМС в ЕП только у субъекта микро- и
# малого предпринимательства. У среднего общие нормы: ВОСМС 2 % (ст. 28 п. 1, 5; не больше 20 МЗП п. 5-2), ООСМС 3 % (ст. 27 п. 1, 2; 40 МЗП п. 2-2).
# Зарплата 300 000: ЕП без долей ВОСМС 8,1 % и ООСМС 12,1 %: 300 000 x 24,8 % x 79,8 % = 59 371,2; плюс ВОСМС 6 000 и ООСМС 9 000 = 74 371,2.

def test_i11a_6_unified_medium_one_reading():
    from nk.regimes.core import unified_payment
    r = unified_payment(300_000, employer_size='medium')
    assert r['parts']['vosms'] == pytest.approx(6_000) and r['parts']['oosms'] == pytest.approx(9_000)   # было 0 и 9 002,4 (доля ЕП)
    assert r['total'] == pytest.approx(300_000 * 0.248 * (1 - 0.081 - 0.121) + 6_000 + 9_000)          # 74 371,2, было 68 373,6
    assert r['withheld_from_worker'] == pytest.approx(300_000 * 0.248 * (0.073 + 0.403) + 6_000)
    # потолки общих норм: 3 000 000: ВОСМС 2 % x 20 МЗП = 34 000, ООСМС 3 % x 40 МЗП = 102 000 (больше дохода нет: 3 % x 3 000 000 = 90 000)
    r = unified_payment(3_000_000, employer_size='medium')
    assert r['parts']['vosms'] == pytest.approx(34_000) and r['parts']['oosms'] == pytest.approx(90_000)
    # второе прочтение 'share' (доли как у малого) и прежнее 'none'
    assert unified_payment(300_000, employer_size='medium', medium_vosms='share')['total'] == pytest.approx(74_400)
    assert unified_payment(300_000, employer_size='medium', medium_vosms='none')['total'] == pytest.approx(68_373.6)
    # освобождение работника (ст. 822 п. 1 ч. 2) действует и на общие ВОСМС, ООСМС
    r = unified_payment(300_000, employer_size='medium', exempt=('vosms', 'oosms'))
    assert r['parts']['vosms'] == 0 and r['parts']['oosms'] == 0
    # совпало: малое предприятие, доли ЕП (ст. 28 п. 1-1, ст. 27 п. 1-1)
    assert unified_payment(300_000, employer_size='small')['total'] == pytest.approx(74_400)


def test_i11a_6_vosms_ep_employer_r11():
    from nk.ipn.worker import vosms
    from nk.regimes.core import unified_payment
    # доля ВОСМС в ЕП 8,1 % x 24,8 % (ст. 28 п. 1-1); Р-11 А: без потолка; 3 000 000: 60 264
    assert vosms(3_000_000, ep_employer=True, ep_variant='A') == pytest.approx(3_000_000 * 0.248 * 0.081)
    assert vosms(3_000_000, ep_employer=True, ep_variant='A') == pytest.approx(unified_payment(3_000_000, variant='A')['parts']['vosms'])
    # умолчание Р-11 после п. 16 (дополнение к п. 6): 'B', как unified_payment: 34 149,6 (было 'A': 60 264)
    assert vosms(3_000_000, ep_employer=True) == pytest.approx(unified_payment(3_000_000)['parts']['vosms']) == pytest.approx(1_700_000 * 0.248 * 0.081)
    # Р-11 Б: потолок 20 МЗП = 1 700 000 (ст. 28 п. 5-2): 34 149,6, как unified_payment(variant='B')
    assert vosms(3_000_000, ep_employer=True, ep_variant='B') == pytest.approx(1_700_000 * 0.248 * 0.081)
    assert vosms(3_000_000, ep_employer=True, ep_variant='B') == pytest.approx(unified_payment(3_000_000, variant='B')['parts']['vosms'])
    # Р-11 Г: не больше 20 МЗП x 2 % = 34 000
    assert vosms(3_000_000, ep_employer=True, ep_variant='D') == pytest.approx(34_000)
    # совпало: ниже потолка без изменения, 300 000 x 0,248 x 0,081 = 6 026,40
    assert vosms(300_000, ep_employer=True) == pytest.approx(6_026.40)
    with pytest.raises(ValueError):
        vosms(300_000, ep_employer=True, ep_variant='Б')


# --- 7. nk/vat_pop.py first_year_start: умолчание 'day' (НК ст. 101 п. 3, ст. 99 п. 5) ---
# Ст. 101 п. 3 (sources/nk/st_0101.txt:8): заявление «не позднее пяти рабочих дней со дня превышения предельного порога оборота»; ст. 99 п. 5
# (sources/nk/st_0099.txt:16): постановка «с даты представления такого заявления». Порог 10 000 МРП = 43 250 000 (ст. 99 п. 4 пп. 2)).
# Оборот 120 000 000 равномерно: превышение на 43,25 / 120 доле года; учёт с этого дня (в пределах пяти рабочих дней): доля 1 - 43,25 / 120 = 0,6396.
# Прежнее умолчание 'month' (с 1-го числа следующего месяца, 7 / 12 = 0,5833) уходит за пять рабочих дней.

def test_i11a_7_first_year_start_day_default():
    import inspect
    from nk import vat_pop
    assert inspect.signature(vat_pop.analyse).parameters['first_year_start'].default == 'day'     # было 'month'
    assert vat_pop._first_year_share(120_000_000, 43_250_000, 'day') == pytest.approx(1 - 43.25 / 120)
    assert vat_pop._first_year_share(120_000_000, 43_250_000, 'month') == pytest.approx(7 / 12)
    # субъект 46 популяции (оборот 58 595 531, экспорт 9 491 296, закупки 24 972 200): по умолчанию доля со дня превышения
    T, X, P = 58_595_531, 9_491_296, 24_972_200
    s, _ = vat_pop.analyse(vat_first_year={46})
    assert s.loc[46, 'vat_year_share'] == pytest.approx(1 - 43_250_000 / T)
    assert s.loc[46, 'vat_payable'] == pytest.approx((0.16 * (T - X) - 0.16 * P) * (1 - 43_250_000 / T))


# --- 8. Края AU2: osms_employer 2017 год, vat_accrued (предел уменьшения и условия ст. 464 по ставкам) ---

def test_i11a_8_osms_employer_2017():
    from nk.social.contrib import osms_employer
    # закон об ОСМС ст. 27 п. 1 (sources/osms/st_0027.txt:3): «с 1 июля 2017 года – 1 процента»: июль 2017, 500 000: 5 000; март 2017: ставки нет, 0
    assert osms_employer(500_000, year=2017, month=7) == pytest.approx(5_000)
    assert osms_employer(500_000, year=2017, month=3) == 0                   # было 5 000 (1 % за любой месяц 2017)
    with pytest.raises(ValueError):
        osms_employer(500_000, year=2017)
    # совпало: 2026 3 % = 15 000, 2019 1,5 % = 7 500 (month не влияет)
    assert osms_employer(500_000) == pytest.approx(15_000)
    assert osms_employer(500_000, year=2019) == pytest.approx(7_500)


def test_i11a_8_vat_accrued_limits_and_flags():
    from nk.nds.payment import vat_accrued
    # НК ст. 464 п. 6 (sources/nk/st_0464.txt:13): уменьшение «не должна превышать размер ранее отраженного ... оборота», ставку не выделяет:
    # возврат лекарств -1 000 000 при ранее отражённом обороте по 5 % 600 000: уменьшение 600 000 x 5 % = 30 000 (было без предела 50 000)
    assert vat_accrued(1_000_000, adjustments_reduced=-1_000_000, adjustment_decrease_limit_reduced=600_000) == pytest.approx(160_000 - 30_000)
    assert vat_accrued(1_000_000, adjustments_press=-1_000_000, adjustment_decrease_limit_press=200_000) == pytest.approx(160_000 - 20_000)
    # ст. 464 п. 3 (строка 10): исправление ошибки снимает только свою корректировку: ошибка по общей ставке -200 000, корректировка по 5 % -1 000 000
    # остаётся: 160 000 - 50 000 = 110 000 (было: все корректировки периода сняты, 160 000)
    assert vat_accrued(1_000_000, adjustments_464_465=-200_000, adjustments_reduced=-1_000_000, error_correction=True,
                       flagged_rates=('std',)) == pytest.approx(110_000)
    # совпало: по умолчанию условие относится к корректировкам всех ставок вызова; 1 000 000 и -200 000 при error_correction: 160 000
    assert vat_accrued(1_000_000, adjustments_464_465=-200_000, error_correction=True) == pytest.approx(160_000)
    assert vat_accrued(1_000_000, adjustments_464_465=-1_000_000, adjustment_decrease_limit=500_000) == pytest.approx(80_000)
    with pytest.raises(ValueError):
        vat_accrued(1_000_000, flagged_rates=('общая',))


# --- 14. nk/total.py::self_employed, ::worker, category='service_pension': ВОСМС и ООСМС (закон об ОСМС ст. 26 п. 1 пп. 7)) ---
# Ст. 26 п. 1 пп. 7) (sources/osms/st_0026.txt:12): «получатели пенсионных выплат, в том числе ветераны Великой Отечественной войны» (условия «неработающие»
# нет); ст. 28 п. 7 пп. 1): освобождены от взносов; ст. 27 п. 3 пп. 1): работодатель освобождён за лиц пп. 7). Получатель пенсии за выслугу лет.

def test_i11a_14_service_pension_osms():
    from nk import total
    t = total.self_employed(100_000, category='service_pension')['taxes']
    assert t['ВОСМС'] == 0                                         # было 12 000
    w = total.worker(500_000, category='service_pension')['taxes']
    assert w['ВОСМС'] == 0 and w['ООСМС'] == 0                     # было 120 000 и 180 000
    # ИПН 10 % x 12 x (500 000 - 30 МРП) = 444 300 (ОПВ нет: Соцкодекс ст. 248 п. 3 пп. 4), ВОСМС нет: вычетов ст. 402 нет); СН 6 % x 500 000 x 12
    assert w['ИПН'] == pytest.approx(0.1 * 12 * (500_000 - BASE)) and w['СН'] == pytest.approx(360_000)
    # единая логика: self_employed принимает osms_ground, как worker (ст. 26 п. 1 пп. 11) многодетная мать с подвеской)
    assert total.self_employed(100_000, osms_ground='11')['taxes']['ВОСМС'] == 0
    assert total.worker(500_000, osms_ground='7')['taxes']['ООСМС'] == 0
    # совпало: обычный самозанятый ВОСМС 1 % x 100 000 x 12 = 12 000
    assert total.self_employed(100_000)['taxes']['ВОСМС'] == pytest.approx(12_000)


# --- 15. nk/total.py::ip_general(suspended=True): ВОСМС как самостоятельный плательщик ---
# Закон об ОСМС ст. 28 п. 5 ч. 2 (sources/osms/st_0028.txt:18): объект ИП 1,4 МЗП «за исключением ... приостановивших представление налоговой отчетности»;
# п. 6 (строка 25): объект самостоятельных плательщиков, в том числе приостановивших ИП, 1 МЗП; п. 4 (строка 15): 5 %. 5 % x 85 000 x 12 = 51 000.

def test_i11a_15_ip_general_suspended_vosms():
    from nk import total
    assert total.ip_general(10_000_000, suspended=True)['taxes']['ВОСМС за себя'] == pytest.approx(0.05 * MZP * 12)     # было 71 400
    assert total.ip_simplified([1_000_000] * 12, suspended=True)['taxes']['ВОСМС за себя'] == pytest.approx(51_000)       # то же у упрощёнки
    # совпало: без приостановления 5 % x 1,4 МЗП x 12 = 71 400
    assert total.ip_general(10_000_000)['taxes']['ВОСМС за себя'] == pytest.approx(0.05 * 1.4 * MZP * 12)


# --- 13. nk/run2.py::subj_wave2: транспорт юрлица - сельхозпроизводителя (НК ст. 563 п. 3 пп. 1), ст. 566 п. 2) ---
# Ст. 563 п. 3 пп. 1) (sources/nk/st_0563.txt:8): не являются плательщиками «юридические лица – производители сельскохозяйственной продукции, указанные в
# подпунктах 1) и 2) пункта 2 статьи 357 ... – по ... специализированной сельскохозяйственной технике, включенной в перечень»; ст. 566 п. 2
# (sources/nk/st_0566.txt:3): они же исчисляют налог, «за исключением транспортных средств, указанных в подпункте 1) пункта 3 статьи 563 ..., с правом
# уменьшения на 70 процентов суммы налога».

def test_i11a_13_subj_wave2_agri_legal_transport():
    from types import SimpleNamespace
    from nk.run2 import subj_wave2
    from nk.transport.tax import Vehicle, annual_tax
    row = SimpleNamespace(type='too_general_small', vehicles_count=0, vehicles_engine_cc_avg=0, property_book_value=0,
                          payments_to_nonresidents=0, eaeu_import_purchases=0)
    tractor = Vehicle('tractor', year_made=2021, agri_specialized=True)
    car = Vehicle('car', engine_cc=2000, year_made=2021)
    assert subj_wave2(row, vehicles=[tractor], agri_producer=True)['Транспорт организации'] == 0                 # было 12 975
    # легковой: налог по ст. 565 (годовая сумма annual_tax) x (1 - 70 %)
    assert subj_wave2(row, vehicles=[car], agri_producer=True)['Транспорт организации'] == pytest.approx(0.3 * annual_tax(car, 2026), abs=0.01)
    # ч. 2 п. 3 ст. 563: спецтехника, переданная в пользование, облагается полностью
    assert subj_wave2(row, vehicles=[tractor], agri_producer=True, vehicles_transferred_to_use=True)['Транспорт организации'] == \
        pytest.approx(annual_tax(tractor, 2026))
    # совпало: не сельхозпроизводитель платит полный налог
    assert subj_wave2(row, vehicles=[tractor, car])['Транспорт организации'] == pytest.approx(annual_tax(tractor, 2026) + annual_tax(car, 2026), abs=0.01)


# --- 11. nk/analysis/kpn_priznaki.py::agri_vat: НДС в нагрузке года, без отрицательного payable (НК ст. 510 п. 1) ---
# Ст. 510 п. 1 (sources/nk/st_0510.txt:2): превышение зачёта над начисленным зачитывается в счёт предстоящих платежей: в нагрузку года max(к уплате, 0) при
# умолчании VAT_EXCESS='carry'. 12 субъектов с НДС к уплате: 65 850 824; по ст. 490 п. 4 (80 % дополнительного зачёта) 20 %: 13 170 165.
# 5 экспортёров с превышением (id 102, 860, 1027, 1485, 1565): 0 (было: суммы столбцов -33 192 945 и -85 873 604).

def test_i11a_11_agri_vat_burden(tmp_path):
    from nk.analysis import kpn_priznaki
    rows = kpn_priznaki.agri_vat(tmp_path / 'z.csv')
    assert len(rows) == 17 and all(x['НДС_без_490'] >= 0 and x['НДС_ст490'] >= 0 for x in rows)
    assert sum(x['НДС_без_490'] for x in rows) == 65_850_824
    assert sum(x['НДС_ст490'] for x in rows) == 13_170_165
    assert {x['subject_id'] for x in rows if x['НДС_без_490'] == 0} == {102, 860, 1027, 1485, 1565}
    # переключатель: при возврате превышения (ст. 125 п. 2 пп. 1)) нагрузка экспортёров отрицательная на сумму возврата, не больше превышения
    rr = kpn_priznaki.agri_vat(tmp_path / 'r.csv', vat_excess='refund')
    assert all(x['НДС_без_490'] <= 0 for x in rr if x['subject_id'] in {102, 860, 1027, 1485, 1565})


# --- 12. Знаменатель «годовой налог» мерок 11.18 (решения Д3-6, Д3-11; nk/analysis/admin_load.py::denominators) ---
# КФХ 673: налог КФХ 0,5 % (НК ст. 730) 326 792; взносы главы по минимальной базе: СО 5 % x 85 000 x 12 = 51 000 (Соцкодекс ст. 244 п. 1, 245 п. 2),
# ВОСМС 5 % x 1,4 x 85 000 x 12 = 71 400 (ОСМС ст. 28 п. 3): 326 792 + 122 400 = 449 192 (прежняя мерка Н3.4-10);
# штраф КоАП ст. 272 ч. 2 малому 30 МРП = 129 750: 129 750 / 449 192 = 28,9 %. С платежами работодателя (НК ст. 731 п. 2) знаменатель 2 364 385: 5,5 %.

def test_i11a_12_denominator_kfh_673():
    import pandas as pd
    from nk.analysis import admin_load as A
    from nk.population.generator import subjects
    s = subjects()
    r = next(s[s.subject_id == 673].itertuples())
    dn = A.denominators(r, 'КФХ')
    assert round(dn['denominator'] - dn['employer']) == 326_792 + 51_000 + 71_400 == 449_192
    assert round(dn['with_opv'] - dn['denominator']) == 102_000                  # ОПВ 10 % x 85 000 x 12 (Соцкодекс ст. 249 п. 1 пп. 2))
    assert round(129_750 / (dn['denominator'] - dn['employer']), 3) == 0.289
    assert round(129_750 / dn['denominator'], 3) == 0.055
    full = A.denominators(r, 'КФХ', ip_base='full')                              # вариант Р-7: полная база
    p = pd.read_csv(A.ROOT / 'data/results/v3_poisk.csv').set_index('subject_id')
    assert abs(full['with_opv'] - p.loc[673, 'baseline_without_vat']) < 1


# --- 16. Экономия дробления и сравнение путей без двойного вычета зачёта (вердикт аудита по Н-20; nk/vat_pop.py::analyse, nk/analysis/poisk.py::_vat) ---
# Денежные потоки (НК ст. 502 п. 1: к уплате = начислено - зачёт; ст. 467 п. 1, ст. 503 п. 4: экспорт 0 %; ст. 99 п. 4 пп. 1): порог 10 000 МРП; ст. 510 п. 1):
# продавец несёт НДС (цена та же): общий режим 0,16 x P поставщику + 0,16 x (T - x) - 0,16 x P в бюджет = 0,16 x (T - x); дробление 0,16 x P; экономия 0,16 x (T - x - P).
# Кандидат id 46 (ТОО малое): T = 58 595 531, экспорт x = 9 491 296, P = 24 972 200: 0,16 x 24 132 035 = 3 861 125,6 (было 0,16 x (T - x - 2P) < 0).
# Экспорт не подтверждён (весь оборот 16 %, как без экспорта): 0,16 x (T - P) = 0,16 x 33 623 331 = 5 379 732,96.
# Покупатель несёт НДС (сверху цены): общий режим 0,16 x P - 0,16 x P (зачёт) = 0, дробление 0,16 x P без зачёта: экономия -0,16 x P = -3 995 552.

def test_i11a_16_split_saving_cash_flows():
    from nk.vat_pop import analyse
    _, c = analyse()
    r = c[c.subject_id == 46].iloc[0]
    assert r.saving == pytest.approx(0.16 * (58_595_531 - 9_491_296 - 24_972_200)) == pytest.approx(3_861_125.6)
    assert int((c.saving > 0).sum()) == 52 and round(c[c.saving > 0].saving.sum() / 1e6, 2) == 131.49 and round(c.saving.max() / 1e6, 2) == 5.90
    _, u = analyse(vat_export='unconfirmed')
    assert u[u.subject_id == 46].iloc[0].saving == pytest.approx(0.16 * (58_595_531 - 24_972_200))
    _, b = analyse(vat_bearer='buyer')
    assert b[b.subject_id == 46].iloc[0].saving == pytest.approx(-0.16 * 24_972_200)
    assert int((b.saving > 0).sum()) == 0 and (b.best_option == 'general').all()
    with pytest.raises(ValueError):
        analyse(vat_bearer='x')


# Субъект 0 v3_poisk.csv (замечание исполнителя E1): T = 21 029 557, прибыль 1 651 886, ФОТ 2 104 075, экспорт 2 820 630, закупки P = 17 273 596.
# «ИП ОУР» без НДС: НДС в закупках 0,16 x P = 2 763 775; «добровольный НДС»: было 149 653 (только к уплате 0,16 x (T - x) - 0,16 x P), стало
# 0,16 x (T - x) = 2 913 428 (продавец): добровольная постановка дороже на 0,16 x (T - x - P) = 149 653, а не дешевле на 2,6 млн. При 'buyer': 0.

def test_i11a_16_poisk_voluntary_vat_subject0():
    from nk.analysis import poisk as P
    from nk import vat_pop
    from nk.population.generator import subjects
    r = subjects().set_index('subject_id').loc[0].copy()
    r['subject_id'] = 0
    old = (P.VAT_MODE, P.IP_BASE, vat_pop.VAT_BEARER)
    try:
        P.VAT_MODE, P.IP_BASE = 'A', 'full'
        T, x, pur = 21_029_557, 2_820_630, 21_029_557 - 1_651_886 - 2_104_075
        assert P.components(r, 'ИП ОУР')['vat'] == pytest.approx(0.16 * pur)
        v = P.components(r, 'ИП ОУР, добровольный НДС')
        assert v['vat'] == pytest.approx(0.16 * (T - x)) and v['vat_budget'] == pytest.approx(0.16 * (T - x))
        vat_pop.VAT_BEARER = 'buyer'
        assert P.components(r, 'ИП ОУР, добровольный НДС')['vat'] == pytest.approx(0.0, abs=1e-6)
    finally:
        P.VAT_MODE, P.IP_BASE, vat_pop.VAT_BEARER = old


# --- Р3.9-К441 вариант В (сообщение I11b): withhold_year(negative_reading='no_refund') ---
# НК ст. 441: налог месяца = налог нарастающим итогом - исчисленный за предыдущие периоды. Доход 400 000, 0, 400 000:
# январь 400 000 - ОПВ 40 000 - ВОСМС 8 000 - 30 МРП 129 750 = 222 250, ИПН 22 225; февраль 400 000 - 48 000 - 259 500 = 92 500, исчислено 9 250,
# 9 250 - 22 225 = -12 975 -> удержано 0; март 800 000 - 96 000 - 389 250 = 314 750, исчислено 31 475, 31 475 - 9 250 = 22 225. За год 44 450.

def test_i11a_k441_variant_v():
    from nk.ipn.worker import withhold_year
    w = [m.ipn_withheld for m in withhold_year([400_000, 0, 400_000], negative_reading='no_refund')]
    assert w == pytest.approx([22_225, 0, 22_225]) and sum(w) == pytest.approx(44_450)
    assert sum(m.ipn_withheld for m in withhold_year([400_000, 0, 400_000])) == pytest.approx(31_475)        # умолчание 'floor' не изменилось
    with pytest.raises(ValueError):
        withhold_year([400_000], negative_reading='x')


# --- 16 (хвост). nk/verify/thresholds.py::split_benefit_z3: тот же счёт, что vat_pop.analyse ---
# Продавец несёт НДС: экономия = max(0,16 x T - 0,16 x P, 0); T = 80 000 000, P = 50 000 000: 4 800 000 (было 0,16 x (T - 2P) = -3 200 000, невыгодно).
# Выгода тогда и только тогда, когда P < T. Покупатель несёт НДС: экономия max(0,16 (T - P), 0) - 0,16 T = -0,16 P <= 0: максимум 0 (при P = 0).

def test_i11a_16_split_benefit_z3():
    from nk.verify.thresholds import split_benefit_z3
    r = split_benefit_z3()
    assert r['beneficial_iff_purchases_below_turnover'] and abs(r['max_saving'] - 0.16 * 86_500_000) < 1e-3
    assert 'beneficial_iff_purchases_below_half_of_turnover' not in r
    b = split_benefit_z3(vat_bearer='buyer')
    assert abs(b['max_saving']) < 1e-3 and not b['beneficial_iff_purchases_below_turnover']
    assert max(0.16 * 80e6 - 0.16 * 50e6, 0) == pytest.approx(4_800_000)
    with pytest.raises(ValueError):
        split_benefit_z3(vat_bearer='x')


# --- 13 (хвост). Спецтехника сельхозпроизводителя, переданная в пользование: развилка ст. 566 п. 2 (TRANSFERRED_SPECIAL_READING) ---
# 'A' (умолчание, прежнее): налог по ст. 565 полностью; 'B': переданная техника не «указанная в пп. 1) п. 3 ст. 563», уменьшение 70 % (ст. 566 п. 2): 0,3 x налог.

def test_i11a_13_transferred_special_reading():
    from types import SimpleNamespace
    from nk.run2 import subj_wave2
    from nk.transport.tax import Vehicle, annual_tax
    row = SimpleNamespace(type='too_general_small', vehicles_count=0, vehicles_engine_cc_avg=0, property_book_value=0,
                          payments_to_nonresidents=0, eaeu_import_purchases=0)
    tractor = Vehicle('tractor', year_made=2021, agri_specialized=True)
    kw = dict(vehicles=[tractor], agri_producer=True, vehicles_transferred_to_use=True)
    assert subj_wave2(row, **kw)['Транспорт организации'] == pytest.approx(annual_tax(tractor, 2026))
    assert subj_wave2(row, transferred_special_reading='B', **kw)['Транспорт организации'] == pytest.approx(0.3 * annual_tax(tractor, 2026), abs=0.01)
    assert subj_wave2(row, vehicles=[tractor], agri_producer=True, transferred_special_reading='B')['Транспорт организации'] == 0   # без передачи: освобождение
    with pytest.raises(ValueError):
        subj_wave2(row, transferred_special_reading='C', **kw)


# --- Хвост: nk/run.py::_years_before: календарный счёт лет (закон о правовых актах ст. 14 п. 2, sources/v4/o_pravovyh_aktah_rus.txt:199) ---
# «Срок, исчисляемый годами, ... истекает в соответствующие месяц и число последнего года срока»: 2 года до 01.07.2028 = 01.07.2026 (было 02.07.2026).
# НК ст. 382 п. 5 пп. 1) «два года и более»: владение ровно 2 года на 01.07.2028 не облагается (было True); пп. 3) транспорт «один год и более»: так же.

def test_i11a_years_before_calendar():
    from datetime import date
    from nk.run import _years_before, property_gain_taxable
    assert _years_before(date(2028, 7, 1), 2) == date(2026, 7, 1)
    assert _years_before(date(2027, 3, 1), 1) == date(2026, 3, 1)
    assert _years_before(date(2028, 2, 29), 2) == date(2026, 2, 28)     # 29 февраля нет: последний день месяца
    assert property_gain_taxable(2, sale_date=date(2028, 7, 1)) is False
    assert property_gain_taxable(1.99, sale_date=date(2028, 7, 1)) is True
    assert property_gain_taxable(1, sale_date=date(2028, 7, 1), kind='transport') is False
    # продажи 2026 года (умолчание) не сдвинулись: значения сроков популяции
    assert [property_gain_taxable(h) for h in (0.5, 0.99, 1.0, 1.99, 2.0, 2.01)] == [True, True, False, False, False, False]


# --- Хвост: nk/run.py::subject_burden(vat=True): НДС через nk.vat_pop.subject_vat ---
# ТОО малое, оборот 60 000 000, экспорт 10 000 000, зачёта нет: по ст. 503 п. 1, п. 4 0,16 x (60 000 000 - 10 000 000) = 8 000 000 (было 9 600 000).

def test_i11a_subject_burden_vat_export():
    from types import SimpleNamespace
    from nk.run import subject_burden
    row = SimpleNamespace(type='too_general_small', turnover=60_000_000, profit_before_tax=6_000_000, wage_bill=0.0, employees=0,
                          export_turnover=10_000_000, vat_registered=True, loss_prior_periods=0)
    assert subject_burden(row, vat=True)['tax:НДС к уплате'] == pytest.approx(8_000_000)
    assert subject_burden(row, vat=True, vat_export='unconfirmed')['tax:НДС к уплате'] == pytest.approx(9_600_000)
    # превышение: зачёт 9 000 000 > начислено 8 000 000; 'carry' 0, 'refund' возврат не больше превышения 1 000 000
    assert subject_burden(row, vat=True, vat_credit=9_000_000)['tax:НДС к уплате'] == 0
    r = subject_burden(row, vat=True, vat_credit=9_000_000, vat_excess='refund')
    assert -1_000_000 - 1e-6 <= r.get('tax:НДС возврат превышения', 0.0) < 0
