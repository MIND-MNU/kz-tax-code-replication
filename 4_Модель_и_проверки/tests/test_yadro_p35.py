"""Пачка p35: nk/regimes/rules.py и nk/regimes/transitions.py по итогам сплошной перепроверки (НК ст. 716, 723, 725, 728, 718, 840)."""
from datetime import date

import pytest

import nk.regimes.rules as R


# --- notice_deadline (НК ст. 716 п. 11) ---
def test_notice_deadline_nauryz_calendar_reading():
    # 20.03.2026 пятница; 21-23.03 Наурыз (сб, вс, пн). 'two': нерабочие 24 и 25.03, рабочие 26, 27, 30, 31.03, 01.04 -> 01.04.2026
    assert R.notice_deadline(date(2026, 3, 20), 5, frozenset()) == date(2026, 4, 1)
    # 'one': нерабочий только 24.03, рабочие 25, 26, 27, 30, 31.03 -> 31.03.2026
    assert R.notice_deadline(date(2026, 3, 20), 5, frozenset(), calendar_reading='one') == date(2026, 3, 31)
    with pytest.raises(ValueError):
        R.notice_deadline(date(2026, 3, 20), calendar_reading='three')


def test_notice_deadline_deal_before_income():
    # НК ст. 716 п. 11 ч. 3: уведомление до получения дохода по сделке: доход 12.06.2026, последний день 11.06.2026
    assert R.notice_deadline(date(2026, 6, 10), 5, frozenset(), deal_income_date=date(2026, 6, 12)) == date(2026, 6, 11)
    # без сделки прежний счёт: 10.06.2026 (среда) + 5 рабочих дней = 17.06.2026
    assert R.notice_deadline(date(2026, 6, 10), 5, frozenset()) == date(2026, 6, 17)
    assert R.notice_deadline(date(2026, 7, 6)) == date(2026, 7, 13)


# --- eligible_to_return_simpl (НК ст. 716 п. 4, 7; ст. 723 п. 1, 2) ---
from nk.ipn.params import Params
from nk.regimes.transitions import State, eligible_to_return_simpl


def test_return_left_on_jan1_counts_full_year():
    # ст. 716 п. 7: «не ранее чем через один календарный год применения общеустановленного порядка»; общий порядок с 01.01.2026:
    # 2026 полный год, возврат с 2027 (Р-5 А); уход в течение 2026: 2027 закрыт, 2028 открыт
    assert eligible_to_return_simpl(State('GEN', 2026), 2027, 1_000_000_000, Params(), 2, left_on_jan1=True) is True
    assert eligible_to_return_simpl(State('GEN', 2026, left_simpl_date=date(2026, 1, 1)), 2027, 1_000_000_000) is True
    assert eligible_to_return_simpl(State('GEN', 2026), 2027, 1_000_000_000, Params(), 2) is False
    assert eligible_to_return_simpl(State('GEN', 2026, left_simpl_date=date(2026, 10, 5)), 2027, 1_000_000_000) is False
    # возврат в том же году нельзя ни при каком варианте: с 01.01.2026 и Р-5 Б (min_gap=1) срок не меньше одного года
    assert eligible_to_return_simpl(State('GEN', 2026), 2026, 1_000_000_000, min_gap=1, left_on_jan1=True) is False
    assert eligible_to_return_simpl(State('GEN', 2026), 2028, 1_000_000_000, Params(), 2) is True


def test_return_requires_723_conditions():
    # ст. 716 п. 4 пп. 1) и ст. 723 п. 2 пп. 1): юрлицо с долей других юрлиц более 25% не вправе
    st = State('GEN', 2026)
    assert eligible_to_return_simpl(st, 2028, 1_000_000_000, Params(), 2, conditions={'is_ip': False}) is True
    assert eligible_to_return_simpl(st, 2028, 1_000_000_000, Params(), 2,
                                    conditions={'is_ip': False, 'legal_share_over_25': True}) is False
    # ст. 716 п. 4 пп. 4): ИП на КФХ без ограничения п. 7, но вид деятельности из запрещённого перечня (ст. 723 п. 1 пп. 2)): False
    assert eligible_to_return_simpl(State('FARM'), 2027, 1_000_000_000, Params(), 2, conditions={'is_ip': True}) is True
    assert eligible_to_return_simpl(State('FARM'), 2027, 1_000_000_000, Params(), 2,
                                    conditions={'is_ip': True, 'forbidden_activity': True}) is False
    # Р3.9-145: ИП-нерезидент: вариант А False, вариант Б True
    nonres = {'is_ip': True, 'resident': False}
    assert eligible_to_return_simpl(st, 2028, 1_000_000_000, conditions=dict(nonres, reading_145='A')) is False
    assert eligible_to_return_simpl(st, 2028, 1_000_000_000, conditions=dict(nonres, reading_145='B')) is True


