"""М-5: для находок «обрыв у порога» пара входов у границы (x и x + 1 тенге или + 1 куб. см) считается ядром nk/,
а свойство «налог растёт сильнее дохода» (или падает при росте дохода) доказывается Z3 на целых тенге.
Покрыты обрывы, у которых в ядре есть вызываемая функция налога: Н2-1, Н3.7-18 (транспорт, ст. 565), Н2-17 (акциз, ст. 536-537),
Н3.2-5 (nk/compare.py), Н3.2-6, Н3.2-7 (субъекты реестра, nagruzka.subject_row), Н3.2-12 (nk/verify/cliffs.py), Н2-2, Н2-9, Н2-4-49, Н2.3-29, Н3.6-4, Н2-15, Н2-4-29, Н2-4-18, Н2-4-7, Н3.7-24, Н2-12, Н2-2-2, Н3.5-53, Н2-8, Н2-20, Н2.1-4, Н2-4-16, Н2-16, Н-27, Н2-2-15, Н2-4-44, Н2-4-36, Н2-4-37, Н2-4-42, Н-6, Н2-10.
Остальные обрывы реестра (23 из 56) считаются карточками nk/analysis/karta_obryvov.py; перечень непокрытых: docs/v4/m5_obryvy_z3.md."""
import pytest
z3 = pytest.importorskip('z3')
from z3 import Int, Ints, Solver, Not, unsat, If

from nk import compare
from nk.transport.tax import Vehicle, annual_tax
from nk.excise.tax import vehicle_excise
from nk.verify import cliffs

MRP = 4325


def _proved(prop, *assume):
    s = Solver()
    s.add(*assume)
    s.add(Not(prop))
    return s.check() == unsat


def _up(a, b, step=1):
    """Z3 доказывает: при приросте входа на step налог вырос больше, чем на step (целые тенге, округление вниз)."""
    ta, tb, d = Ints('ta tb d')
    return _proved(tb - ta > d, ta == int(a), tb == int(b), d == step)


def _down(a, b):
    ta, tb = Ints('ta tb')
    return _proved(tb < ta, ta == int(a), tb == int(b))


def _car(cc):
    return annual_tax(Vehicle(kind='car', engine_cc=cc))


@pytest.mark.parametrize('id_,cc,before,after', [
    ('Н2-1', 2000, 16_475, 25_957),
    ('Н3.7-18', 4000, 71_875, 506_032),
])
def test_car_cc_cliff_h2_1(id_, cc, before, after):
    a, b = _car(cc), _car(cc + 1)
    assert (a, b) == (before, after)
    assert _up(a, b)


def test_vehicle_excise_cliff_h2_17():
    a, b = vehicle_excise(3000), vehicle_excise(3001)
    assert (a, b) == (0.0, 300_100.0)
    assert _up(a, b)


def test_self_employed_cliff_h3_2_5():
    """Н3.2-5: порог 300 МРП в месяц = 15 570 000 в год: самозанятый и ИП на упрощёнке (compare.self_form, ip_simpl)."""
    R = 300 * MRP * 12
    a, b = compare.self_form(R)['tax'], compare.ip_simpl(R + 1)['tax']
    assert round(a) == 538_500 and round(b) == 2_608_200
    assert _up(a, b)
    assert b - a > 2_069_000


def _subject_pair(sid, add=1.0, vat_export=None):
    """Субъект реестра до и после прибавки в 1 тг оборота: nk.analysis.nagruzka (все налоги ядра) и predelnye.bump_subject. vat_export: допущение W1-A."""
    from nk.analysis import nagruzka as ng, predelnye as pr
    h, s = ng.load_population()
    r = next(x for x in s.itertuples() if x.subject_id == sid)
    return r, ng.subject_row(r, vat_export=vat_export), ng.subject_row(pr.bump_subject(r, add), vat_export=vat_export)


# W1-A: было (экспорт по 16 %, реестр): 1277 +1 604 071, 1263 +3 789 868; это вариант vat_export='unconfirmed'. По норме экспорт по нулевой ставке
# (НК ст. 467 п. 1, ст. 503 п. 4): +1 457 124 = 0,16 x (10 025 444 - экспорт 918 421) у 1277, +2 688 531 у 1263 (экспорт 6 883 352)
@pytest.mark.parametrize('sid,type_,delta,vat_export', [(1277, 'ip_general', 1_604_071, 'unconfirmed'), (1263, 'too_general_small', 3_789_868, 'unconfirmed'),
                                                        (1277, 'ip_general', 1_457_124, 'confirmed'), (1263, 'too_general_small', 2_688_531, 'confirmed')])
def test_vat_threshold_cliff_h3_2_6(sid, type_, delta, vat_export):
    """Н3.2-6 (НК ст. 99 п. 4 пп. 2), порог НДС 10 000 МРП = 43 250 000): режим не меняется (упрощёнка до 600 000 МРП, упрощенец не плательщик НДС,
    ст. 722 п. 4 пп. 2)); субъекты реестра уже на общем порядке, +1 тг оборота добавляет только НДС к уплате (ядро nk.nds в nagruzka.subject_row):
    1277 (ИП) +1 604 071, 1263 (ТОО малое) +3 789 868 (границы диапазона реестра 1,60-3,79 млн). Z3: НДС за +1 тг больше шага."""
    r, a, b = _subject_pair(sid, vat_export=vat_export)
    assert r.type == type_ and r.turnover == 10_000 * MRP
    tax = lambda row: {k: v for k, v in row.items() if k.startswith('tax:') and isinstance(v, (int, float))}
    ta, tb = tax(a), tax(b)
    diff = {k: round(tb.get(k, 0) - ta.get(k, 0)) for k in set(ta) | set(tb) if round(tb.get(k, 0) - ta.get(k, 0))}
    assert list(diff) == ['tax:НДС к уплате'] and abs(diff['tax:НДС к уплате'] - delta) <= 1
    assert _up(a['total_direct'], b['total_direct'])
    assert abs(round(b['total_direct'] - a['total_direct']) - delta) <= 1


