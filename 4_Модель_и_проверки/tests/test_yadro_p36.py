"""Правки ядра, пачка p36: nk/social/contrib.py (карточки сплошной перепроверки, docs/v5/yadro/p36.md).
Ожидаемые числа считаются по норме; МРП 4 325, МЗП 85 000 (2026)."""
from datetime import date

import pytest

from nk.social import contrib as C

A = pytest.approx
MRP, MZP = 4325, 85000


# --- social_tax (карточка docs/v5/pereprogon/8/nk.social.contrib__social_tax.csv) ---

def test_social_tax_sohranenie():
    # НК ст. 556 п. 2 пп. 1), 2), ст. 557 п. 1: 6 % x (300 000 - 30 000 - 6 000) = 15 840; Р-19: 65 000 при A (объект п. 1 больше 14 МРП) 6 % x 57 200 = 3 432
    assert C.social_tax(300_000) == A(15_840)
    assert C.social_tax(65_000, min_object='A') == A(3_432)
    assert C.social_tax(65_000) == A(0.06 * 14 * MRP)          # вариант Б: 57 200 < 60 550


def test_social_tax_min_object_vne_perechnya():
    # защита переключателя Р-19: опечатка не должна молча давать вариант Б
    with pytest.raises(ValueError):
        C.social_tax(65_000, min_object='X')
    with pytest.raises(ValueError):
        C.social_tax(65_000, employer_kind='ooo')


def test_social_tax_inostranny_personal_i_osvobozhdennye():
    # НК ст. 556 п. 1 пп. 2): ОПВ и ВОСМС не удерживаются, объект 300 000, СН 18 000
    assert C.social_tax(300_000, foreign_personnel=True) == A(18_000)
    # пенсионный возраст: ОПВ (СК ст. 248 п. 3 пп. 1)) и ВОСМС (ОСМС ст. 28 п. 7 пп. 1)) нет: 6 % x 300 000 = 18 000
    assert C.social_tax(300_000, no_opv=True, no_vosms=True) == A(18_000)


def test_social_tax_429_i_681():
    # НК ст. 556 п. 2 пп. 3): доход военнослужащего (ст. 429 пп. 1)) исключается: 300 000 - 30 000 - 6 000 - 300 000 < 0, СН 0
    assert C.social_tax(300_000, reductions_429={1: 300_000}) == 0.0
    # изъятие: ст. 429 пп. 2) остаётся в объекте: 15 840
    assert C.social_tax(300_000, reductions_429={2: 300_000}) == A(15_840)
    # «Астана Хаб» (пп. 3)): гражданин РК 15 840, иностранец 0, с 2029 года пп. 3) утратил силу: 15 840
    assert C.social_tax(300_000, reductions_429={3: 300_000}) == A(15_840)
    assert C.social_tax(300_000, reductions_429={3: 300_000}, citizen=False) == 0.0
    assert C.social_tax(300_000, reductions_429={3: 300_000}, citizen=False, year=2029) == A(15_840)
    # пп. 4) ст. 556 п. 2: ст. 681 пп. 12) 300 000 исключается целиком: 0
    assert C.social_tax(300_000, exempt_681_12=300_000) == 0.0


def test_social_tax_vid_platelshchika():
    # НК ст. 556 п. 1 ч. 2, п. 4, ст. 557 п. 3: ИП и ЧП за работника 1 МРП = 4 325
    assert C.social_tax(300_000, employer_kind='ip') == A(4_325)
    assert C.social_tax(300_000, employer_kind='private_practice') == A(4_325)
    assert C.social_tax(0, employer_kind='ip') == 0.0                       # ст. 556 п. 4 пп. 3): дохода не начислялось
    # ст. 557 п. 4: КФХ по сельхоздеятельности 0,3 МРП = 1 297,5
    assert C.social_tax(300_000, employer_kind='farm', agri=True) == A(0.3 * MRP)
    # ст. 557 п. 2: 1,8 % x 264 000 = 4 752
    assert C.social_tax(300_000, agri=True) == A(4_752)
    # ст. 555 п. 2: спецрежимы и специализированные организации лиц с инвалидностью не плательщики
    for k in ('simplified_regime', 'farm_regime', 'self_employed_regime', 'disabled_specialized_org'):
        assert C.social_tax(300_000, employer_kind=k) == 0.0