# --- simplified_conditions (НК ст. 723 п. 1, ст. 728 п. 6, ст. 716 п. 7) ---
def test_simplified_reading_145_validated():
    assert R.simplified_conditions(100_000_000, resident=False, is_ip=True, reading_145='A') is False
    assert R.simplified_conditions(100_000_000, resident=False, is_ip=True, reading_145='B') is True
    with pytest.raises(ValueError):
        R.simplified_conditions(100_000_000, resident=False, is_ip=True, reading_145='C')
    with pytest.raises(ValueError):
        R.simplified_conditions_3vl(100_000_000, reading_145='C')


def test_simplified_farm_separate_accounting():
    lim = 600_000 * 4325     # 2 595 000 000 (ст. 723 п. 1 пп. 1))
    # раздельный учёт есть (ст. 728 п. 6): доходы КФХ из предела вычитаются: 2 600 000 000 - 50 000 000 = 2 550 000 000 <= предел
    assert R.simplified_conditions(lim + 5_000_000, farm_income=50_000_000, is_ip=True) is True
    # раздельного учёта нет, 'include': доходы КФХ не отделены, 2 600 000 000 > 2 595 000 000
    assert R.simplified_conditions(lim + 5_000_000, farm_income=50_000_000, is_ip=True, farm_separate_accounting=False) is False
    # 60 000 000 в пределе при любом счёте: 'include' True, 'deny' False
    assert R.simplified_conditions(60_000_000, farm_income=50_000_000, is_ip=True, farm_separate_accounting=False) is True
    assert R.simplified_conditions(60_000_000, farm_income=50_000_000, is_ip=True, farm_separate_accounting=False,
                                   farm_no_separation='deny') is False
    with pytest.raises(ValueError):
        R.simplified_conditions(1, farm_no_separation='x')


def test_simplified_return_after_leaving():
    # ст. 716 п. 7: уход с упрощёнки в 2026 (в течение года), общий порядок весь 2027: возврат в 2028 (True), в 2027 нет (Р-5 А), да (Р-5 Б)
    kw = dict(left_simpl_year=2026, last_year_income_general=100_000_000)
    assert R.simplified_conditions(100_000_000, year=2028, **kw) is True
    assert R.simplified_conditions(100_000_000, year=2027, **kw) is False
    assert R.simplified_conditions(100_000_000, year=2027, min_gap=1, **kw) is True
    # доход последнего года на общем порядке выше предела 2 595 000 000: False
    assert R.simplified_conditions(100_000_000, year=2028, left_simpl_year=2026, last_year_income_general=2_595_000_001) is False
    with pytest.raises(ValueError):
        R.simplified_conditions(100_000_000, left_simpl_year=2026)
    assert R.simplified_conditions(100_000_000) is True


# --- farm_land_ok (НК ст. 728 п. 1, 2) ---
def test_farm_land_location_and_right():
    assert R.farm_land_ok({2: 100}) is True
    # ст. 728 п. 1: участки на территории РК на праве собственности или землепользования
    assert R.farm_land_ok({2: 100}, in_kazakhstan=False) is False
    assert R.farm_land_ok({2: 100}, land_right=False) is False


def test_farm_land_only_agricultural_in_limit():
    # ст. 728 п. 2: предел зоны 2 3500 га считается по участкам сельхозназначения: 3000 <= 3500, 600 га земель населённых пунктов не входят
    assert R.farm_land_ok({2: 3000}, non_agricultural_by_zone={2: 600}) is True
    assert R.farm_land_ok({2: 3600}) is False
    assert R.farm_land_ok({2: 3000}) is True
    assert R.farm_land_ok({}) is False
    assert R.farm_land_ok({1: 4600, 4: 500}) is False      # 5100 > 5000


# --- recognition_date_725 (НК ст. 725 п. 11) ---
def test_recognition_free_property_use_and_charity():
    assert R.recognition_date_725('free_property', receipt=date(2026, 12, 25)) == date(2026, 12, 25)
    # не используется в предпринимательских целях в периоде получения: дохода по п. 11 нет
    assert R.recognition_date_725('free_property', receipt=date(2026, 12, 25), used_in_business=False) is None
    # благотворительная помощь: «(кроме благотворительной помощи)»
    assert R.recognition_date_725('free_property', receipt=date(2026, 12, 25), charitable=True) is None
    assert R.recognition_date_725('free_property', receipt=date(2026, 5, 1), registration=date(2026, 6, 1), real_estate=True) == date(2026, 6, 1)


