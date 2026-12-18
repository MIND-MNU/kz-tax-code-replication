"""Правки ядра, пачка p37: nk/social/rules.py (ОПВР, ОППВ, ОСМС ИП и самостоятельных плательщиков, освобождения ОСМС,
субъекты СО, взносы самозанятых). Ожидаемые числа по тексту норм (sources/social, sources/osms, sources/nk)."""
from datetime import date

import pytest

from nk.ipn.params import Params
from nk.social import rules as R

P85 = Params(mzp=85000)


# --- opvr_rate: Соцкодекс ст. 251 п. 1, ст. 101-1 п. 5, ст. 102-1 п. 4, ст. 248 п. 6 ч. 3 ---

def test_opvr_rate_agent_kept():
    assert R.opvr_rate(2026) == 0.035          # ст. 251 п. 1: с 1 января 2026 года 3,5 процента
    assert R.opvr_rate(2027) == 0.045 and R.opvr_rate(2028) == 0.05


def test_opvr_rate_self_employed_and_platform():
    assert R.opvr_rate(2026, payer='self_employed') == 0.01    # ст. 101-1 п. 5: «в размере одного процента»
    assert R.opvr_rate(2026, payer='platform') == 0.01         # ст. 102-1 п. 4: «в размере одного процента»


def test_opvr_rate_agent_exempt():
    assert R.opvr_rate(2026, agent_exempt=True) == 0.0         # ст. 248 п. 6 ч. 3: агент освобождается, ставка 0


def test_opvr_rate_bad_payer():
    with pytest.raises(ValueError):
        R.opvr_rate(2026, payer='selfemployed')


# --- osms_exempt: закон об ОСМС ст. 26 п. 1, ст. 26-1 п. 1, ст. 27 п. 3, ст. 28 п. 7, ст. 14 п. 2 ---

def test_osms_exempt_kept():
    assert R.osms_exempt('military', 'employer', None, False)                  # ст. 27 п. 3 пп. 2)
    assert R.osms_exempt('state_paid_category', 'employee', 5, False)          # ст. 26 п. 1 пп. 5) (отпуск), оговорки нет
    assert R.osms_exempt('state_paid_category', 'employee', 12, False)         # пп. 12) лица с инвалидностью
    assert R.osms_exempt('state_paid_category', 'employee', 13, False)         # пп. 13) студенты очной формы
    assert R.osms_exempt('state_paid_category', 'employee', 7, False)          # пп. 7) получатели пенсионных выплат
    assert not R.osms_exempt('worker')


def test_osms_exempt_bad_category():
    with pytest.raises(ValueError):
        R.osms_exempt('militari', 'employer', None, False)


@pytest.mark.parametrize('sub', [2, 14, 16, 0])
def test_osms_exempt_excluded_subpoints(sub):
    # ст. 26 п. 1 пп. 2) исключён Законом от 14.07.2025 № 206-VIII, пп. 14) Законом от 28.12.2018 № 208-VI
    with pytest.raises(ValueError):
        R.osms_exempt('state_paid_category', 'employee', sub, False)


@pytest.mark.parametrize('sub', [3, 4, 6, '6-1', 10, 15])
def test_osms_exempt_nonworking_only(sub):
    # ст. 26 п. 1 последняя часть: «под неработающими лицами понимаются лица, не осуществляющие предпринимательскую или трудовую
    # деятельность и не имеющие дохода»; работник с доходом по этим подпунктам не освобождён
    assert R.osms_exempt('state_paid_category', 'employee', sub, False) is False
    assert R.osms_exempt('state_paid_category', 'employee', sub, False, working=False) is True


def test_osms_exempt_art26_p8_p9():
    assert R.osms_exempt('state_paid_category', 'employee', 8, False)                                     # пп. 8)
    assert not R.osms_exempt('state_paid_category', 'employee', 8, False, min_security_institution=True)  # кроме минимальной безопасности
    assert R.osms_exempt('state_paid_category', 'employee', 9, False)                                     # пп. 9) СИЗО, без оговорки
    assert not R.osms_exempt('state_paid_category', 'employee', 9, False, house_arrest=True)              # работающий под домашним арестом
    assert R.osms_exempt('state_paid_category', 'employee', 9, False, house_arrest=True, working=False)