# --- ip_self_contrib (карточка docs/v5/pereprogon/1/nk.social.contrib__ip_self_contrib.csv) ---

def test_ip_self_sohranenie():
    # Соцкодекс ст. 249 п. 1 пп. 2): 10 % x 300 000 = 30 000; ст. 245 п. 2: 5 % x 300 000 = 15 000; ОСМС ст. 28 п. 3: 5 % x 1,4 x 85 000 = 5 950; НК ст. 557 п. 3: 2 МРП = 8 650
    r = C.ip_self_contrib(300_000)
    assert (r['opv'], r['so'], r['osms'], r['sn']) == (A(30_000), A(15_000), A(5_950), A(8_650))


def test_ip_self_isklyuchaemye_dohody():
    # ст. 249 п. 1 пп. 2) ч. 2: база 300 000 - 100 000 = 200 000, ОПВ 20 000; ст. 245 п. 2: база 200 000, СО 10 000
    assert C.ip_self_contrib(300_000, opv_excluded_income=100_000)['opv'] == A(20_000)
    assert C.ip_self_contrib(300_000, so_excluded_income=100_000)['so'] == A(10_000)


def test_ip_self_osvobozhdenie_opv_i_so():
    # Соцкодекс ст. 248 п. 3 пп. 1)-4): ОПВ 0
    assert C.ip_self_contrib(300_000, age=63)['opv'] == 0.0
    assert C.ip_self_contrib(300_000, age=62)['opv'] == A(30_000)
    assert C.ip_self_contrib(300_000, disability12_indefinite=True)['opv'] == 0.0
    assert C.ip_self_contrib(300_000, disability12_indefinite=True, disabled_opts_in=True)['opv'] == A(30_000)   # по заявлению
    assert C.ip_self_contrib(300_000, military=True)['opv'] == 0.0
    assert C.ip_self_contrib(300_000, service_pension=True)['opv'] == 0.0
    # ст. 243 ч. 2: достигший возраста ст. 207 соцстрахованию не подлежит: СО 0 (женщина 61 год в 2026, ст. 207 п. 1)
    assert C.ip_self_contrib(300_000, age=61, sex='f')['so'] == 0.0
    assert C.ip_self_contrib(300_000, age=60, sex='f')['so'] == A(15_000)


def test_ip_self_osms_vid():
    # ОСМС ст. 28 п. 3 ч. 2, п. 5 ч. 3: самозанятый 1 % x 300 000 = 3 000; п. 4, 6: приостановивший ИП 5 % x 85 000 = 4 250
    assert C.ip_self_contrib(300_000, osms_payer='self_employed')['osms'] == A(3_000)
    assert C.ip_self_contrib(300_000, osms_payer='suspended')['osms'] == A(4_250)
    with pytest.raises(ValueError):
        C.ip_self_contrib(300_000, osms_payer='ИП')


def test_ip_self_sn():
    # НК ст. 557 п. 3: ИП с одним работником 2 МРП + 1 МРП = 12 975; п. 4: КФХ 0,6 МРП = 2 595
    assert C.ip_self_contrib(300_000, employees_with_income=1)['sn'] == A(12_975)
    assert C.ip_self_contrib(300_000, farm_agri=True)['sn'] == A(2_595)
    # ст. 556 п. 4 пп. 2): без дохода в месяце сам ИП не объект (было 8 650); с доходом 8 650
    assert C.ip_self_contrib(0, received_month=0)['sn'] == 0.0
    assert C.ip_self_contrib(300_000, received_month=300_000)['sn'] == A(8_650)
    # ст. 556 п. 4 пп. 1): приостановление отчётности; ст. 555 п. 2 пп. 1): спецрежим
    assert C.ip_self_contrib(300_000, suspended=True)['sn'] == 0.0
    assert C.ip_self_contrib(300_000, sn_payer=False)['sn'] == 0.0


# --- opvr (карточка docs/v5/pereprogon/3/nk.social.contrib__opvr.csv) ---