# --- step (НК ст. 716 п. 2, 4, 6, 7, 11-13; ст. 718 п. 2; ст. 723; ст. 840) ---
from nk.regimes.transitions import step

LIM_SIMPL = 2_595_000_000     # 600 000 x 4 325 (ст. 723 п. 1 пп. 1))


def test_step_new_taxpayer_and_unknown_regime():
    # ст. 716 п. 2: не выбрал режим: общеустановленный порядок
    assert step(State(None), 2026, 1_000_000, prefer_simpl=False).regime == 'GEN'
    assert step(State('GEN', None, [], 1_000_000), 2026, 1_000_000, prefer_simpl=False).regime == 'GEN'
    with pytest.raises(ValueError):
        step(State('PATENT'), 2026, 1_000_000)
    assert step(State('SIMPL'), 2026, 1_000_000).regime == 'SIMPL'


def test_step_gen_to_simpl_without_last_income():
    # ст. 716 п. 4 пп. 2), ст. 723 п. 1: право перехода от дохода прошлого года не зависит
    assert step(State('GEN', None, [], 0.0), 2026, 1_000_000).regime == 'SIMPL'
    assert step(State('GEN', None, [], 1_000_000), 2026, 1_000_000).regime == 'SIMPL'


def test_step_mismatch_date_split_year_and_notice():
    # ст. 716 п. 11, 12: превышение предела 2 595 000 000; с 1 января весь год ОУР, с октября: январь-сентябрь упрощёнка
    r = step(State('SIMPL'), 2026, 2_595_000_001)
    assert r.regime == 'GEN' and r.history == ['GEN'] and r.notice_due is None
    r = step(State('SIMPL'), 2026, 2_595_000_001, mismatch_date=date(2026, 1, 1))
    assert r.history == ['GEN']
    r = step(State('SIMPL'), 2026, 2_595_000_001, mismatch_date=date(2026, 10, 5))
    assert r.regime == 'GEN' and r.history == ['SIMPL', 'GEN'] and r.left_simpl_date == date(2026, 10, 5)
    # 05.10.2026 понедельник: пять рабочих дней 6, 7, 8, 9, 12.10 -> 12.10.2026
    assert r.notice_due == date(2026, 10, 12)
    # п. 11 ч. 3: сделка, доход по ней 20.10.2026: уведомление до получения дохода, 19.10.2026
    r = step(State('SIMPL'), 2026, 2_595_000_001, mismatch_date=date(2026, 10, 5), deal_income_date=date(2026, 10, 20))
    assert r.notice_due == date(2026, 10, 19)
    # самозанятый превысил 300 МРП в июле: до этого режим самозанятых
    r = step(State('SE'), 2026, 12 * 1_400_000, 1_400_000, mismatch_date=date(2026, 7, 1))
    assert r.history == ['SE', 'SIMPL']
    assert step(State('SE'), 2026, 12 * 1_400_000, 1_400_000).history == ['SIMPL']
    with pytest.raises(ValueError):
        step(State('SIMPL'), 2026, 1, mismatch_date=date(2027, 1, 5))


def test_step_left_on_jan1_returns_next_year():
    # ст. 716 п. 7: уход с упрощёнки с 01.01.2026: 2026 полный год ОУР, возврат в 2027 (Р-5 А)
    r = step(State('SIMPL'), 2026, 2_595_000_001, mismatch_date=date(2026, 1, 1))
    assert r.left_simpl_date == date(2026, 1, 1)
    # доход 2026 года на ОУР выше предела: возврат в 2027 закрыт условием по доходу (п. 7 ч. 3)
    assert step(r, 2027, 1_000_000).regime == 'GEN'
    assert step(State('GEN', 2026, ['GEN'], 1_000_000, date(2026, 1, 1)), 2027, 1_000_000).regime == 'SIMPL'
    r2 = step(State('GEN', 2026, ['GEN'], 1_000_000, date(2026, 10, 5)), 2027, 1_000_000)
    assert r2.regime == 'GEN'