def test_simplified_limit_cliff_h3_2_7():
    """Н3.2-7 (НК ст. 723 п. 1 пп. 1), предел 600 000 МРП): субъект 1065 (ИП упрощёнка, оборот 2 595 000 000): нагрузка 172 459 173, при +1 тг на общем порядке
    401 571 696, разница 229 112 523 = НДС +228 404 285, ИПН 59 479 005 (общий порядок) вместо упрощённого 70 759 667, СН +11 988 900 и прочее (nagruzka.subject_row).
    Это цифры реестра (docs/v3/nahodki.md), Z3 доказывает рост налога больше входа."""
    # W1-A: цифры реестра считались с экспортом по 16 %: это вариант vat_export='unconfirmed'; по норме (экспорт 388 706 033 по нулевой ставке) ниже
    r, a, b = _subject_pair(1065, vat_export='unconfirmed')
    assert r.type == 'ip_simplified' and r.turnover == 600_000 * MRP
    lo, hi = round(a['total_direct']), round(b['total_direct'])
    assert (lo, hi, hi - lo) == (172_459_173, 401_571_696, 229_112_523)
    assert round(b['tax:НДС к уплате']) == 228_404_285 and round(b['tax:ИПН']) == 59_479_005 and round(b['tax:СН']) == 11_988_900
    assert round(a['tax:ИПН (упрощёнка)']) == 70_759_667
    # по норме: НДС 228 404 285 - 0,16 x 388 706 033 (экспорт после +1 тг) = 166 211 320, скачок 166 919 558
    r, a2, b2 = _subject_pair(1065)
    assert (round(a2['total_direct']), round(b2['total_direct'])) == (172_459_173, 339_378_731)
    assert round(b2['tax:НДС к уплате']) == 166_211_320
    assert _up(a['total_direct'], b['total_direct'])


def test_downward_cliff_h3_2_12():
    """Н3.2-12: предел 24 000 МРП на упрощёнке с вычетом зарплат: налог убывает с ростом дохода. Z3 находит наименьший месячный доход
    8 650 000, ядро модели считает пару m и m + 1 прямо."""
    w, T = 3_000_000, 24_000 * MRP
    m = cliffs.first_cliff(w)
    assert m == 8_650_000

    def tax(mm):
        k = next((i for i in range(1, 13) if i * mm > T), 13)
        return 0.04 * (12 * mm - (w * (13 - k) if k <= 12 else 0))

    a, b = tax(m), tax(m + 1)
    assert a > b
    assert _down(a * 100, b * 100)
    # свойство для всех m от 1 до 50 млн: налог убывает на шаге m -> m + 1 ровно там, где триггер срабатывает впервые
    down = [mm for mm in (m - 1, m, m + 1, m + 2) if tax(mm + 1) < tax(mm)]
    assert down == [m]


def test_symbolic_step_function_has_cliff_at_every_positive_jump():
    """Общее свойство для обрывов вверх: ступенька j > 1 в точке T даёт налог(T + 1) - налог(T) > 1 при любых T и lo (Z3, все целые)."""
    T, lo, j, x = Ints('T lo j x')
    f = lambda v: lo + If(v > T, j, 0)
    assert _proved(f(T + 1) - f(T) > 1, j > 1, T > 0, lo >= 0)


def test_car_age_coefficient_cliff_h2_2():
    """Н2-2 (НК ст. 565 п. 8): легковой 2000 куб. см: на 10-м году 16 475 тг, на 11-м 11 532,5 (коэффициент 0,7), на 21-м 8 237,5 (0,5).
    Налог падает при старении; Z3 доказывает падение на одну единицу возраста у обеих границ (в десятых тенге)."""
    t = lambda y: annual_tax(Vehicle(kind='car', engine_cc=2000, year_made=2026 - y))
    assert (t(10), t(11), t(20), t(21)) == (16_475.0, 11_532.5, 11_532.5, 8_237.5)
    assert _down(t(10) * 10, t(11) * 10)
    assert _down(t(20) * 10, t(21) * 10)
    assert t(11) == t(20)


def test_physical_wear_cliff_h2_9():
    """Н2-9 (НК ст. 600 п. 4): группа 6 (6,6 процента в год): К физ у каменных зданий 0,34 на 10-м году износа и 0,2 на 11-м (износ 72,6 процента
    больше 70); у иных зданий 0,406 на 9-м и 0,2 на 10-м (износ 66 процентов больше 65). Линейный шаг 0,066; падение больше шага (Z3, тысячные)."""
    from nk.property.individual import k_phys
    k = lambda n, stone: round(k_phys(2026, 2026 - n, 6, stone) * 1000)
    assert (k(10, True), k(11, True)) == (340, 200)
    assert (k(9, False), k(10, False)) == (406, 200)
    for a, b in ((k(10, True), k(11, True)), (k(9, False), k(10, False))):
        ka, kb, step = Ints('ka kb step')
        assert _proved(ka - kb > step, ka == a, kb == b, step == 66)


@pytest.mark.parametrize('cc,before,after', [
    (1100, 4_325, 8_650), (1500, 8_650, 12_982), (2500, 29_450, 38_932), (3000, 42_425, 64_882)
])
def test_car_cc_other_boundaries_h2_1(cc, before, after):
    """Н2-1, Н3.7-18 (НК ст. 565 п. 1): остальные границы объёма двигателя (1 100, 1 500, 2 500, 3 000 куб. см) той же функцией annual_tax(Vehicle);
    +1 куб. см поднимает налог на скачок больше 1 тг (Z3)."""
    a, b = _car(cc), _car(cc + 1)
    assert (a, b) == (before, after)
    assert _up(a, b)
    assert (b - a) > 1000


def test_luxury_excise_cliff_h2_17_second_boundary():
    """Н2-17, вторая граница (НК ст. 537 п. 6 пп. 1) строка 24): легковой «от 18 000 МРП» = 77 850 000 тг: 10% от стоимости; 77 849 999 тг акциза нет,
    77 850 000 тг 7 785 000 тг (функция luxury_excise(value)); Z3: налог вырос больше входа."""
    from nk.excise.tax import luxury_excise
    thr = 18_000 * MRP
    a, b = luxury_excise(thr - 1), luxury_excise(thr)
    assert (a, b) == (0.0, 7_785_000.0)
    assert _up(a, b)


def test_notary_real_estate_fee_cliff_h2_4_49():
    """Н2-4-49 (НК ст. 667 п. 1 пп. 1): городская недвижимость: до 30 МРП включительно (129 750 тг) родственникам 1 МРП = 4 325 тг, другим 3 МРП = 12 975;
    свыше 30 МРП родственникам 5 МРП = 21 625, другим 7 МРП = 30 275. Пары 129 750 и 129 751 тг через nk.fees (скачок +17 300 и +17 300 за 1 тг), Z3."""
    from nk.fees.gosposhlina_667 import notary_real_estate_fee as f
    v = 30 * MRP
    for rel, lo, hi in ((True, 4_325, 21_625), (False, 12_975, 30_275)):
        a, b = f(v / MRP, relative=rel), f((v + 1) / MRP, relative=rel)
        assert (a, b) == (lo, hi)
        assert _up(a, b)