def test_opvr_sohranenie():
    # Соцкодекс ст. 251 п. 1-2: 3,5 % x 500 000 = 17 500; доход 50 000 поднимается до 1 МЗП: 3,5 % x 85 000 = 2 975
    assert C.opvr(500_000) == A(17_500)
    assert C.opvr(50_000) == A(2_975)


def test_opvr_samozanyatye_platforma_gph():
    # ст. 101-1 п. 5, ст. 102-1 п. 4: 1 % от дохода без минимума: 50 000 x 1 % = 500
    assert C.opvr(50_000, payee_kind='self_employed') == A(500)
    assert C.opvr(50_000, payee_kind='platform') == A(500)
    # ст. 248 п. 6 ч. 1: ГПХ не названы, ОПВР нет
    assert C.opvr(500_000, payee_kind='gph') == 0.0
    with pytest.raises(ValueError):
        C.opvr(500_000, payee_kind='rabotnik')


def test_opvr_osvobozhdeniya():
    # ст. 248 п. 6 ч. 3 пп. 1)-6): ОПВР 0
    assert C.opvr(500_000, age=63) == 0.0                                   # пп. 1): мужчина 63 года (ст. 207 п. 1)
    assert C.opvr(500_000, age=62) == A(17_500)
    assert C.opvr(500_000, disability12_indefinite=True) == 0.0             # пп. 2)
    assert C.opvr(500_000, military=True) == 0.0                            # пп. 3)
    assert C.opvr(500_000, service_pension=True) == 0.0                     # пп. 4)
    assert C.opvr(500_000, judge_pension=True) == 0.0                       # пп. 5)
    assert C.opvr(500_000, birth=date(1970, 5, 1)) == 0.0                   # пп. 6)
    assert C.opvr(500_000, birth=date(1975, 1, 1)) == A(17_500)


# --- social_contrib (карточка docs/v5/pereprogon/4/nk.social.contrib__social_contrib.csv) ---

def test_social_contrib_sohranenie():
    # Соцкодекс ст. 244 п. 1, ст. 245 п. 1: 5 % x (400 000 - 40 000) = 18 000; 50 000: минимум 1 МЗП, 4 250; ноль при Р-36 A: 4 250
    assert C.social_contrib(400_000) == A(18_000)
    assert C.social_contrib(50_000) == A(4_250)
    assert C.social_contrib(0) == A(4_250)


def test_social_contrib_platforma_i_samozanyatye():
    # ст. 102-1 п. 2, ст. 245 п. 1 ч. 5: 1 % без минимума: 50 000 -> 500, 400 000 -> 4 000
    assert C.social_contrib(50_000, payer_kind='platform') == A(500)
    assert C.social_contrib(400_000, payer_kind='platform') == A(4_000)
    assert C.social_contrib(50_000, payer_kind='self_employed') == A(500)   # ст. 101-1 п. 3
    with pytest.raises(ValueError):
        C.social_contrib(50_000, payer_kind='gig')


def test_social_contrib_r36_umensheniya_god_vozrast():
    assert C.social_contrib(0, zero_reading='B') == 0.0                     # Р-36 Б: нет начислений, нет объекта
    with pytest.raises(ValueError):
        C.social_contrib(0, zero_reading='C')
    # ст. 245 п. 1: 400 000 - 40 000 - 20 000 (ст. 429 пп. 9)) = 340 000, СО 17 000; пп. 1) объект не уменьшает: 18 000
    assert C.social_contrib(400_000, reductions_429={9: 20_000}) == A(17_000)
    assert C.social_contrib(400_000, reductions_429={1: 20_000}) == A(18_000)
    # Соцкодекс ст. 245 п. 7: 200 000, из них 50 000 не доход: 200 000 - 20 000 - 50 000 = 130 000, СО 6 500
    assert C.social_contrib(200_000, not_income=50_000) == A(6_500)
    # ст. 244 п. 1: до 01.01.2025 3,5 %: 360 000 x 3,5 % = 12 600
    assert C.social_contrib(400_000, year=2024) == A(12_600)
    # ст. 243 ч. 2: мужчина 63 года не подлежит: 0
    assert C.social_contrib(400_000, age=63) == 0.0
    assert C.social_contrib(400_000, age=40) == A(18_000)


