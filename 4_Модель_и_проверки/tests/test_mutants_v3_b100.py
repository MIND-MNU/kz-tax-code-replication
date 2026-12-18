"""В3-34 / В3-100: выжившие мутанты перепрогона 07.12.2026 (окружение с requirements.txt, с hypothesis):
nk/nds/credit_methods.py (17 мест), nk/gambling/tax.py (9), nk/ipn/reductions.py (9), nk/kpn/reduction_337.py (27).
Здесь тесты, которые убивают 41 неэквивалентное место; 21 эквивалентное разобран в data/results/v3_mutants_b100_razbor.csv."""
import pytest
from datetime import date

from nk.nds import credit_methods as C
from nk.ipn import reductions as R
from nk.kpn import reduction_337 as K
from nk.kpn.core import rate


# --- nk/nds/credit_methods.py ---

def test_ст485_п2_нулевое_обязательство_и_граница_1():
    """НК ст. 485 п. 2: при нулевом обязательстве возврата зачёта нет (защита от деления на ноль);
    граница обязательства 1 тг не должна обнуляться (условие «<= 0», не «<= 1»)."""
    assert C.payment_increase(10.0, 5.0, 0.0) == 0.0
    assert C.payment_increase(10.0, 5.0, -3.0) == 0.0
    assert C.payment_increase(10.0, 1.0, 1.0) == 10.0


def test_ст485_п3_списание_точные_умолчания():
    """НК ст. 485 п. 3-4: без уменьшения по п. 1 полностью, нижний предел 0 тг (точное значение, без допуска)."""
    assert C.write_off_reduction(100.0) == 100.0
    assert C.write_off_reduction(100.0, already_reduced=100.0) == 0.0
    assert C.write_off_reduction(50.0, already_reduced=80.0) == 0.0


def test_ст486_умолчания_без_уменьшений():
    """НК ст. 486: без уменьшений и увеличений зачёт равен зачёту по ст. 480 (точное равенство)."""
    assert C.credit_with_adjustment(100.0) == 100.0


def test_ст487_п2_все_лица_перечня():
    """НК ст. 487 п. 2 пп. 1)-7): каждое из семи лиц распознаётся; при сроке 2026 действует пропорциональный метод."""
    for person in range(1, 8):
        assert C.separate_for_turnover_allowed(person, 2026, True) is True


def test_ст487_п2_срок_пп2_пп7():
    """НК ст. 487 п. 2 пп. 2) до 01.01.2028, пп. 7) до 01.01.2029 (ст. 848 п. 2)."""
    assert C.separate_for_turnover_allowed(2, 2027) is True
    assert C.separate_for_turnover_allowed(2, 2028) is False
    assert C.separate_for_turnover_allowed(7, 2028) is True
    assert C.separate_for_turnover_allowed(7, 2029) is False


def test_ст485_п1_ч2_три_года_и_29_февраля():
    """НК ст. 485 п. 1 ч. 2: трёхлетний срок от дня после срока исполнения (пп. 1)) или от передачи (пп. 2)).
    Допущение кода для несуществующей даты: 28 февраля (29.02 в не високосном году)."""
    assert C.doubtful_adjustment_date(due_date=date(2024, 2, 28)) == date(2027, 2, 28)
    assert C.doubtful_adjustment_date(delivery_date=date(2024, 2, 29)) == date(2027, 2, 28)


def test_ст489_п3_умолчания_незавершённого_строительства():
    """НК ст. 489 п. 3 пп. 2): НДСрзнс = НДСуо x Sчнс / Sн; без явных НДС и площади части доля 0, площадь всего по умолчанию 1."""
    assert C.unfinished_construction_credit(500.0) == 500.0
    assert C.unfinished_construction_credit(0.0, part_of_mixed=True, area_part=40.0, area_total=100.0) == 0.0
    assert C.unfinished_construction_credit(0.0, part_of_mixed=True, vat_separately=100.0, area_total=100.0) == 0.0
    assert C.unfinished_construction_credit(0.0, part_of_mixed=True, vat_separately=100.0, area_part=40.0) == 4000.0


def test_ст490_п4_точная_формула_80_процентов():
    """НК ст. 490 п. 4: НДСдз = (НДСобл - НДСрз - НДСпр) x 80%; без остатка «пр» (точное значение)."""
    assert C.additional_credit(100.0, 50.0) == 40.0


# --- nk/ipn/reductions.py ---

def test_ст399_п2_п3_отрицательная_прибыль_даёт_ноль():
    """НК ст. 399 п. 1-3: убыток КИК не порождает прибыли для включения (точный ноль, без нижнего предела 0.001)."""
    assert R.cfc_taxable_profit(-500.0, preferential_jurisdiction=True) == 0.0
    assert R.cfc_taxable_profit(-500.0, passive_share=0.5) == 0.0


def test_ст399_п3_нулевой_доход_без_деления():
    """НК ст. 399 п. 3: при нулевом общем доходе доля не считается (условие «<= 0», без деления на ноль)."""
    assert R.cfc_reduction_ratio(100.0, 50.0, 0.0) == 0.0