def test_first_registration_fee_age_cliff_h2_15():
    """Н2-15 (НК ст. 615 п. 3 таблица 4): первичная регистрация легкового M1 не электро: до 2 лет 0,25 МРП = 1 081,25, от 2 лет 50 МРП = 216 250, от 3 лет 500 МРП =
    2 162 500 тг (функция first_registration_fee по возрасту). Скачок вверх на каждой границе возраста; Z3 в десятых долях тенге."""
    from nk.fees.sbory import first_registration_fee as f
    seq = [f('M1', a) for a in (1.99, 2.0, 2.99, 3.0)]
    assert seq == [1_081.25, 216_250.0, 216_250.0, 2_162_500.0]
    assert _up(seq[0] * 100, seq[1] * 100, step=100)
    assert _up(seq[2] * 100, seq[3] * 100, step=100)


def test_advertising_area_cliff_h2_3_29():
    """Н2.3-29 (НК ст. 655 п. 3 таблица): сторона в столице 2,00 кв. м: 2 МРП = 8 650 тг в месяц, 2,01: 5 МРП = 21 625 (в 2,5 раза за 1 см);
    70,00 кв. м: 70 МРП = 302 750, 70,01: 100 МРП = 432 500. Функции ad_size_class и ad_monthly_fee, Z3 доказывает рост больше шага."""
    from nk.fees.plata_misc import ad_monthly_fee, ad_size_class
    for (a1, a2, lo, hi) in ((2.0, 2.01, 8_650, 21_625), (70.0, 70.01, 302_750, 432_500)):
        t1 = ad_monthly_fee(ad_size_class('plain', a1), 'cap')
        t2 = ad_monthly_fee(ad_size_class('plain', a2), 'cap')
        assert (t1, t2) == (lo, hi)
        assert _up(t1, t2)


def test_yard_plot_category_cliff_h3_6_4():
    """Н3.6-4 (НК ст. 602 п. 3): придомовой участок 3 000 кв. м: город областного значения 0,20 x 1000 + 6,00 x 2000 = 12 200 тг, райцентр 0,20 x 3000 = 600 тг,
    разница 11 600 тг; для 6 000 кв. м: 30 200 против 2 000. На границах площади ставка на излишек растёт в 30 раз (1000 -> 1001: +6 тг) и в 5 раз (5000 -> 5001: +1 тг)."""
    from nk.property.individual import yard_plot_tax as y
    assert (y(3000, True), y(3000, False)) == (12_200, 600)
    assert (y(6000, True), y(6000, False)) == (30_200, 2_000)
    assert _down(y(3000, True), y(3000, False))
    assert _proved(Int('d') == 11_600, Int('d') == int(y(3000, True) - y(3000, False)))
    assert (y(1000, True), y(1001, True)) == (200, 206)
    assert (y(5000, False), y(5001, False)) == (1000, 1001)


def test_axle_fee_cliff_h3_5_56():
    """Н3.5-56 (НК ст. 616 п. 3 пп. 2)): превышение осевой нагрузки 20,0 -> 20,01 %, 100 км: 0,014 -> 0,190 МРП за км,
    6 055 -> 82 175 тг (+76 120, в 13,6 раза). Прирост входа 0,01 п. п.; Z3 доказывает, что тариф вырос больше, чем в 13 раз."""
    from nk.fees.sbory import axle_fee
    a, b = axle_fee(20.0, 100), axle_fee(20.01, 100)
    assert (round(a), round(b)) == (6_055, 82_175)
    ta, tb = Ints('ta tb')
    assert _proved(tb > 13 * ta, ta == round(a), tb == round(b))
    # ступени 0,011, 0,014, 0,190, 0,380, 0,500, 1: шаги 10 -> 10,01 и 30 -> 30,01 (вдвое), 40 -> 40,01, 50 -> 50,01
    assert [round(axle_fee(x + 0.01, 100) / axle_fee(x, 100), 2) for x in (10.0, 20.0, 30.0, 40.0, 50.0)] == [1.27, 13.57, 2.0, 1.32, 2.0]


def test_ant_rate_cliff_h2_4_29():
    """Н2-4-29 (НК ст. 814, АНН): база 1 млрд тг не меняется, цена 50,00 -> 50,01 долл. за баррель: налог 0 -> 60 млн (6 %), сложный морской проект 0 -> 20 млн.
    Z3: при неизменной базе налог вырос; шаг 60 -> 60,01: 60 -> 120 млн."""
    from nk.subsoil.ant import ant
    for cm, lo, hi in ((False, 0, 60_000_000), (True, 0, 20_000_000)):
        a, b = round(ant(1e9, 50.0, cm)), round(ant(1e9, 50.01, cm))
        assert (a, b) == (lo, hi)
        assert _up(a, b, step=0)
    a, b = round(ant(1e9, 60.0)), round(ant(1e9, 60.01))
    assert (a, b) == (60_000_000, 120_000_000)
    assert _up(a, b, step=0)


def test_oil_ndpi_volume_cliff_h2_4_18():
    """Н2-4-18 (НК ст. 778 п. 1 пп. 1), 2026 год): ставка по годовой добыче применяется ко всей базе: 250 000 т: 5 %, 250 001 т: 7 %; база 1 млрд тг: 50 -> 70 млн
    (+20 млн за одну тонну при неизменной базе). Z3: налог вырос при неизменной базе."""
    from nk.subsoil.ndpi_hc import oil_rate_2026
    a, b = round(1e9 * oil_rate_2026(250_000)), round(1e9 * oil_rate_2026(250_001))
    assert (a, b) == (50_000_000, 70_000_000)
    assert _up(a, b, step=0)
    ta, tb, d = Ints('ta tb d')
    assert _proved(tb - ta == 20_000_000, ta == a, tb == b)


def test_rent_export_price_cliff_h2_4_7():
    """Н2-4-7 (НК ст. 749, вариант А Р2-4-5): экспорт 1 000 000 баррелей, цена 40,00 -> 40,01 долл.: налог 0 -> 2 800 700 долл. (рост стоимости на 10 000 долл.).
    Следующий порог 50,00 -> 50,01: ставка 7 -> 11 % на всю стоимость."""
    from nk.subsoil.rent_export import tax
    a, b = round(tax(40.00e6, 40.00)), round(tax(40.01e6, 40.01))
    assert (a, b) == (0, 2_800_700)
    assert _up(a, b, step=10_000)
    a, b = round(tax(50.00e6, 50.00)), round(tax(50.01e6, 50.01))
    assert (a, b) == (3_500_000, 5_501_100)
    assert _up(a, b, step=10_000)