def test_osms_exempt_art26_1():
    assert R.osms_exempt('state_paid_category', 'employee', None, False, art26_1_subpoint=1)
    assert not R.osms_exempt('state_paid_category', 'employee', None, False, art26_1_subpoint=1, subsidized_job=True)  # ст. 26-1 п. 1 пп. 1)
    assert not R.osms_exempt('state_paid_category', 'employee', None, False, art26_1_subpoint=2)          # пп. 2) только неработающие
    assert R.osms_exempt('state_paid_category', 'employee', None, False, art26_1_subpoint=2, working=False)
    assert R.osms_exempt('state_paid_category', 'employee', None, False)                                  # прежнее «лицо ст. 26-1»


def test_osms_exempt_foreigner():
    # ст. 14 п. 2 последняя часть: иностранцы, кроме постоянно проживающих и кандасов, не плательщики взносов
    assert R.osms_exempt('worker', 'employee', None, False, foreigner=True, permanent_resident=False)
    assert not R.osms_exempt('worker', 'employee', None, False, foreigner=True, permanent_resident=True)
    assert not R.osms_exempt('worker', 'employer', None, False, foreigner=True, permanent_resident=False)  # отчисления работодателя не по ст. 14 п. 2


# --- self_employed_contrib: Соцкодекс ст. 101-1, ст. 248; НК ст. 718, 720; закон об ОСМС ст. 28 ---
SE = R.self_employed_contrib


def test_se_so_cap_threshold():
    # ст. 101-1 п. 3 ч. 3: база СО не выше 7 МЗП «и порог» режима
    assert SE(400_000, 100)['so'] == pytest.approx(4_000)                                     # 1 % от 400 000
    assert SE(500_000, 100, above_threshold='cap')['so'] == pytest.approx(100 * 4325 * 0.01)  # порог 432 500 < 7 МЗП 595 000: 4 325
    assert SE(1_200_000, 300, Params(mzp=200_000))['so'] == pytest.approx(12_000)
    # МЗП 200 000: 7 МЗП = 1 400 000 > порога 1 297 500: база 1 297 500, СО 12 975 (было 13 500)
    assert SE(1_350_000, 300, Params(mzp=200_000), above_threshold='cap')['so'] == pytest.approx(12_975)


def test_se_above_threshold_not_self_employed():
    assert SE(1_297_500, 300)['so'] == pytest.approx(5_950)          # ровно порог: 1 % от 7 МЗП 595 000
    with pytest.raises(ValueError):                                  # НК ст. 718 п. 2 пп. 3): доход выше 300 МРП
        SE(1_400_000, 300)
    with pytest.raises(ValueError):
        SE(500_000, above_threshold='x')


def test_se_not_citizen_or_employer():
    assert SE(500_000)['opv'] == pytest.approx(5_000)
    with pytest.raises(ValueError):                                  # НК ст. 718 п. 2: граждане РК, кандасы
        SE(500_000, citizen_or_kandas=False)
    with pytest.raises(ValueError):                                  # НК ст. 718 п. 2 пп. 2): не использующие труд работников
        SE(500_000, uses_employees=True)


def test_se_platform_income():
    # НК ст. 720 п. 2 ч. 3: объект уменьшается на доход, с которого платежи удерживает агент (Оператор): 500 000 - 200 000 = 300 000
    r = SE(500_000, platform_income=200_000)
    assert r['opv'] == pytest.approx(3_000) and r['opvr'] == pytest.approx(3_000) and r['so'] == pytest.approx(3_000)
    assert r['osms'] == pytest.approx(3_000)


def test_se_deadline():
    # Соцкодекс ст. 248 п. 9 пп. 6-1): не позднее 25 числа месяца, следующего за месяцем выплаты доходов
    assert SE(500_000, month_paid=date(2026, 1, 31))['deadline'] == date(2026, 2, 25)
    assert 'deadline' not in SE(500_000)


@pytest.mark.parametrize('kw', [dict(age=63), dict(disability12_indefinite=True), dict(military=True), dict(service_pension=True)])
def test_se_opv_exempt(kw):
    # ст. 248 п. 3 пп. 1)-4): пенсионный возраст (мужчины 63, ст. 207 п. 1), инвалидность 1-2 группы бессрочно, военные, пенсия за выслугу
    assert SE(500_000, **kw)['opv'] == 0.0
    assert SE(500_000)['opv'] == pytest.approx(5_000)