# --- osms_employer (карточка docs/v5/pereprogon/8/nk.social.contrib__osms_employer.csv) ---

def test_osms_employer_sohranenie():
    # закон об ОСМС ст. 27 п. 1: 3 % x 500 000 = 15 000; п. 2-2: 4 000 000 > 40 МЗП = 3 400 000, 102 000
    assert C.osms_employer(500_000) == A(15_000)
    assert C.osms_employer(4_000_000) == A(102_000)


def test_osms_employer_god_summa_ep():
    assert C.osms_employer(500_000, year=2021) == A(10_000)               # ст. 27 п. 1: 2 % с 01.01.2020
    with pytest.raises(ValueError):
        C.osms_employer(500_000, year=2016)
    # п. 2-2: второе начисление 3 500 000 тому же работнику: предел уже выбран, 0; в сумме 102 000
    assert C.osms_employer(3_500_000) + C.osms_employer(3_500_000, already_accrued=3_500_000) == A(102_000)
    # п. 1-1: ЕП 24,8 % x 12,1 % x 4 000 000 = 120 032 при Р-11 А (было умолчанием); I11a: умолчание Р-11 Б, объект ООСМС в ЕП не больше 40 МЗП
    # (ОСМС ст. 27 п. 2-2): 24,8 % x 12,1 % x 3 400 000 = 102 027,2
    assert C.osms_employer(4_000_000, unified=True, unified_variant='A') == A(4_000_000 * 0.248 * 0.121)
    assert C.osms_employer(4_000_000, unified=True) == A(40 * 85_000 * 0.248 * 0.121)


def test_osms_employer_obekt_st29():
    # ст. 29 п. 4: 100 000 не доход: 3 % x 500 000 = 15 000; ст. 29 п. 1: уменьшение ст. 400 п. 1 100 000: 15 000
    assert C.osms_employer(600_000, not_income=100_000) == A(15_000)
    assert C.osms_employer(600_000, reductions_400_other=100_000) == A(15_000)
    assert C.osms_employer(100_000, not_income=100_000) == 0.0
    # ст. 29 п. 1: ст. 429 пп. 9) уменьшает (200 000 - 20 000) x 3 % = 5 400; пп. 4) не уменьшает: 6 000
    assert C.osms_employer(200_000, reductions_429={9: 20_000}) == A(5_400)
    assert C.osms_employer(200_000, reductions_429={4: 20_000}) == A(6_000)


def test_osms_employer_osvobozhdeniya():
    # ст. 27 п. 3 пп. 1): лица ст. 26 п. 1 пп. 1), 5), 7), 11), 12), 13): 0; пп. 2)-5): военнослужащие и сотрудники органов: 0
    for sp in (1, 5, 7, 11, 12, 13):
        assert C.osms_employer(500_000, category='state_paid_category', art26_subpoint=sp) == 0.0
    assert C.osms_employer(500_000, category='state_paid_category', art26_subpoint=8) == A(15_000)   # пп. 8) в ст. 27 п. 3 пп. 1) не назван
    for cat in ('military', 'special_services', 'law_enforcement', 'civil_protection'):
        assert C.osms_employer(500_000, category=cat) == 0.0
    assert C.osms_employer(500_000, category='military', reserve_training_order=True) == A(15_000)
    with pytest.raises(ValueError):
        C.osms_employer(500_000, category='pensioner')


# --- employer_cost (карточка docs/v5/pereprogon/3/nk.social.contrib__employer_cost.csv) ---

def test_employer_cost_sohranenie():
    # 300 000: ОПВР 3,5 % = 10 500, СО 5 % x 270 000 = 13 500, ООСМС 3 % = 9 000, СН 6 % x 264 000 = 15 840
    c = C.employer_cost(300_000)
    assert (c.opvr, c.so, c.osms, c.sn) == (A(10_500), A(13_500), A(9_000), A(15_840))