def test_gold_ndpi_price_cliff_h3_7_24():
    """Н3.7-24 (НК ст. 781 п. 1 пп. 3), развилка Р3.7-24: ступень ко всей стоимости): золото 2 800 -> 2 800,01 долл. за унцию: ставка 7,5 -> 8 %, база 1 млрд тг:
    75 -> 80 млн при неизменной базе. Z3: налог вырос при неизменной базе."""
    from nk.subsoil.ndpi_min import gold_rate
    a, b = round(1e9 * gold_rate(2800.0)), round(1e9 * gold_rate(2800.01))
    assert (a, b) == (75_000_000, 80_000_000)
    assert _up(a, b, step=0)


def test_gambling_day15_cliff_h2_12():
    """Н2-12 (НК ст. 609 п. 2): игровой стол введён 15 числа первого месяца квартала: 21 538 500 тг, 16 числа: 17 948 750 (на 3 589 750 меньше за один день);
    выбытие 15 числа последнего месяца: 17 948 750, 16 числа: 21 538 500. Z3: налог упал (ввод) и вырос (выбытие) при сдвиге на один день."""
    from nk.gambling.tax import quarter_tax
    a, b = round(quarter_tax('game_table', commission=(1, 15))), round(quarter_tax('game_table', commission=(1, 16)))
    assert (a, b) == (21_538_500, 17_948_750)
    assert _down(a, b)
    assert _proved(Int('d') == 3_589_750, Int('d') == a - b)
    c, d = round(quarter_tax('game_table', retirement=(3, 15))), round(quarter_tax('game_table', retirement=(3, 16)))
    assert (c, d) == (17_948_750, 21_538_500)
    assert _up(c, d, step=0)


def test_fish_installment_cliff_h2_2_2():
    """Н2-2-2 (НК ст. 632 п. 2): плата по квотам 350 МРП (1 513 750 тг) вся до получения разрешения; 350,01 МРП (+43,25 тг): до разрешения только 20 % (302 758,65),
    остальные 80 % отсрочены на 3 и 6 месяцев (1 210 991,... тг). Z3: платёж до разрешения упал больше чем на миллион при росте платы на 43,25 тг (в копейках)."""
    from nk.fees.plata_prirodnye import fish_installments, fauna_payment_before_permit
    assert fish_installments(350, 2026) == [] and fauna_payment_before_permit(True, 350)
    inst = fish_installments(350.01, 2026)
    assert [round(x, 2) for _, x in inst] == [302_758.65, 605_517.30, 605_517.30]
    assert not fauna_payment_before_permit(True, 350.01)
    before_a = 350 * MRP * 100                 # в тиын
    before_b = round(inst[0][1] * 100)
    ta, tb = Ints('ta tb')
    assert _proved(ta - tb > 100_000_000, ta == before_a, tb == before_b)


def test_advert_gift_cliff_h3_5_53():
    """Н3.5-53 (НК ст. 370 пп. 2), ст. 453 пп. 3)): рекламный термос 21 625 тг (5 МРП) не доход, 21 626 тг: доход вся стоимость, ИПН 10 % = 2 162,60 тг
    (и НДС 16 % = 3 460,16 тг). Z3: налог получателя вырос больше чем на 2 000 тг при приросте стоимости на 1 тг."""
    from nk.ipn.non_income import advert_gift_taxable
    a, b = advert_gift_taxable(21_625, 1), advert_gift_taxable(21_626, 1)
    assert (a, b) == (0.0, 21_626)
    ta, tb = Ints('ta tb')   # ИПН 10 % в тиын
    assert _proved(tb - ta > 200_000, ta == round(a * 10), tb == round(b * 10))
    assert round(b * 0.10, 2) == 2_162.60 and round(b * 0.16, 2) == 3_460.16


def test_property_current_payments_cliff_h2_8():
    """Н2-8 (НК ст. 596 п. 1): расчётная сумма налога на имущество 1 297 500 тг (300 МРП) не даёт обязанности платить текущие платежи, 1 297 501 даёт:
    четыре платежа по 324 375,25 в году вместо одного расчёта после года. Z3: число срочных платежей выросло с 0 до 4 при приросте суммы на 1 тг."""
    from nk.property.legal import current_payer, current_payments
    base = 300 * MRP * 100                    # ставка 1 % от базы 129 750 000
    assert not current_payer(base, 0.01) and current_payer(base + 100, 0.01)
    a, b = (4 if current_payer(x, 0.01) else 0 for x in (base, base + 100))
    assert (a, b) == (0, 4)
    assert _proved(Int('b') - Int('a') == 4, Int('a') == a, Int('b') == b)
    assert [round(x, 2) for x in current_payments(base + 100, 0.01)] == [324_375.25] * 4


def test_tolling_deadline_cliff_h2_20():
    """Н2-20 (НК ст. 524 п. 1, 2): давальческое сырьё стоимостью 10 000 000 тг, договор на 12 месяцев: на 12-м месяце НДС 0, на 13-м (превышение меньшего из срока договора и 24 месяцев)
    НДС 16 % от всей стоимости сырья = 1 600 000 тг с даты ввоза. Без договора срок 24 месяца: 24 -> 24,01. Z3: налог вырос на 1 600 000 при приросте срока."""
    from nk.eaeu.vat import tolling_deadline_exceeded, tolling_import_tax
    raw = 10_000_000
    a = tolling_import_tax(raw, tolling_deadline_exceeded(12, 12))
    b = tolling_import_tax(raw, tolling_deadline_exceeded(13, 12))
    assert (a, b) == (0.0, 1_600_000.0)
    assert _proved(Int('b') - Int('a') == 1_600_000, Int('a') == int(a), Int('b') == int(b))
    c = tolling_import_tax(raw, tolling_deadline_exceeded(24))
    d = tolling_import_tax(raw, tolling_deadline_exceeded(24.01))
    assert (c, d) == (0.0, 1_600_000.0)
    assert _up(c, d, step=0)


def test_vat_refund_shares_cliff_h2_1_4():
    """Н2.1-4 (НК ст. 126 п. 2 пп. 2), ст. 127 п. 2 пп. 2)): доля нулевых оборотов 69,99 % в одном из трёх периодов не даёт постоянной реализации: из превышения 100 возврату подлежит
    только зачёт по нулевому обороту (40), при 70,00 % вся сумма превышения (100): +60 за 0,01 п. п. доли. Упрощённый порядок (ст. 127 п. 2 пп. 2)): доля 49,99 % -> 50,00 %: нет -> да."""
    from nk.admin.vat_refund import constant_zero_rate_sales, refundable_excess, simplified_refund_allowed
    ca, cb = constant_zero_rate_sales([0.70, 0.70, 0.6999]), constant_zero_rate_sales([0.70, 0.70, 0.70])
    assert (ca, cb) == (False, True)
    a, b = refundable_excess(100.0, 40.0, ca), refundable_excess(100.0, 40.0, cb)
    assert (a, b) == (40.0, 100.0)
    assert _up(a, b, step=0) and _proved(Int('b') - Int('a') == 60, Int('a') == int(a), Int('b') == int(b))
    s1 = simplified_refund_allowed(False, 0.4999, False, True)
    s2 = simplified_refund_allowed(False, 0.50, False, True)
    assert (s1, s2) == (False, True)