def test_step_self_employed_conditions():
    # ст. 716 п. 12 ч. 2: нет уведомления об ИП: режим самозанятых прекращён, лицо не ИП
    assert step(State('SE'), 2026, 12 * 1_400_000, 1_400_000).regime == 'SIMPL'
    assert step(State('SE'), 2026, 12 * 1_400_000, 1_400_000, se_ip_notice=False).regime == 'OFF'
    # ст. 716 п. 13: без доходов снят с учёта в режиме
    assert step(State('SE'), 2026, 0.0, 0.0).regime == 'OFF'
    assert step(State('SE'), 2026, 1_200_000, 100_000, min_month_income=0.0).regime == 'OFF'
    assert step(State('SE'), 2026, 1_200_000, 100_000).regime == 'SE'
    # ст. 718 п. 2 пп. 1), 2): вид деятельности вне перечня, труд работников: режим самозанятых неприменим
    assert step(State('SE'), 2026, 1_200_000, 100_000, se_allowed_activity=False, se_ip_notice=False).regime == 'OFF'
    assert step(State('SE'), 2026, 1_200_000, 100_000, se_uses_workers=True, se_ip_notice=False).regime == 'OFF'
    assert step(State('SE'), 2026, 1_200_000, 100_000, se_uses_workers=True).regime == 'SIMPL'


def test_step_switch_by_choice():
    # ст. 716 п. 4 пп. 3), 4)
    assert step(State('SIMPL'), 2026, 1_000_000).regime == 'SIMPL'
    assert step(State('SIMPL'), 2026, 1_000_000, switch_to='FARM').regime == 'FARM'
    assert step(State('FARM'), 2026, 1_000_000).regime == 'FARM'
    assert step(State('FARM'), 2026, 1_000_000, switch_to='SIMPL').regime == 'SIMPL'
    assert step(State('FARM'), 2026, 1_000_000, switch_to='SIMPL',
                conditions={'is_ip': True, 'forbidden_activity': True}).regime == 'FARM'
    with pytest.raises(ValueError):
        step(State('SE'), 2026, 1_000_000, switch_to='FARM')
    with pytest.raises(ValueError):
        step(State('GEN'), 2026, 1_000_000, switch_to='FARM', conditions={'is_ip': False})


def test_step_723_conditions():
    # ст. 723 п. 1 пп. 2): запрещённый вид деятельности: упрощёнка неприменима
    assert step(State('SIMPL'), 2026, 1_000_000, conditions={'is_ip': True, 'forbidden_activity': True}).regime == 'GEN'
    # Р3.9-145: ИП-нерезидент: А остаётся на ОУР, Б переходит на упрощёнку
    gen = State('GEN', None, [], 1_000_000)
    assert step(gen, 2026, 1_000_000, conditions={'is_ip': True, 'resident': False, 'reading_145': 'A'}).regime == 'GEN'
    assert step(gen, 2026, 1_000_000, conditions={'is_ip': True, 'resident': False, 'reading_145': 'B'}).regime == 'SIMPL'
    # ст. 723 п. 2 пп. 1)-6): не вправе, остаются на ОУР
    for kw in ({'is_ip': False, 'legal_share_over_25': True}, {'is_ip': False, 'founder_in_other_regime_entity': True},
               {'is_ip': False, 'founder_uses_regime': True}, {'is_ip': True, 'founder_of_regime_entity': True},
               {'is_ip': False, 'nonprofit': True}, {'is_ip': True, 'sez_participant': True}):
        assert step(gen, 2026, 1_000_000, conditions=kw).regime == 'GEN', kw
    assert step(gen, 2026, 1_000_000, conditions={'is_ip': False}).regime == 'SIMPL'


def test_step_transition_840():
    # ст. 840 п. 3: спецрежим до 2026, нет уведомления до 01.03.2026: ОУР в 2026
    assert step(State('SIMPL'), 2026, 1_000_000, transition_notice_missing='other').regime == 'GEN'
    assert step(State('FARM'), 2026, 1_000_000, transition_notice_missing='other').regime == 'FARM'
    # ст. 840 п. 1: патент или СМП без уведомления: снят с учёта как ИП, самозанятый с первого чека
    assert step(State('SIMPL'), 2026, 1_200_000, 100_000, transition_notice_missing='patent').regime == 'SE'
    assert step(State('SIMPL'), 2026, 0.0, transition_notice_missing='patent').regime == 'OFF'
    assert step(State('SIMPL'), 2027, 1_000_000, transition_notice_missing='other').regime == 'SIMPL'
    with pytest.raises(ValueError):
        step(State('SIMPL'), 2026, 1_000_000, transition_notice_missing='x')