def test_employer_cost_opvr():
    assert C.employer_cost(300_000, year=2027).opvr == A(13_500)           # Соцкодекс ст. 251 п. 1: 4,5 % в 2027
    assert C.employer_cost(300_000, year=2028).opvr == A(15_000)           # 5 % с 2028
    assert C.employer_cost(50_000, payee_kind='self_employed').opvr == A(500)   # ст. 101-1 п. 5: 1 %, без минимума
    assert C.employer_cost(50_000, payee_kind='platform').opvr == A(500)        # ст. 102-1 п. 4
    # ст. 248 п. 6 ч. 3 пп. 1)-6): 0
    for kw in (dict(birth=date(1974, 12, 31)), dict(age=63), dict(disability12_indefinite=True), dict(military=True),
               dict(service_pension=True), dict(judge_pension=True)):
        assert C.employer_cost(300_000, **kw).opvr == 0.0, kw
    with pytest.raises(ValueError):
        C.employer_cost(300_000, payee_kind='gph')


def test_employer_cost_so():
    assert C.employer_cost(200_000, payee_kind='platform').so == A(2_000)       # ст. 102-1 п. 2: 1 % x 200 000
    assert C.employer_cost(50_000, payee_kind='self_employed').so == A(500)     # ст. 245 п. 1 ч. 5: минимума нет
    assert C.employer_cost(200_000, reductions_429={9: 20_000}).so == A(8_000)  # ст. 245 п. 1: (200 000 - 20 000 - 20 000) x 5 %
    assert C.employer_cost(200_000, age=63).so == 0.0                          # ст. 243 ч. 2
    assert C.employer_cost(200_000, not_income=50_000).so == A(6_500)          # Соцкодекс ст. 245 п. 7: (200 000 - 20 000 - 50 000) x 5 %


def test_employer_cost_osms():
    assert C.employer_cost(200_000, reductions_429={9: 20_000}).osms == A(5_400)   # ОСМС ст. 29 п. 1: 180 000 x 3 %
    assert C.employer_cost(200_000, osms_category='state_paid_category', art26_subpoint=7).osms == 0.0   # ст. 27 п. 3 пп. 1)
    for cat in ('military', 'special_services', 'law_enforcement', 'civil_protection'):               # ст. 27 п. 3 пп. 2)-5)
        assert C.employer_cost(200_000, osms_category=cat).osms == 0.0


def test_employer_cost_sn():
    # НК ст. 556 п. 2 пп. 1), 2): пенсионер (ОПВ нет по Соцкодексу ст. 248 п. 3 пп. 1), ВОСМС нет по ОСМС ст. 28 п. 7 пп. 1)): 6 % x 200 000 = 12 000
    assert C.employer_cost(200_000, age=63, osms_category='state_paid_category', art26_subpoint=7).sn == A(12_000)
    assert C.employer_cost(200_000, reductions_429={9: 20_000}).sn == A(9_360)   # пп. 3): 6 % x (200 000 - 20 000 - 4 000 - 20 000)
    assert C.employer_cost(200_000, exempt_681_12=50_000).sn == A(7_560)         # пп. 4): 6 % x 126 000
    assert C.employer_cost(200_000, employer_kind='ip').sn == A(4_325)           # ст. 556 п. 4, ст. 557 п. 3
    assert C.employer_cost(65_000, min_object='A').sn == A(3_432)                # Р-19 A: 65 000 > 60 550, 6 % x 57 200
    assert C.employer_cost(65_000).sn == A(3_633)                                # Р-19 Б: 6 % x 60 550
    assert C.employer_cost(200_000, agri=True).sn == A(3_168)                    # ст. 557 п. 2: 1,8 % x 176 000
    for k in ('simplified_regime', 'farm_regime', 'disabled_specialized_org'):    # ст. 555 п. 2 пп. 1), 2)
        assert C.employer_cost(200_000, employer_kind=k).sn == 0.0


# --- platform_executor_contrib (карточка docs/v5/pereprogon/7/nk.social.contrib__platform_executor_contrib.csv) ---