def test_ст400_п1_пп14_моральный_вред():
    """НК ст. 400 п. 1 пп. 14): вред здоровью уменьшает доход, кроме морального вреда; сумма не ниже нуля (точный ноль)."""
    assert R.reduction_400(14, 100.0, moral_damage=150.0) == 0.0
    assert R.reduction_400(14, 100.0, moral_damage=40.0) == 60.0


# --- nk/kpn/reduction_337.py ---

def test_ст337_п1_пп1_благотворительность_при_нулевом_доходе():
    """НК ст. 337 п. 1 пп. 1), 2): лимит от налогооблагаемого дохода; при нулевом доходе лимит 0 (точный ноль)."""
    assert K.charity(100.0, 0.0) == 0.0


def test_ст337_п2_пп5_граница_50_процентов_недр():
    """НК ст. 337 п. 2 пп. 5): доля имущества недропользователей не более 50% включительно; 52% не проходит."""
    assert K.securities_gain_reduction(100.0, 'shares', hold_years=4, subsoil_share=0.5) == 100.0
    assert K.securities_gain_reduction(100.0, 'shares', hold_years=4, subsoil_share=0.52) == 0.0


def test_ст331_п2_граница_3_лица_с_инвалидностью():
    """НК ст. 331 п. 2 (уменьшение КПН для организаций лиц с инвалидностью): от 3 до 10 работников 50%, 10 и более 100%.
    Граница 3 включается (не «больше 3»)."""
    assert K.disabled_org_kpn_reduction(100.0, 3, 0.95) == 50.0
    assert K.disabled_org_kpn_reduction(100.0, 2, 0.95) == 0.0
    assert K.disabled_org_kpn_reduction(100.0, 10, 0.95) == 100.0


def test_ст337_п2_пп13_срок_по_умолчанию_2026():
    """НК ст. 337 п. 2 пп. 13) (ст. 848 п. 2): по умолчанию 2026 год, норма действует (до 01.01.2027); в 2027 нет,
    ноль точный (без нижнего предела)."""
    assert K.exempt_income_reduction(13, 100.0) == 100.0
    assert K.exempt_income_reduction(13, 100.0, year=2027) == 0.0


def test_ст329_п1_граница_общего_дохода_1():
    """НК ст. 329 п. 1-2: удельный вес считается при общем доходе больше нуля; доход 0.5 тг не обнуляется условием «> 1»."""
    assert K.nonprofit_income_split(0.5, 0.0) == (0.5, 1.0)


def test_ст331_п1_граница_численности_и_фота():
    """НК ст. 331 п. 1: статус организации лиц с инвалидностью: доли не ниже 51%; нулевые знаменатели дают «нет статуса»."""
    assert K.disabled_org_status(1, 1, 1, 1, new_org=True) is True
    assert K.disabled_org_status(0, 0, 1, 10, new_org=True) is False
    assert K.disabled_org_status(6, 10, 0, 0, new_org=True) is False


def test_ст357_п2_пп3_НКО_не_по_ст330_без_социальной_сферы():
    """НК ст. 357 п. 2 пп. 3), ст. 15 п. 1: НКО без условий социальной сферы не организация социальной сферы: ставка пп. 5) 20% (а не 5%),
    уменьшения на 100% по ст. 330 нет; участие в СЭЗ результата не меняет. До 10.12.2026 тест закреплял ошибочные 5%."""
    computed, to_pay = K.npo_social_kpn(1000.0, True, False, 2026, sez_participant=True)
    assert computed == pytest.approx(1000.0 * rate('other', 2026))
    assert to_pay == pytest.approx(computed)
    # участник СЭЗ с выполненными условиями ст. 15: ст. 330 не применяется (ст. 735 п. 8), ставка пп. 3) 5%
    assert K.npo_social_kpn(1000.0, True, True, 2026, sez_participant=True) == (pytest.approx(1000.0 * rate('social', 2026)),) * 2


def test_ст330_отрицательный_доход_даёт_ноль():
    """НК ст. 330: доход НКО по социальной сфере без отрицательного значения; при убытке исчисленный налог 0 (точный ноль)."""
    assert K.npo_social_kpn(-1000.0, True, True, 2026) == (0.0, 0.0)


def test_ст328_глава32_нижние_пределы_и_умолчания():
    """НК ст. 328-331: исчисленный налог не ниже 0 (329, 331); при 330 без социальной сферы налог равен исчисленному
    по ставке 5% в 2026 (ст. 357), год по умолчанию 2026."""
    assert K.npo_chapter32_tax(329, 100.0, 150.0) == 0.0
    assert K.npo_chapter32_tax(331, 10.0, 40.0, disabled_status=False) == 0.0
    assert K.npo_chapter32_tax(329, 100.0, 0.0) == pytest.approx(20.0)
    assert K.npo_chapter32_tax(330, 100.0, 40.0, meets_social_sphere_conditions=False) == pytest.approx(60.0 * rate('other', 2026))   # ст. 15 п. 1 не выполнена: 20%


def test_ст337_п1_пп1_лизинг_ниже_нуля_налогооблагаемого():
    """НК ст. 337 п. 2 пп. 1): 50% вознаграждения не выше 50% налогооблагаемого дохода; при отрицательном доходе 0 (точный ноль)."""
    assert K.lease_reduction(1000.0, -500.0) == 0.0