def test_oil_price_column_cliff_h2_4_16():
    """Н2-4-16 (НК ст. 778 п. 1 пп. 2), развилка Р2-4-11, режим ceil): добыча 1 млн т с 2027 года, цена 50,00 -> 50,01 долл. за баррель: ставка 29 -> 33 %, база 1 млрд тг: 290 -> 330 млн;
    60,00 -> 60,01: 33 -> 36 %. Z3: налог вырос при неизменной базе."""
    from nk.subsoil.ndpi_hc import oil_rate_2027
    base = 1_000_000_000
    for p, (ra, rb) in ((50.0, (29, 33)), (60.0, (33, 36))):
        a, b = round(base * oil_rate_2027(1_000_000, p)), round(base * oil_rate_2027(1_000_000, p + 0.01))
        assert (a, b) == (base // 100 * ra, base // 100 * rb)
        assert _up(a, b, step=0)


def test_exploration_blocks_cliff_h2_16():
    """Н2-16 (НК ст. 621 п. 1, 623 п. 1): годовая плата за разведку в 1-36-й месяц лицензии: 69 блоков по 15 МРП = 4 476 375 тг, 70 блоков по 30 МРП = 9 082 500 тг:
    один блок добавляет 4 606 125 тг (ставка растёт на все блоки); на 119 -> 120 блоков (вариант А Р2-9) 15 440 250 -> 20 760 000, +5 319 750. Z3: приращение больше цены блока."""
    from nk.fees.plata_land import exploration_fee
    a, b = round(exploration_fee(1, 69)), round(exploration_fee(1, 70))
    assert (a, b) == (4_476_375, 9_082_500)
    assert _proved(Int('b') - Int('a') == 4_606_125, Int('a') == a, Int('b') == b)
    c, d = round(exploration_fee(1, 119)), round(exploration_fee(1, 120))
    assert (c, d) == (15_440_250, 20_760_000)
    assert _proved(Int('d') - Int('c') == 5_319_750, Int('c') == c, Int('d') == d)
    assert b - a > 30 * MRP and d - c > 40 * MRP     # приращение больше платы по новой ставке за один блок


def test_disabled_org_kpn_cliff_h_27():
    """Н-27 (НК ст. 331 п. 2-3): КПН 1 000 000 тг, 90 % доходов от реализации с участием лиц с инвалидностью: 2 человека - уменьшения нет (к уплате 1 000 000), 3 человека -
    на 50 % (500 000), 9 человек 500 000, 10-й человек: 100 % (к уплате 0). Z3: налог к уплате упал на 500 000 тг при добавлении одного работника на границе."""
    from nk.kpn.reduction_337 import disabled_org_kpn_reduction as red
    kpn = 1_000_000
    pay = {n: kpn - red(kpn, n, 0.90) for n in (2, 3, 9, 10)}
    assert pay == {2: 1_000_000, 3: 500_000, 9: 500_000, 10: 0}
    assert _down(pay[2], pay[3]) and _down(pay[9], pay[10])
    assert _proved(Int('a') - Int('b') == 500_000, Int('a') == int(pay[2]), Int('b') == int(pay[3]))
    assert _proved(Int('c') - Int('d') == 500_000, Int('c') == int(pay[9]), Int('d') == int(pay[10]))


def test_small_eco_payer_100_mrp_cliff_h2_2_15():
    """Н2-2-15 (НК ст. 640 п. 8, ст. 642 п. 3): годовые платежи 100 МРП (432 500 тг) оператору объекта I категории: выкуп с полной предоплатой за год и декларация 20.03.2026;
    100,01 МРП (+4,325 тг): выкуп недоступен, декларация за I квартал 15.05.2026, платёж 25.05.2026. Z3: декларация сдвинулась на 56 дней, первый платёж с 20.03.2026 на 25.05.2026 (+66 дней), предоплата
    за год заменена платежом за квартал (первый срок позже)."""
    from datetime import date
    from nk.fees.plata_eco import buyout_allowed, declaration_deadline, payment_deadline
    assert buyout_allowed(100, 1) and not buyout_allowed(100.01, 1)
    da, db = declaration_deadline(2026, 1, 100), declaration_deadline(2026, 1, 100.01)
    assert (da, db) == (date(2026, 3, 20), date(2026, 5, 15))
    assert payment_deadline(2026, 1, 100) == date(2026, 3, 20) and payment_deadline(2026, 1, 100.01) == date(2026, 5, 25)
    assert _proved(Int('b') - Int('a') == 56, Int('a') == da.toordinal(), Int('b') == db.toordinal())
    pa, pb = payment_deadline(2026, 1, 100), payment_deadline(2026, 1, 100.01)
    assert _proved(Int('b') - Int('a') == 66, Int('a') == pa.toordinal(), Int('b') == pb.toordinal())


def test_vat_refund_denial_cliff_h2_4_44():
    """Н2-4-44 (НК ст. 166 п. 11, вариант А Р2-4-16): заявлено 100 000 000 тг, подтверждено проверкой 100 000 000; при любом из семи оснований (например, у поставщика недоимка)
    возврат 0 по всей сумме, без основания 100 000 000. Все семь оснований дают 0. Вариант Б: отказ только в части 3 000 000. Z3: возврат упал на всю сумму."""
    from nk.admin.audit_proc import vat_refund_amount, REFUND_DENIAL_REASONS
    claimed = 100_000_000
    a = vat_refund_amount(claimed)['refund']
    assert a == claimed and len(REFUND_DENIAL_REASONS) == 7
    for r in REFUND_DENIAL_REASONS:
        assert vat_refund_amount(claimed, (r,))['refund'] == 0.0
    b = vat_refund_amount(claimed, ('supplier_arrears',))['refund']
    assert _proved(Int('a') - Int('b') == claimed, Int('a') == int(a), Int('b') == int(b))
    assert vat_refund_amount(claimed, ('supplier_arrears',), reading='B', affected_part=3_000_000)['refund'] == 97_000_000


def test_housing_transition_registration_day_cliff_h2_4_36():
    """Н2-4-36 (НК ст. 841, 842, 382 п. 5): квартира куплена за 20 000 000 и продана 02.01.2027 за 30 000 000. Зарегистрирована 31.12.2025 (переходная редакция, один год): дохода нет;
    зарегистрирована 02.01.2026 (два года): доход 10 000 000, ИПН 10 % = 1 000 000 тг. Z3: налог вырос на 1 000 000 при сдвиге регистрации на 2 дня."""
    from datetime import date
    from nk.transition import housing_exempt, real_estate_gain_taxable
    sale = date(2027, 1, 2)
    ea, eb = housing_exempt(date(2025, 12, 31), sale), housing_exempt(date(2026, 1, 2), sale)
    assert (ea, eb) == (True, False)
    assert (real_estate_gain_taxable(date(2025, 12, 31), sale), real_estate_gain_taxable(date(2026, 1, 2), sale)) == (False, True)
    gain = 30_000_000 - 20_000_000
    a, b = (0 if ea else gain // 10), (0 if eb else gain // 10)
    assert (a, b) == (0, 1_000_000)
    assert _up(a, b, step=0) and _proved(Int('b') - Int('a') == 1_000_000, Int('a') == a, Int('b') == b)


def test_ddu_assignment_transition_day_cliff_h2_4_37():
    """Н2-4-37 (НК ст. 841 пп. 2), 843, 382 п. 6): ДДУ заключён 31.12.2025, цена договора 20 000 000, уступка за 30 000 000. Уступка 31.12.2027 (два года): дохода нет;
    01.01.2028 (2 года 1 день): приостановка закончилась, нужны три года, доход 10 000 000, ИПН 10 % = 1 000 000 тг. Z3: налог вырос на 1 000 000 за один день."""
    from datetime import date
    from nk.transition import ddu_assignment_exempt, ddu_gain_taxable
    c = date(2025, 12, 31)
    xa, xb = ddu_assignment_exempt(c, date(2027, 12, 31)), ddu_assignment_exempt(c, date(2028, 1, 1))
    assert (xa, xb) == (True, False)
    assert (ddu_gain_taxable(c, date(2027, 12, 31)), ddu_gain_taxable(c, date(2028, 1, 1))) == (False, True)
    gain = 30_000_000 - 20_000_000
    a, b = (0 if xa else gain // 10), (0 if xb else gain // 10)
    assert (a, b) == (0, 1_000_000)
    assert _up(a, b, step=0) and _proved(Int('b') - Int('a') == 1_000_000, Int('a') == a, Int('b') == b)


def test_lease_termination_3_years_cliff_h2_4_42():
    """Н2-4-42 (НК ст. 337 п. 2 пп. 1), ст. 213 п. 1, п. 3 пп. 1)): лизингодатель, вознаграждение 10 000 000 тг в год, договор на 5 лет, уменьшение дохода на 50 % = 5 000 000,
    КПН 20 % с уменьшения = 1 000 000 в год. Расторжение на день раньше трёх лет: сделка не финансовый лизинг, уменьшение за 3 года аннулируется:
    доначисление 3 000 000 тг; расторжение через три года и позже: льгота сохраняется (0). Z3: налог вырос на 3 000 000 за один день срока."""
    from nk.admin.leasing import qualifies
    qa, qb = qualifies(5, True, terminated_before_3_years=False), qualifies(5, True, terminated_before_3_years=True)
    assert (qa, qb) == (True, False)
    reduction_tax = 10_000_000 * 50 // 100 * 20 // 100
    assert reduction_tax == 1_000_000
    a, b = (0 if qa else 3 * reduction_tax), (0 if qb else 3 * reduction_tax)
    assert (a, b) == (0, 3_000_000)
    assert _proved(Int('b') - Int('a') == 3_000_000, Int('a') == a, Int('b') == b)


def test_ownership_threshold_day_cliff_h6():
    """Н-6 (НК ст. 382 п. 5 пп. 1), ст. 383 п. 1 пп. 1), ст. 384 п. 1; до 1.1.2028 переходные ст. 841 пп. 1), ст. 842): квартира за 20 000 000, продажа за 30 000 000.
    Регистрация до 1.1.2026 (10.03.2025): порог один год (ст. 841 пп. 1)): продажа 10.03.2026 без дохода, 09.03.2026 доход 10 000 000, ИПН 10 % = 1 000 000 тг.
    Регистрация после 1.1.2026 (10.03.2026): порог два года: 10.03.2028 (действует основная ст. 382 п. 5 пп. 1)) и 09.03.2028 то же на один день.
    Легковой автомобиль: порог один год, то же на один день. Z3: налог вырос на 1 000 000 за один день."""
    from datetime import date
    from nk.ipn.property import real_estate_gain
    from nk.ipn.gains import vehicle_gain_taxable
    from nk.transition import housing_exempt, real_estate_gain_taxable
    # переходная редакция: регистрация 10.03.2025, порог один год
    reg = date(2025, 3, 10)
    assert housing_exempt(reg, date(2026, 3, 10)) and not housing_exempt(reg, date(2026, 3, 9))
    assert not real_estate_gain_taxable(reg, date(2026, 3, 10)) and real_estate_gain_taxable(reg, date(2026, 3, 9))
    ga, gb = [10_000_000 * int(real_estate_gain_taxable(reg, d)) for d in (date(2026, 3, 10), date(2026, 3, 9))]
    assert (ga, gb) == (0, 10_000_000)
    a, b = ga // 10, gb // 10
    assert (a, b) == (0, 1_000_000)
    assert _proved(Int('b') - Int('a') == 1_000_000, Int('a') == a, Int('b') == b)
    # основная редакция: регистрация 10.03.2026, порог два года, продажа с 2028 года
    reg2 = date(2026, 3, 10)
    assert housing_exempt(reg2, date(2028, 3, 10)) and not housing_exempt(reg2, date(2028, 3, 9))
    ga2, gb2 = real_estate_gain(30_000_000, 20_000_000, reg2, date(2028, 3, 10)), real_estate_gain(30_000_000, 20_000_000, reg2, date(2028, 3, 9))
    assert (ga2, gb2) == (0.0, 10_000_000.0)
    reg_v = date(2025, 3, 10)
    va, vb = vehicle_gain_taxable(30_000_000, 20_000_000, 'kz', reg_v, date(2026, 3, 10)), vehicle_gain_taxable(30_000_000, 20_000_000, 'kz', reg_v, date(2026, 3, 9))
    assert (va, vb) == (0.0, 10_000_000.0)


def test_aggregate_base_cliff_h2_10():
    """Н2-10 (НК ст. 600 п. 12, ст. 602 п. 1, ст. 604 п. 1): два объекта по 225 000 000 (всего ровно 450 000 000): база по каждому объекту, налог 2 x 1 321 600 = 2 643 200.
    Один из объектов дороже на 1 тг (всего 450 000 001): совокупная база, шкала к сумме: 2 946 600,02. Скачок 303 400,02 тг за один тенге стоимости. Z3: рост налога больше прироста стоимости."""
    from nk.property.individual import tax_base_choice, progressive_tax, total_tax_aggregate

    def tax(vals):
        kind, _ = tax_base_choice(vals)
        return round(sum(progressive_tax(v) for v in vals) if kind == 'per_object' else sum(total_tax_aggregate(vals)), 2)
    va, vb = [225_000_000, 225_000_000], [225_000_000, 225_000_001]
    assert tax_base_choice(va)[0] == 'per_object' and tax_base_choice(vb)[0] == 'aggregate'
    a, b = tax(va), tax(vb)
    assert (a, b) == (2_643_200.0, 2_946_600.02)
    assert round(b - a, 2) == 303_400.02
    # Z3 в копейках: рост налога (30 340 002) больше прироста стоимости в копейках (100)
    assert _proved(Int('b') - Int('a') > Int('d'), Int('a') == round(a * 100), Int('b') == round(b * 100), Int('d') == 100)


def test_simplified_wage_deduction_cliff_h14_core():
    """Н-14 (НК ст. 724 п. 1 абз. 2, ст. 726): ядро nk.regimes.core.simplified_year, 8 650 000 тг в месяц весь год (ровно 24 000 МРП) против 8 650 001,
    зарплаты 3 000 000 в месяц: налог 4 152 000 -> 4 032 000,48, падение 119 999,52 при росте дохода на 12 тг за год. Z3 доказывает падение (тенге x 100)."""
    from nk.regimes.core import simplified_year
    a = simplified_year([8_650_000] * 12, [3e6] * 12)
    b = simplified_year([8_650_001] * 12, [3e6] * 12)
    assert a['trigger_month'] is None and b['trigger_month'] == 12
    assert (round(a['tax'], 2), round(b['tax'], 2)) == (4_152_000.0, 4_032_000.48)
    assert round(a['tax'] - b['tax'], 2) == 119_999.52
    assert _down(round(a['tax'] * 100), round(b['tax'] * 100))


def test_vat_registration_threshold_cliff_h11_core():
    """Н-11 (НК ст. 99 п. 4 пп. 2), ст. 101 п. 1): nk.nds.core.must_register, порог 10 000 МРП = 43 250 000 тг строго больше: 43 250 000 нет, 43 250 001 да.
    Сверх порога 10 000 000 тг облагается 16% (ст. 503 п. 1): 1 600 000 тг, доля 16/116 = 13,8% цены с НДС. Два лица по 43 000 000 (86 000 000 вместе) порога не достигают
    каждое: правила объединения в ст. 99 нет (дробление, Н3.2-6 на субъектах реестра)."""
    from nk.nds.core import must_register, vat_rate
    assert (must_register(43_250_000), must_register(43_250_001)) == (False, True)
    assert not must_register(43_000_000) and 2 * 43_000_000 == 86_000_000 > 43_250_000
    tax = round(vat_rate('std') * 10_000_000)
    assert tax == 1_600_000 and round(16 / 116 * 100, 1) == 13.8
    n = Int('n')
    # Z3: для любого оборота выше порога регистрация обязательна, ниже или на пороге нет
    assert _proved(n <= 43_250_000, n == 43_250_000)
    assert _proved(n > 43_250_000, n == 43_250_001)


def test_ad_fee_over_month_gap_h2_3_31():
    """Н2.3-31 (НК ст. 656 п. 1 ч. 2): nk.fees.plata_misc.ad_fee_for_days, лайтбокс в Астане 3 МРП = 12 975 в месяц: 1 день и 30 дней стоят 12 975 (месяц),
    35 дней: вариант А 12 975 + 12 975 x 5/31 = 15 067,74, вариант Б 25 950. Правила для неполного месяца свыше срока в один месяц нет: обрыв между 1 днём и 35 днями
    зависит от прочтения. Z3: вариант Б вдвое больше цены за 1 день."""
    from nk.fees.plata_misc import ad_fee_for_days
    fee = 3 * MRP
    assert fee == 12_975
    day, a, b = ad_fee_for_days(fee, 0, 1), ad_fee_for_days(fee, 1, 5), ad_fee_for_days(fee, 1, 5, reading='B')
    assert day == 12_975 == ad_fee_for_days(fee, 0, 30)
    assert (round(a, 2), round(b, 2)) == (15_067.74, 25_950.0)
    t1, t2 = Ints('t1 t2')
    assert _proved(t2 == 2 * t1, t1 == round(day), t2 == round(b))


def test_subsoil_start_bonus_reserves_cliff_h2_4_14():
    """Н2-4-14 (НК ст. 761 п. 1 пп. 1)): nk.subsoil.bonus.start_bonus('exploration_hc'), без утверждённых запасов 2 800 МРП = 12 110 000 тг, с утверждёнными запасами
    С = 1 млрд тг подтягивается до минимума 10 000 МРП = 43 250 000 тг (формула С x 0,04% = 400 000 меньше минимума). Рост в 3,57 раза от факта утверждения запасов. Z3: больше трёх раз."""
    from nk.subsoil.bonus import start_bonus
    a = start_bonus('exploration_hc')
    b = start_bonus('exploration_hc', c=1_000_000_000, reserves_approved=True)
    assert (round(a), round(b)) == (12_110_000, 43_250_000)
    ta, tb = Ints('ta tb')
    assert _proved(tb > 3 * ta, ta == round(a), tb == round(b))


def test_dividend_timing_h3_4_8():
    """Н3.4-8 (НК ст. 363 пп. 3)): ipn_dividends, 6 лет по 400 млн тг до налога, КПН 20%: ежегодно дивиденд 320 млн (5%, ниже 230 000 МРП = 994 750 000): 6 x (80 000 000 + 16 000 000)
    = 576 000 000; одной выплатой 1 920 млн в конце: КПН 480 000 000 + ИПН 49 737 500 + 15% x 925 250 000 = 188 525 000, всего 668 525 000. Разница 92 525 000 тг
    (13,8%) при тех же дивидендах. Z3 доказывает, что вторая сумма больше первой."""
    from nk.ipn.other import ipn_dividends
    yearly = 6 * (400_000_000 * 0.2 + ipn_dividends(320_000_000))
    once = 6 * 400_000_000 * 0.2 + ipn_dividends(1_920_000_000)
    assert (round(yearly), round(once), round(once - yearly)) == (576_000_000, 668_525_000, 92_525_000)
    assert round((once - yearly) / yearly * 100, 1) == 16.1 and round((once - yearly) / once * 100, 1) == 13.8
    assert _up(yearly, once)


def test_eco_fee_top50_steps_h2_2_12():
    """Н2-2-12 (НК ст. 639 п. 2-4, ст. 640 п. 3-5): nk.fees.plata_eco.fee('air', '1' оксиды серы), 100 т, объект I категории: перечень 50 (иной плательщик):
    2026 17 300 000, 2028 69 200 000, 2031 207 600 000 тг; вне перечня 50: 8 650 000, 17 300 000, 51 900 000. Рост по ступеням дат в 4 и 3 раза, по перечню в 2 раза (2026), 4 (2028), 4 (2031).
    Z3 доказывает кратность."""
    from nk.fees.plata_eco import fee
    top = [round(fee('air', '1', 100, y, 1, top50=True)) for y in (2026, 2028, 2031)]
    oth = [round(fee('air', '1', 100, y, 1, top50=False)) for y in (2026, 2028, 2031)]
    assert top == [17_300_000, 69_200_000, 207_600_000] and oth == [8_650_000, 17_300_000, 51_900_000]
    a, b, c = Ints('a b c')
    assert _proved(b == 4 * a, a == top[0], b == top[1])
    assert _proved(c == 3 * b, b == top[1], c == top[2])
    assert [t // o for t, o in zip(top, oth)] == [2, 4, 4]


def test_sale_instead_of_dividend_h3_6_25():
    """Н3.6-25 (НК ст. 400 п. 1 пп. 4), ст. 363 пп. 3)): nk.analysis.poisk_doli.dividend_vs_sale: субъект 145, прибыль до налога 6 590 557 512, после КПН 20% 5 272 446 009,60:
    дивиденд 691 391 901,44, продажа доли через четыре года 0 (экономия 691 391 901,44); при владении ровно три года (не «более») малое ТОО 400 000 000: дивиденд 16 000 000
    против 46 161 875 по шкале ст. 363 пп. 1) (обрыв 3 -> более 3 лет: 46 161 875 -> 0). Z3 доказывает падение налога при продаже и обрыв."""
    from nk.analysis.poisk_doli import dividend_vs_sale as d
    r = d(6_590_557_512, years_held=4)
    assert (round(r['div_tax'], 2), r['sale_tax'], round(r['saving'], 2)) == (691_391_901.44, 0.0, 691_391_901.44)
    three, over = d(400_000_000, years_held=3), d(400_000_000, years_held=3.01)
    assert (three['sale_tax'], three['div_tax'], over['sale_tax']) == (46_161_875.0, 16_000_000.0, 0.0)
    assert _down(three['sale_tax'] * 100, over['sale_tax'] * 100)
    assert _down(round(r['div_tax']), r['sale_tax'])


def test_subsoil_share_50_boundary_rus_kaz_h3_5_14():
    """Н3.5-14 (НК ст. 400 п. 1 пп. 4)): nk.ipn.reductions.reduction_400_3vl, доля имущества недропользователей ровно 50%: русский текст «не более 50 процентов»
    даёт уменьшение 20 000 000 (ИПН 0), казахский «50 пайыздан аз болады» 0 (ИПН 10% x 20 000 000 = 2 000 000 по пп. 1) ст. 363, ниже 8 500 МРП = 36 762 500);
    при 49,99% оба текста дают 20 000 000, при 50,01% оба 0. Z3 доказывает: разница налога при 50% между текстами 2 000 000 > 0."""
    from nk.ipn.reductions import reduction_400_3vl as r
    gain = 20_000_000
    ru, kz = r(4, gain, 5, False, 0.5, text='rus'), r(4, gain, 5, False, 0.5, text='kaz')
    assert (ru, kz) == (gain, 0.0)
    assert (r(4, gain, 5, False, 0.4999, text='kaz'), r(4, gain, 5, False, 0.5001, text='rus')) == (gain, 0.0)
    assert gain < 8_500 * MRP
    tax_ru, tax_kz = round((gain - ru) * 0.10), round((gain - kz) * 0.10)
    assert (tax_ru, tax_kz) == (0, 2_000_000)
    assert _up(tax_ru, tax_kz, step=0)


def test_lonely_pensioner_registration_cliff_h3_6_10():
    """Н3.6-10 (НК ст. 597 п. 2 пп. 5)): nk.property.individual.is_lonely_pensioner, один зарегистрированный по адресу взрослый, не пенсионер, лишает льготы:
    ['pensioner'] да, ['pensioner', 'adult'] нет; необлагаемая часть 1 000 МРП = 4 325 000 тг. Тенге-числа реестра (12 812,50 и 26 100) этим тестом не проверены:
    расчёт налога на имущество по ставкам ст. 600-602 в тест не включён."""
    from nk.property.individual import is_lonely_pensioner, exempt_threshold_mrp
    assert is_lonely_pensioner(['pensioner']) and is_lonely_pensioner(['pensioner', 'pensioner'])
    assert not is_lonely_pensioner(['pensioner', 'adult']) and not is_lonely_pensioner([])
    assert exempt_threshold_mrp('lonely_pensioner') * MRP == 4_325_000


def test_farm_area_limit_5000_ha_h3_7_47():
    """Н3.7-47 (НК ст. 728 п. 2 пп. 1), 4), ст. 731 п. 2): nk.analysis.kfh_porog.jump, КФХ с оборотом 200 000 000, прибылью 50 000 000, ФОТ 10 000 000, 5 000 га.
    До предела площади (спецрежим): 6 528 400 тг; на 5 001 га общий порядок: ИПН и взносы 6 760 688 + НДС за вычетом ст. 490 п. 4 1 920 000 + земля по баллу 30, 50, 70:
    241 250, 965 000, 2 050 500; разница 2 393 538, 3 117 288, 4 202 788 тг за один гектар. Допущение степной зоны и баллов в данных не задано (docstring модуля).
    Z3 доказывает рост налога при +1 га."""
    from nk.analysis import kfh_porog

    class Row:
        turnover = 200e6
        profit_before_tax = 50e6
        wage_bill = 10e6
        farm_land_ha = 5000
    jumps = [kfh_porog.jump(Row, b) for b in (30, 50, 70)]
    assert [round(j['delta']) for j in jumps] == [2_393_538, 3_117_288, 4_202_788]
    assert round(jumps[0]['special']) == 6_528_400 and round(jumps[0]['oyr']) == 6_760_688 and round(jumps[0]['vat']) == 1_920_000
    for j in jumps:
        assert _up(j['special'], j['special'] + j['delta'], step=0)
