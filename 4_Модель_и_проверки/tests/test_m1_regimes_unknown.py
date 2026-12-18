"""М-1 (исполнитель 3): «неизвестно» в условиях спецрежимов: НК ст. 718 п. 2, ст. 723 п. 1-2, ст. 820 п. 2."""
from itertools import product

from nk.core.tri import UNKNOWN
from nk.regimes import rules as R
from nk.regimes.core import unified_agent_eligible, unified_agent_eligible_3vl

MRP = 4325
SE_LIM = 300 * MRP           # 1 297 500 тг, НК ст. 718 п. 2 пп. 3)
SIMPL_LIM = 600000 * MRP     # 2 595 000 000 тг, НК ст. 723 п. 1 пп. 1)


def test_718_self_employed_unknown():
    # при заданных фактах совпадает со старой функцией
    for c, a, w, ip in product([True, False], repeat=4):
        for inc in (1000, SE_LIM, SE_LIM + 1):
            assert R.self_employed_conditions_3vl(c, a, w, inc, ip) is R.self_employed_conditions(c, a, w, inc, ip)
    assert R.self_employed_conditions_3vl(True, True, False, SE_LIM, False) is True
    # доход выше 300 МРП: False при любых неизвестных фактах
    assert R.self_employed_conditions_3vl(month_income=1_300_000) is False
    # работники не заданы: UNKNOWN; ИП: False
    assert R.self_employed_conditions_3vl(True, True, UNKNOWN, 500_000, False) is UNKNOWN
    assert R.self_employed_conditions_3vl(True, True, None, 500_000, True) is False
    assert R.self_employed_conditions_3vl(True, True, False, None, False) is UNKNOWN
    assert R.self_employed_conditions_3vl() is UNKNOWN


FLAGS_723 = ('forbidden_activity', 'legal_share_over_25', 'founder_in_other_regime_entity', 'founder_uses_regime',
             'founder_of_regime_entity', 'nonprofit', 'sez_participant')
LEGAL_ONLY_723 = ('legal_share_over_25', 'founder_in_other_regime_entity', 'founder_uses_regime', 'nonprofit')   # НК ст. 723 п. 2 пп. 1)-3), 5)


def test_723_simplified_unknown_matches_old_when_known():
    for reading in ('A', 'B'):
        for res, ip in product([True, False], repeat=2):
            for inc in (1, SIMPL_LIM, SIMPL_LIM + 1):
                base = dict(resident=res, is_ip=ip, reading_145=reading)
                none = {f: False for f in FLAGS_723}
                assert R.simplified_conditions_3vl(inc, **none, **base) is R.simplified_conditions(inc, **base)
                for f in FLAGS_723:
                    kw = dict(none, **{f: True})
                    assert R.simplified_conditions_3vl(inc, **kw, **base) is R.simplified_conditions(inc, **kw, **base)


def test_723_p2_bans_by_person_form_e4_15():
    """Е4-15, НК ст. 723 п. 2: пп. 1)-3), 5) только для юридического лица, пп. 4) только для ИП (физического лица), пп. 6) для всех."""
    legal = dict(forbidden_activity=False, legal_share_over_25=False, founder_in_other_regime_entity=False, founder_uses_regime=False,
                 nonprofit=False, sez_participant=False, resident=True, is_ip=False)
    # случай аудитора: юрлицо, признак пп. 4) не задан, «да» и «нет»: везде True, известный ответ доопределением не опровергается
    for v in (UNKNOWN, None, True, False):
        assert R.simplified_conditions_3vl(100_000_000, **legal, founder_of_regime_entity=v) is True
    assert R.simplified_conditions(100_000_000, **legal, founder_of_regime_entity=True) is True
    # зеркально: ИП, признаки запретов юрлиц не заданы, «да» и «нет»: True; пп. 4) «да»: False
    ip = dict(forbidden_activity=False, founder_of_regime_entity=False, sez_participant=False, resident=True, is_ip=True)
    for f in LEGAL_ONLY_723:
        for v in (UNKNOWN, None, True, False):
            assert R.simplified_conditions_3vl(100_000_000, **ip, **{f: v}) is True
        assert R.simplified_conditions(100_000_000, **ip, **{f: True}) is True
        assert R.simplified_conditions(100_000_000, **dict(legal, **{f: True})) is False
        assert R.simplified_conditions_3vl(100_000_000, **dict(legal, **{f: True})) is False
    assert R.simplified_conditions(100_000_000, **dict(ip, founder_of_regime_entity=True)) is False
    assert R.simplified_conditions_3vl(100_000_000, **dict(ip, founder_of_regime_entity=True)) is False
    # пп. 6) для обеих форм
    assert R.simplified_conditions(1, sez_participant=True, is_ip=True) is False and R.simplified_conditions(1, sez_participant=True) is False
    # форма лица не задана: «да» по запрету одной формы даёт UNKNOWN; «да» по запретам обеих форм: False
    clean = dict(forbidden_activity=False, legal_share_over_25=False, founder_in_other_regime_entity=False, founder_uses_regime=False,
                 founder_of_regime_entity=False, nonprofit=False, sez_participant=False, resident=True)
    assert R.simplified_conditions_3vl(100_000_000, **dict(clean, founder_of_regime_entity=True)) is UNKNOWN
    assert R.simplified_conditions_3vl(100_000_000, **dict(clean, nonprofit=True)) is UNKNOWN
    assert R.simplified_conditions_3vl(100_000_000, **dict(clean, nonprofit=True, founder_of_regime_entity=True)) is False