def test_se_opv_disabled_opts_in():
    assert SE(500_000, disability12_indefinite=True, disabled_opts_in=True)['opv'] == pytest.approx(5_000)   # пп. 2): по заявлению


@pytest.mark.parametrize('kw', [dict(age=63), dict(disability12_indefinite=True), dict(military=True), dict(service_pension=True),
                                dict(judge_pension=True), dict(birth=date(1974, 12, 31))])
def test_se_opvr_exempt_reading(kw):
    # ст. 248 п. 6 ч. 3 пп. 1)-6): прочтение B (освобождение категории): 0; прочтение A (освобождается только агент): 1 % = 5 000
    # умолчание с I11a B (константа OPVR_SELF_READING; было A: SE(500_000, **kw) давал 5 000)
    assert SE(500_000, opvr_exempt_reading='B', **kw)['opvr'] == 0.0
    assert SE(500_000, **kw)['opvr'] == 0.0
    assert SE(500_000, opvr_exempt_reading='A', **kw)['opvr'] == pytest.approx(5_000)


def test_se_osms_sum_of_incomes():
    # ОСМС ст. 28 п. 5-2: сумма доходов 1 000 000 + 1 000 000, предел 20 МЗП = 1 700 000: на доход режима остаётся 700 000, 1 % = 7 000
    assert SE(1_000_000)['osms'] == pytest.approx(10_000)
    assert SE(1_000_000, other_income=1_000_000)['osms'] == pytest.approx(0.01 * 700_000)
    assert SE(1_000_000, osms_paid_certificate=True)['osms'] == 0.0       # ч. 2-3: справка работодателя, с других доходов не требуется


def test_se_osms_cap_reading():
    assert SE(2_000_000, above_threshold='cap')['osms'] == pytest.approx(17_000)                          # A: не более 20 МЗП
    assert SE(2_000_000, above_threshold='cap', osms_cap_reading='B')['osms'] == pytest.approx(20_000)    # B: ч. 4, без предела


@pytest.mark.parametrize('cat,sub', [('military', None), ('special_services', None), ('law_enforcement', None),
                                     ('civil_protection', None), ('state_paid_category', 12), ('state_paid_category', 7)])
def test_se_osms_exempt(cat, sub):
    # ОСМС ст. 28 п. 7 пп. 1)-5): освобождены лица ст. 26 п. 1 (пп. 7) пенсионеры, 12) инвалиды), военные, сотрудники органов
    assert SE(500_000, osms_category=cat, art26_subpoint=sub)['osms'] == 0.0


# --- so_subject: Соцкодекс ст. 243, ст. 262 п. 7 ---

def test_so_subject_gph_tax_agent():
    assert R.so_subject('gph', 30, 'm', 2026)                                         # ст. 243 ч. 1 пп. 4)
    assert not R.so_subject('gph', 30, 'm', 2026, gph_with_tax_agent=False)           # договор не с налоговым агентом


def test_so_subject_gph_suspended_before_2025():
    # Соцкодекс ст. 262 п. 7 пп. 2): «Приостановить до 1 января 2025 года действие: ... подпункта 4) статьи 243»
    assert R.so_subject('gph', 30, 'm', 2025)
    assert not R.so_subject('gph', 30, 'm', 2024)
    assert R.so_subject('worker', 30, 'm', 2024)                                      # прочие категории не приостановлены


def test_so_subject_foreigner_income_outside_kz():
    # ст. 243 ч. 3: постоянно проживающие иностранцы, «осуществляющие деятельность, приносящую доход на территории» РК
    assert R.so_subject('worker', 30, 'm', 2026, foreigner=True, permanent_resident=True, kandas=False)
    assert not R.so_subject('worker', 30, 'm', 2026, foreigner=True, permanent_resident=True, kandas=False, income_activity_in_kz=False)


# --- osms_ip: закон об ОСМС ст. 28 п. 3, 5, 6, 7; ст. 14 п. 2 ---

def test_osms_ip_kept():
    assert R.osms_ip(P85, False) == pytest.approx(0.05 * 1.4 * 85000)      # 5 950
    assert R.osms_ip(P85, True) == pytest.approx(0.05 * 85000)             # 4 250


def test_osms_ip_self_employed():
    # ст. 28 п. 3 ч. 2: 1 %; п. 5 ч. 3: объект доход за месяц 100 000: 1 000
    assert R.osms_ip(P85, False, self_employed_income=100_000) == pytest.approx(0.01 * 100_000)