def test_platform_sohranenie():
    # Соцкодекс ст. 102-1 п. 2-4: 1 % x 500 000 = 5 000; 1 400 000 > 300 МРП = 1 297 500: ОПВ 12 975
    r = C.platform_executor_contrib(500_000)
    assert (r['opv'], r['opvr'], r['so']) == (A(5_000), A(5_000), A(5_000))
    # было: обрезка по умолчанию; по норме выше 300 МРП режим недоступен (НК ст. 718 п. 2 пп. 3)): обрезка явно over_threshold='cap'
    assert C.platform_executor_contrib(1_400_000, over_threshold='cap')['opv'] == A(12_975)


def test_platform_usloviya_rezhima():
    # НК ст. 718 п. 2: не гражданин и не кандас, ИП, вид вне перечня, с работниками: самозанятым не признаётся
    for kw in (dict(citizen_or_kandas=False), dict(is_ip=True), dict(activity_in_list=False), dict(has_employees=True)):
        with pytest.raises(ValueError):
            C.platform_executor_contrib(500_000, **kw)
    # ст. 718 п. 2 пп. 3) при прочтении 'lose': доход выше 300 МРП, режим утрачен
    with pytest.raises(ValueError):
        C.platform_executor_contrib(1_400_000, over_threshold='lose')
    assert C.platform_executor_contrib(1_000_000, over_threshold='lose')['opv'] == A(10_000)
    with pytest.raises(ValueError):
        C.platform_executor_contrib(500_000, over_threshold='x')


def test_platform_osvobozhdeniya_i_osms():
    assert C.platform_executor_contrib(500_000, age=63)['opv'] == 0.0                  # Соцкодекс ст. 248 п. 3 пп. 1)
    assert C.platform_executor_contrib(500_000, disability12_indefinite=True)['opv'] == 0.0   # пп. 2)
    assert C.platform_executor_contrib(500_000, service_pension=True)['opv'] == 0.0     # пп. 4)
    assert C.platform_executor_contrib(500_000, birth=date(1970, 1, 1))['opvr'] == 0.0  # ст. 248 п. 6 ч. 3 пп. 6)
    assert C.platform_executor_contrib(500_000, age=63)['opvr'] == 0.0                  # пп. 1)
    assert C.platform_executor_contrib(500_000, disability12_indefinite=True)['opvr'] == 0.0   # пп. 2)
    assert C.platform_executor_contrib(500_000, age=63)['so'] == 0.0                    # ст. 243 ч. 2
    # закон об ОСМС ст. 28 п. 3 ч. 2: 1 % x 500 000 = 5 000; освобождённый по п. 7: 0
    assert C.platform_executor_contrib(500_000)['osms'] == A(5_000)
    assert C.platform_executor_contrib(500_000, osms_category='state_paid_category', art26_subpoint=7)['osms'] == 0.0


# --- exclusions_429_table (карточка docs/v5/pereprogon/2/nk.social.contrib__exclusions_429_table.csv) ---

def test_exclusions_429_sohranenie():
    assert C.exclusions_429_table() == {'osms': [2, 4], 'so': [1, 2, 3, 7], 'sn': [2, 3]}


def test_exclusions_429_priznaki():
    # НК ст. 429 пп. 1) «за исключением сотрудника таможенных органов»: доход остаётся в объекте ОСМС, СО и СН
    t = C.exclusions_429_table(not_qualifying={1})
    assert 1 in t['osms'] and 1 in t['so'] and 1 in t['sn']
    # ст. 556 п. 2 пп. 3) абз. 3: иностранец, пп. 3) уменьшает объект СН
    assert 3 not in C.exclusions_429_table(citizen=False)['sn']
    # ст. 848 п. 2 пп. 3): с 01.01.2029 пп. 3) утратил силу
    t29 = C.exclusions_429_table(year=2029)
    assert 3 not in t29['so'] and 3 not in t29['sn']
    # пп. 4) ч. 2 (без заявления и документов), пп. 8) ч. 2 (сверх 12 МРП): выплата остаётся в объекте
    assert 4 in C.exclusions_429_table(not_qualifying={4})['so']
    assert 8 in C.exclusions_429_table(not_qualifying={8})['sn']
    with pytest.raises(ValueError):
        C.exclusions_429_table(not_qualifying={12})