def test_723_simplified_unknown_full_enumeration_e4_15():
    """Е4-15: полный перебор. Каждый из 10 фактов (доход года: ниже предела, выше предела, неизвестен; вид деятельности и 6 запретов п. 2,
    резидентство, форма лица: «да», «нет», «неизвестно») даёт 3^10 = 59 049 сочетаний на каждый вариант Р3.9-145. Исход _3vl должен быть известен
    тогда и только тогда, когда исходная simplified_conditions даёт одно значение при всех доопределениях неизвестных фактов, и совпадать с ним."""
    names = FLAGS_723 + ('resident', 'is_ip')
    incomes = (100_000_000, SIMPL_LIM + 1)
    for reading in ('A', 'B'):
        table = {(inc,) + vals: R.simplified_conditions(inc, reading_145=reading, **dict(zip(names, vals)))
                 for inc in incomes for vals in product((True, False), repeat=len(names))}
        n = 0
        for inc in incomes + (UNKNOWN,):
            inc_cases = incomes if inc is UNKNOWN else (inc,)
            for vals in product((True, False, UNKNOWN), repeat=len(names)):
                outcomes = {table[c] for c in product(inc_cases, *[((True, False) if v is UNKNOWN else (v,)) for v in vals])}
                expected = outcomes.pop() if len(outcomes) == 1 else UNKNOWN
                assert R.simplified_conditions_3vl(inc, reading_145=reading, **dict(zip(names, vals))) is expected, (reading, inc, vals)
                n += 1
        assert n == 59049


def test_723_simplified_unknown_cases():
    clean_ip = dict(forbidden_activity=False, sez_participant=False, founder_of_regime_entity=False, is_ip=True)
    # ИП: запреты пп. 1)-3), 5) для юрлиц не нужны; резидентство не задано: вариант А неизвестно, вариант Б да
    assert R.simplified_conditions_3vl(100_000_000, **clean_ip) is UNKNOWN
    assert R.simplified_conditions_3vl(100_000_000, **clean_ip, reading_145='B') is True
    assert R.simplified_conditions_3vl(100_000_000, **clean_ip, resident=True) is True
    # юрлицо: пп. 4) не нужен, пп. 1)-3), 5) нужны
    legal = dict(forbidden_activity=False, sez_participant=False, is_ip=False, resident=True, legal_share_over_25=False,
                 founder_in_other_regime_entity=False, founder_uses_regime=False, nonprofit=False)
    assert R.simplified_conditions_3vl(100_000_000, **legal) is True
    assert R.simplified_conditions_3vl(100_000_000, **dict(legal, nonprofit=UNKNOWN)) is UNKNOWN
    # форма лица не задана: все запреты нужны
    assert R.simplified_conditions_3vl(100_000_000, **dict(legal, is_ip=UNKNOWN)) is UNKNOWN
    # установленный запрет даёт False при неизвестном остальном
    assert R.simplified_conditions_3vl(sez_participant=True) is False
    # предел: доход выше предела, доход КФХ неизвестен: UNKNOWN; доход не выше предела: вычитаемые не нужны
    assert R.simplified_conditions_3vl(SIMPL_LIM + 1, **clean_ip, resident=True, farm_income=UNKNOWN) is UNKNOWN
    assert R.simplified_conditions_3vl(SIMPL_LIM, **clean_ip, resident=True, farm_income=UNKNOWN, joint_activity_income=None) is True
    assert R.simplified_conditions_3vl(SIMPL_LIM + 1, **clean_ip, resident=True, farm_income=1) is True
    assert R.simplified_conditions_3vl(SIMPL_LIM + 1, **clean_ip, resident=True) is False
    assert R.simplified_conditions_3vl(None, **clean_ip, resident=True) is UNKNOWN