@pytest.mark.parametrize('cat,sub', [('state_paid_category', 7), ('state_paid_category', 12), ('state_paid_category', 11),
                                     ('state_paid_category', 13), ('military', None), ('special_services', None),
                                     ('law_enforcement', None), ('civil_protection', None)])
def test_osms_ip_exempt(cat, sub):
    # ст. 28 п. 7 пп. 1)-5): пенсионер, многодетная мать, инвалид, студент очной формы; военные и сотрудники органов: 0
    assert R.osms_ip(P85, False, exempt_category=cat, art26_subpoint=sub) == 0.0


def test_osms_ip_exempt_nonworking_subpoint_not_applied():
    # ст. 26 п. 1 пп. 3) только неработающие; ИП ведёт предпринимательскую деятельность: 5 950
    assert R.osms_ip(P85, False, exempt_category='state_paid_category', art26_subpoint=3) == pytest.approx(5_950)


def test_osms_ip_emigrated_private_practice():
    # ст. 14 п. 2 пп. 9), прочтение A: самостоятельный плательщик, ст. 28 п. 6: 5 % от 1 МЗП = 4 250; прочтение B: 5 950
    assert R.osms_ip(P85, False, private_practice=True, emigrated=True) == pytest.approx(0.05 * 85000)
    assert R.osms_ip(P85, False, private_practice=True, emigrated=True, emigrated_reading='B') == pytest.approx(5_950)
    assert R.osms_ip(P85, False, emigrated=True) == pytest.approx(5_950)                    # ИП: оговорки о выехавших нет
    with pytest.raises(ValueError):
        R.osms_ip(P85, emigrated_reading='C')


def test_osms_ip_foreigner():
    # ст. 14 п. 2 последняя часть: иностранец без постоянного проживания, не кандас, не плательщик взносов
    assert R.osms_ip(P85, False, foreigner=True, permanent_resident=False) == 0.0
    assert R.osms_ip(P85, False, foreigner=True, permanent_resident=True) == pytest.approx(5_950)


# --- oppv: Соцкодекс ст. 250, ст. 251 п. 2 ---

def test_oppv_kept():
    assert R.oppv(1_000_000, True, False) == pytest.approx(50_000)              # ст. 250 п. 1: 5 %
    assert R.oppv(40_000, True, False, limits='B') == pytest.approx(4_250)      # B: не менее МЗП 85 000


def test_oppv_profession_list():
    assert R.oppv(1_000_000, True, False, in_profession_list=False) == 0.0     # ст. 250 п. 2: профессии нет в перечне


def test_oppv_limits_b_self_employed():
    # ст. 251 п. 2 ч. 2: пределы не применяются к доходу лиц ст. 101-1, 102-1: 5 % от 40 000 = 2 000
    assert R.oppv(40_000, True, False, limits='B', self_employed=True) == pytest.approx(2_000)


def test_oppv_deadline_payment_deadline():
    assert R.payment_deadline(date(2026, 1, 31)) == date(2026, 2, 25)          # ст. 248 п. 9 пп. 1): за январь 2026 не позднее 25.02.2026


# --- osms_self_payer: закон об ОСМС ст. 28 п. 4, 5, 6, 7; ст. 14 п. 2 пп. 9) ---

def test_osms_self_payer_kept():
    assert R.osms_self_payer(Params()) == pytest.approx(0.05 * 85_000)                       # 4 250
    assert R.osms_self_payer(Params(), ip_status='suspended') == pytest.approx(4_250)          # п. 6


def test_osms_self_payer_active_ip():
    assert R.osms_self_payer(Params(), ip_status='active') == pytest.approx(0.05 * 1.4 * 85_000)   # п. 3, п. 5 ч. 2: 5 950
    with pytest.raises(ValueError):
        R.osms_self_payer(Params(), ip_status='activ')


@pytest.mark.parametrize('cat,sub', [('state_paid_category', 12), ('state_paid_category', 7), ('military', None),
                                     ('special_services', None), ('law_enforcement', None), ('civil_protection', None)])
def test_osms_self_payer_exempt(cat, sub):
    # ст. 28 п. 7 пп. 1): лицо с инвалидностью (ст. 26 п. 1 пп. 12)), получатель пенсионных выплат (пп. 7)); пп. 2)-5): 0
    assert R.osms_self_payer(Params(), exempt_category=cat, art26_subpoint=sub) == 0.0