def test_820_unified_agent_unknown():
    for vals in product([True, False], repeat=6):
        assert unified_agent_eligible_3vl(*vals) is unified_agent_eligible(*vals)
    assert unified_agent_eligible_3vl(False) is False
    assert unified_agent_eligible_3vl(True, True) is True
    assert unified_agent_eligible_3vl(True) is UNKNOWN
    # кооператив, земля не задана (в старой функции по умолчанию «да»): UNKNOWN; пчеловодство: да
    assert unified_agent_eligible_3vl(True, False, False, True) is UNKNOWN
    assert unified_agent_eligible_3vl(True, False, False, True, UNKNOWN, True) is True
    assert unified_agent_eligible_3vl(True, False, False, True, False, False) is False
    assert unified_agent_eligible_3vl(UNKNOWN, True) is UNKNOWN


def test_728_farm_land_unknown():
    for d in ({1: 5000}, {1: 5001}, {4: 500}, {4: 501}, {1: 4000, 4: 500}, {1: 4600, 4: 500}, {4: 400, 3: 1000}, {}):
        assert R.farm_land_ok_3vl(d) is R.farm_land_ok(d)
    assert R.farm_land_ok_3vl({4: 400}, (300,)) is UNKNOWN        # в зоне 4 700 > 500, в зонах 1-3 в пределах
    assert R.farm_land_ok_3vl({4: 100}, (300,)) is True           # 400 <= 500 в любой зоне
    assert R.farm_land_ok_3vl({}, (5001,)) is False               # 5 001 больше наибольшего предела
    assert R.farm_land_ok_3vl({4: 400, 1: UNKNOWN}) is UNKNOWN
    assert R.farm_land_ok_3vl({4: 501, 1: None}) is False         # зона 4 уже выше предела
    assert R.farm_land_ok_3vl({2: UNKNOWN}) is UNKNOWN


def test_346_348_kpn_unknown_part27():
    from nk.core.tri import by_cases3
    from nk.kpn.payment import (foreign_tax_credit, foreign_tax_credit_3vl, cfc_credit_kpn, cfc_credit_kpn_3vl, advance_payer,
                                advance_payer_3vl)
    for d, e, r in product([True, False], repeat=3):
        assert foreign_tax_credit_3vl(150_000, 100_000, 200_000, d, e, r) == foreign_tax_credit(150_000, 100_000, 200_000, d, e, r)
        assert cfc_credit_kpn_3vl(10_000_000, 0.5, 20, e, r, d) == cfc_credit_kpn(10_000_000, 0.5, 20, e, r, d)
    # НК ст. 346 п. 3: наименьшая из 150 000, 100 000, 200 000 = 100 000; справка или исключения не заданы: 0 или 100 000
    assert foreign_tax_credit_3vl(150_000, 100_000, 200_000, True, False, False) == 100_000
    assert foreign_tax_credit_3vl(150_000, 100_000, 200_000) is UNKNOWN
    assert foreign_tax_credit_3vl(150_000, 100_000, 200_000, has_document=False) == 0.0
    assert foreign_tax_credit_3vl(150_000, 100_000, 200_000, exempt_income=True) == 0.0
    assert foreign_tax_credit_3vl(150_000, 0, 200_000) == 0.0
    # НК ст. 346 п. 4: 10 000 000 x 0,5 x 20 / 100 = 1 000 000
    assert cfc_credit_kpn_3vl(10_000_000, 0.5, 20, False, False, True) == 1_000_000
    assert cfc_credit_kpn_3vl(10_000_000, 0.5, 20, False, False) is UNKNOWN
    assert cfc_credit_kpn_3vl(-5, 0.5, 20) == 0.0
    assert cfc_credit_kpn_3vl(10_000_000, 0.5, 20, preferential_state=True) == 0.0
    # НК ст. 348: порог 600 000 МРП
    lim = 600_000 * 4325
    for n, ex, dg, hub in product([True, False], repeat=4):
        for sgd in (lim, lim + 1):
            for y in (2028, 2029):
                assert advance_payer_3vl(sgd, 4325, n, ex, dg, hub, y) is advance_payer(sgd, 4325, n, ex, dg, hub, y)
    assert advance_payer_3vl(lim + 1, 4325, False, False, UNKNOWN, False) is True
    assert advance_payer_3vl(lim, 4325, False, False, UNKNOWN, False) is UNKNOWN
    assert advance_payer_3vl(UNKNOWN, 4325, False, False, True, False) is True        # цифровые активы: исключений нет (п. 2)
    assert advance_payer_3vl(UNKNOWN, 4325, True, False, False, False) is False
    assert advance_payer_3vl(lim + 1, 4325, False, False, False, UNKNOWN, 2028) is UNKNOWN
    assert advance_payer_3vl(lim + 1, 4325, False, False, False, UNKNOWN, 2029) is True  # пп. 6) действует до 01.01.2029
    assert advance_payer_3vl(None, 4325, False, False, False, False) is UNKNOWN
    # помощник: заданный факт не перебирается
    assert by_cases3(lambda a, b: a and b, {'a': (True, False), 'b': (True, False)}, a=False, b=UNKNOWN) is False
