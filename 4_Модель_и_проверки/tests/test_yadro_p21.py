"""Правки ядра по сплошной перепроверке, пачка p21: nk/kpn/reduction_337.py, nk/kpn/source.py, nk/kpn/status.py, nk/kpn2/cfc_profit.py."""
import pytest

from nk.kpn import reduction_337 as R


# --- disabled_org_kpn_reduction (НК ст. 331 п. 3, развилка Р3.9-331-1) ---

def test_dokr_kept():
    # совпало: НК ст. 331 п. 3 пп. 1), 2): 3-9 работников с инвалидностью 50 %, 10 и более 100 %
    f = R.disabled_org_kpn_reduction
    assert f(1_000_000, 10, 0.95) == 1_000_000
    assert f(1_000_000, 5, 0.95) == 500_000
    assert f(1_000_000, 2, 0.95) == 0


def test_dokr_count_reading():
    # НК ст. 331 п. 3: «численности работников, являющихся лицами с инвалидностью, в течение отчетного налогового периода»; Р3.9-331-1.
    # Полгода 8, полгода 12 работников, исчисленный КПН 1 000 000:
    # А (среднегодовая): (6 x 8 + 6 x 12) / 12 = 10: 100 %, 1 000 000; Б (наименьшая): 8: 50 %, 500 000; В (на конец периода): 12: 1 000 000.
    f = R.disabled_org_kpn_reduction
    months = [8] * 6 + [12] * 6
    assert f(1_000_000, 10, 0.95, disabled_counts=months) == 1_000_000
    assert f(1_000_000, 10, 0.95, disabled_counts=months, count_reading='B') == 500_000
    assert f(1_000_000, 10, 0.95, disabled_counts=months, count_reading='C') == 1_000_000
    with pytest.raises(ValueError):
        f(1_000_000, 10, 0.95, disabled_counts=months, count_reading='D')
    with pytest.raises(ValueError):
        f(1_000_000, 10, 0.95, disabled_counts=[])


# --- securities_gain_reduction (НК ст. 337 п. 2 пп. 5)-10), ч. 2-3) ---

def test_sgr_kept():
    # совпало: пп. 5) прирост по бумаге из официального списка биржи РК на открытых торгах: весь прирост; ч. 3: ГЦБ Минфина 50 %
    f = R.securities_gain_reduction
    assert f(1_000_000, 'listed', 0.0, False, 0.0, True, None, True, 2026) == 1_000_000
    assert f(1_000_000, 'listed', gov_emission='mof') == 500_000
    assert f(1_000_000, 'listed', gov_emission='other') == 0
    assert f(1_000_000, 'shares', 4.0) == 1_000_000 and f(1_000_000, 'shares', 2.0) == 0


def test_sgr_gov_emission_typo():
    # расхождение: значение вне (None, 'mof', 'other') не должно молча считаться негосударственной бумагой
    with pytest.raises(ValueError):
        R.securities_gain_reduction(1_000_000, 'listed', 0.0, False, 0.0, True, 'minfin', True, 2026)


def test_sgr_listed_conditions():
    # НК ст. 337 п. 2 пп. 5): «методом открытых торгов на фондовой бирже, функционирующей на территории Республики Казахстан, ценных бумаг,
    # находящихся на день реализации в официальных списках данной фондовой биржи»
    f = R.securities_gain_reduction
    assert f(1_000_000, 'listed', listed_on_sale_day=False) == 0
    assert f(1_000_000, 'listed', rk_exchange=False) == 0


def test_sgr_reorganization_hold():
    # НК ст. 337 п. 2 пп. 7) ч. 2: срок владения «определяется совокупно с учетом сроков владения ... прежними собственниками, если такие акции ...
    # получены налогоплательщиком в результате реорганизации прежних собственников»: 2 + 2 = 4 года > 3: весь прирост 1 000 000
    f = R.securities_gain_reduction
    assert f(1_000_000, 'shares', 2.0, prior_owner_hold_years=2.0) == 1_000_000
    assert f(1_000_000, 'shares', 2.0, prior_owner_hold_years=0.5) == 0


def test_sgr_water_only_subsoil():
    # НК ст. 337 п. 2 пп. 7), 8): «недропользователем не признается недропользователь, являющийся таковым исключительно из-за обладания правом на
    # добычу подземных вод и (или) общераспространенных полезных ископаемых для собственных нужд»
    f = R.securities_gain_reduction
    assert f(1_000_000, 'shares', 4.0, True) == 0
    assert f(1_000_000, 'shares', 4.0, True, issuer_water_only=True) == 1_000_000
    assert f(1_000_000, 'debt', 4.0, True, issuer_water_only=True) == 1_000_000


def test_sgr_debt_preferential_seller():
    # НК ст. 337 п. 2 пп. 8): «за исключением ... доходов лица, являющегося резидентом государства с льготным налогообложением»
    f = R.securities_gain_reduction
    assert f(1_000_000, 'debt', 4.0) == 1_000_000
    assert f(1_000_000, 'debt', 4.0, seller_preferential_resident=True) == 0


def test_sgr_holding_and_hub_kinds():
    # НК ст. 337 п. 2 пп. 9) (до 01.01.2031) прирост по бумагам национального управляющего холдинга, пп. 10) (до 01.01.2029) акции и доли
    # участника «Астана Хаб»: без условия о сроке владения
    f = R.securities_gain_reduction
    assert f(1_000_000, 'holding_securities', 1.0) == 1_000_000
    assert f(1_000_000, 'holding_securities', 1.0, year=2031) == 0
    assert f(1_000_000, 'hub_shares', 1.0) == 1_000_000
    assert f(1_000_000, 'hub_shares', 1.0, year=2029) == 0


# --- exempt_income_reduction (НК ст. 337 п. 2 пп. 9)-15)) ---

def test_eir_kept():
    # совпало: при выполненных условиях доход уменьшает налогооблагаемый доход полностью
    f = R.exempt_income_reduction
    for sub in (9, 10, 11, 12, 14, 15):
        assert f(sub, 1_000_000, 2026) == 1_000_000
    assert f(13, 1_000_000, 2026, 'A') == 1_000_000 and f(13, 1_000_000, 2027, 'A') == 0


def test_eir_reading_typo():
    # расхождение: reading вне ('A', 'B') не должен молча считаться вариантом Б
    with pytest.raises(ValueError):
        R.exempt_income_reduction(13, 1_000_000, 2027, 'C')


@pytest.mark.parametrize('sub,kw', [
    (9, {'issuer_national_holding': False}),         # пп. 9): «ценных бумаг, выпущенных национальным управляющим холдингом»
    (10, {'issuer_hub_participant': False}),         # пп. 10): «акций, выпущенных участниками "Астана Хаб"»
    (11, {'used_as_intended': False}),               # пп. 11): «и использованного по назначению»
    (11, {'via_authorities_for_emergency': False}),  # пп. 11): «через уполномоченные органы ... для предупреждения и ликвидации чрезвычайных ситуаций»
    (12, {'rgp_gov_decision': False}),               # пп. 12): республиканское госпредприятие, «на основании решения Правительства»
    (13, {'stability_org_program': False}),          # пп. 13): организация устойчивости Национального Банка, программа рефинансирования
    (14, {'international_register': False}),         # пп. 14): судно «зарегистрированным в международном судовом реестре»
    (14, {'cargo_or_charter': False}),               # пп. 14): «перевозки груза и (или) ... бербоут-чартера, тайм-чартера»
    (15, {'exclusive_right': False}),                # пп. 15): «при наличии исключительного права»
    (15, {'national_film_rk_screening': False}),     # пп. 15): национальный фильм, прокат и показ в кинозалах на территории РК
])
def test_eir_conditions(sub, kw):
    # НК ст. 337 п. 2: условие подпункта не выполнено: уменьшения нет, 0
    assert R.exempt_income_reduction(sub, 1_000_000, 2026, **kw) == 0


# --- sunset_active (НК ст. 848 п. 1, п. 2 пп. 1), 3), 5); развилка Р-18) ---

def test_sa_kept():
    # совпало: А пп. 13) до 01.01.2027, Б до 01.01.2029; часть третья до 01.01.2031
    f = R.sunset_active
    assert f('sub13', 2026, 'A') and not f('sub13', 2027, 'A')
    assert f('sub13', 2028, 'B') and not f('sub13', 2029, 'B')
    assert f('part3', 2030, 'A') and not f('part3', 2031, 'A')


def test_sa_reading_typo():
    # расхождение: reading вне ('A', 'B') не должен молча давать вариант Б
    with pytest.raises(ValueError):
        R.sunset_active('sub13', 2027, 'C')
    with pytest.raises(ValueError):
        R.sunset_active('part3', 2031, 'Z')


def test_sa_lower_bound():
    # НК ст. 848 п. 1: «Настоящий Кодекс вводится в действие с 1 января 2026 года»; ст. 337 в исключениях пп. 1), 2) нет: в 2025 году нормы нет
    f = R.sunset_active
    assert f('sub13', 2025, 'A') is False and f('sub13', 2025, 'B') is False and f('part3', 2025, 'A') is False
    assert f('sub13', 2026, 'B') is True and f('part3', 2026, 'A') is True


# --- nk/kpn/source.py::source_tax (НК ст. 351, ст. 357 п. 1, ст. 682 п. 1) ---
from nk.kpn import source as S


def test_st_kept():
    # совпало: НК ст. 351 п. 1, ст. 357 п. 1 пп. 2): 15 %; п. 3 пп. 11): вознаграждение банку-резиденту не облагается
    assert S.source_tax('remuneration', 1_000_000, 0, 0.15, 2026, False) == pytest.approx(150_000)
    assert S.source_tax('remuneration', 1_000_000, 11, 0.15, 2026, False) == 0


def test_st_winnings_not_exempt():
    # расхождение: все подпункты ст. 351 п. 3 освобождают вознаграждение; выигрыш облагается 15 %: 150 000
    assert S.source_tax('winnings', 1_000_000, 1, 0.15, 2026, False) == pytest.approx(150_000)


def test_st_payer_and_nonresident():
    # ст. 351 п. 1: «при их выплате юридическим лицом – резидентом ..., юридическим лицом – нерезидентом, осуществляющим деятельность ... через
    # постоянное учреждение»: выплата физическим лицом, ИП, нерезидентом без ПУ: у источника по п. 1 не облагается, 0
    assert S.source_tax('remuneration', 1_000_000, payer_eligible=False) == 0
    # ст. 351 п. 2 пп. 2), ст. 357 п. 1 пп. 3), ст. 682 п. 1 пп. 7): вознаграждение по займу нерезиденту без ПУ 10 %: 100 000
    assert S.source_tax('remuneration', 1_000_000, recipient='nonresident', nonres_category='loan_or_debt_interest') == pytest.approx(100_000)
    with pytest.raises(ValueError):
        S.source_tax('remuneration', 1_000_000, recipient='nonresident')      # категория ст. 682 не задана
    with pytest.raises(ValueError):
        S.source_tax('remuneration', 1_000_000, recipient='nonres')


@pytest.mark.parametrize('ex,kw', [
    (15, {'instrument': 'loan'}),                  # пп. 15): «вознаграждение по долговым ценным бумагам»
    (16, {'npo_excluded_form': True}),             # пп. 16): «за исключением зарегистрированных в форме акционерных обществ, учреждений и потребительских кооперативов»
    (16, {'instrument': 'loan'}),                  # пп. 16): «вознаграждение по депозитам»
    (9, {'listed_on_accrual_date': False}),        # пп. 9): «находящимся на дату начисления такого вознаграждения в официальном списке»
    (11, {'recipient_resident_bank': False}),      # пп. 11): «выплачиваемое банку-резиденту»
    (14, {'recipient_pawnshop': True}),            # пп. 14): «(за исключением ломбардов)»
])
def test_st_exemption_conditions(ex, kw):
    # условие подпункта ст. 351 п. 3 не выполнено: облагается 15 %, 150 000
    assert S.source_tax('remuneration', 1_000_000, ex, 0.15, 2026, False, **kw) == pytest.approx(150_000)


def test_st_exemption_conditions_met():
    assert S.source_tax('remuneration', 1_000_000, 15, instrument='debt_security') == 0
    assert S.source_tax('remuneration', 1_000_000, 16, instrument='deposit') == 0
    with pytest.raises(ValueError):
        S.source_tax('remuneration', 1_000_000, 16, instrument='bond')


# --- nk/kpn/status.py::agri_coop_provisions_apply (НК ст. 16) ---
from nk.kpn import status as ST


def test_acpa_kept():
    # совпало: ст. 16 п. 2 ч. 1: земля есть: True; ни земли, ни пчеловодства: False
    assert ST.agri_coop_provisions_apply(True, False) is True
    assert ST.agri_coop_provisions_apply(False, False) is False
    assert ST.agri_coop_provisions_apply(False, True) is True


def test_acpa_bee_reading():
    # ст. 16 п. 2 ч. 2, развилка Р3.9-6: кооператив без земли только перерабатывает и реализует собственный мёд (без пасеки):
    # А (нужны обе части): False; Б (любая часть): True
    f = ST.agri_coop_provisions_apply
    assert f(False, True, bee_production=False, reading='A') is False
    assert f(False, True, bee_production=False, reading='B') is True
    with pytest.raises(ValueError):
        f(False, True, reading='C')


def test_acpa_excise_activity():
    # ст. 16 п. 1 пп. 1), 3): производство и переработка подакцизной продукции не входят в виды деятельности сельскохозяйственного кооператива:
    # такой кооператив кооперативом не признаётся, положения для кооперативов не применяются
    assert ST.agri_coop_provisions_apply(True, False, art16_p1_activities=False) is False


# --- nk/kpn/status.py::astana_hub_participant (НК ст. 17, ст. 848 п. 2 пп. 3), развилка Р2-3-7) ---

def test_ahp_kept():
    # совпало: ст. 17 п. 1: 950 000 из 1 000 000 = 95 % >= 90 %: участник; с 2029 года ст. 17 не действует
    f = ST.astana_hub_participant
    assert f(True, 1_000_000, 950_000) is True
    assert f(True, 1_000_000, 850_000) is False
    assert f(True, 1_000_000, 950_000, 0.0, True, 2029) is False


def test_ahp_linked_income():
    # ст. 17 п. 1 ч. 2: прочие доходы учитываются, «если они связаны с получением дохода от осуществления приоритетных видов деятельности»:
    # депозит 100 000 не связан: 850 000 / 1 000 000 = 85 % < 90 %: не участник
    f = ST.astana_hub_participant
    assert f(True, 1_000_000, 850_000, 100_000) is True
    assert f(True, 1_000_000, 850_000, 100_000, other_income_linked=False) is False


def test_ahp_legal_entity():
    # ст. 17 п. 1: «К участнику "Астана Хаб" относится юридическое лицо»: ИП не участник
    assert ST.astana_hub_participant(True, 1_000_000, 950_000, legal_entity=False) is False


def test_ahp_art681_reading():
    # Р2-3-7: ст. 681 пп. 13) пометки о сроке не имеет; А: для его целей участник определяется и после 2028 года: True; Б: False
    f = ST.astana_hub_participant
    assert f(True, 1_000_000, 950_000, 0.0, True, 2029, for_art681_13=True, reading_681_13='A') is True
    assert f(True, 1_000_000, 950_000, 0.0, True, 2029, for_art681_13=True, reading_681_13='B') is False
    with pytest.raises(ValueError):
        f(True, 1_000_000, 950_000, for_art681_13=True, reading_681_13='C')


# --- nk/kpn2/cfc_profit.py::single_cfc_profit (НК ст. 333, 334, 335 п. 2, 5, 11) ---
from nk.kpn2 import cfc_profit as C


def test_scp_kept():
    # совпало: ст. 335 п. 2: П = Пдн - У - Уб = 10 000 000 - 0 - 2 000 000 = 8 000 000; П = Пдн x ДПД = 10 000 000 x 0,4 = 4 000 000
    f = C.single_cfc_profit
    assert f(10_000_000, 'reductions_and_losses', 0, 2_000_000) == 8_000_000
    assert f(10_000_000, 'reductions_and_losses', 3_000_000, 0) == 7_000_000
    assert f(10_000_000, 'passive_share', 0, 0, 0.4) == pytest.approx(4_000_000)


def test_scp_passive_share_required():
    # расхождение: ст. 335 п. 2, ст. 332 п. 3 пп. 17): у нельготной КИК ДПД обязательна, None не равно 1
    with pytest.raises(ValueError):
        C.single_cfc_profit(10_000_000, 'passive_share', 0, 0, None)
    assert C.single_cfc_profit(10_000_000, 'passive_share', 0, 0, None, haven_registered=True) == 10_000_000


@pytest.mark.parametrize('kw', [{'loss_in_two_prior_periods': False}, {'loss_not_used_before': False},
                                {'loss_statements_available': False}, {'loss_own_cfc': False}])
def test_scp_loss_conditions(kw):
    # ст. 335 п. 2: Уб «возникшего в двух периодах, последовательно предшествующих отчетному», «уменьшенные убытки в последующих периодах не
    # учитываются», убыток «отраженный в утвержденной ... отчетности, которая должна быть в наличии у резидента», убыток КИК не уменьшает прибыль
    # «другой контролируемой иностранной компании»: П = 10 000 000
    assert C.single_cfc_profit(10_000_000, 'reductions_and_losses', 0, 2_000_000, **kw) == 10_000_000


def test_scp_reductions_documents():
    # ст. 335 п. 5: уменьшение «при наличии подтверждающих документов» (п. 11 пп. 3)-6)): без них П = 10 000 000
    assert C.single_cfc_profit(10_000_000, 'reductions_and_losses', 3_000_000, 0, reductions_documented=False) == 10_000_000


def test_scp_passive_share_documents():
    # ст. 335 п. 11 пп. 7): доля пассивных доходов подтверждается документом; без него вторая формула не применяется
    with pytest.raises(ValueError):
        C.single_cfc_profit(10_000_000, 'passive_share', 0, 0, 0.4, passive_share_documented=False)


def test_scp_reading_335_3():
    # Р3.9-335-3: у резидента есть и льготная КИК: А: вторая формула доступна, 4 000 000; Б: недоступна, ValueError
    f = C.single_cfc_profit
    assert f(10_000_000, 'passive_share', 0, 0, 0.4, resident_has_haven_cfc=True) == pytest.approx(4_000_000)
    with pytest.raises(ValueError):
        f(10_000_000, 'passive_share', 0, 0, 0.4, resident_has_haven_cfc=True, reading_335_3='B')
    with pytest.raises(ValueError):
        f(10_000_000, 'passive_share', 0, 0, 0.4, reading_335_3='C')


def test_scp_exempt_334():
    # ст. 333 пп. 1), ст. 334 п. 1: освобождённая КИК прибыли к обложению не имеет: 0
    f = C.single_cfc_profit
    assert f(10_000_000, 'reductions_and_losses', 0, 0, exempt_334=True) == 0
    # ст. 334 п. 1 пп. 5): доля пассивных доходов 0,1 < 20 % у нельготной КИК: освобождена, 0 (было 500 000)
    assert f(5_000_000, 'passive_share', 0, 0, 0.1) == 0
    # ст. 334 п. 2 пп. 4): без документов освобождение не применяется: 5 000 000 x 0,1 = 500 000
    assert f(5_000_000, 'passive_share', 0, 0, 0.1, exemption_documents=False) == pytest.approx(500_000)
    # предел «менее 20 процентов»: при 0,2 освобождения нет: 5 000 000 x 0,2 = 1 000 000
    assert f(5_000_000, 'passive_share', 0, 0, 0.2) == pytest.approx(1_000_000)


# --- nk/kpn2/cfc_profit.py::total_cfc_profit (НК ст. 334, ст. 335 п. 2, 8) ---

def test_tcp_kept():
    # совпало: П = 10 000 000 x 1 = 10 000 000; П = 1000 x 0,5 + 500 x 0,25 = 625
    assert C.total_cfc_profit([10_000_000], [1.0]) == 10_000_000
    assert C.total_cfc_profit([1000, 500], [0.5, 0.25]) == 625
    assert C.total_cfc_profit([10_000_000], [1.0], [True]) == 0


def test_tcp_losses_not_negative():
    # расхождение: ст. 335 п. 2: Пi «положительная величина финансовой прибыли»; убыток КИК не уменьшает прибыль другой КИК (ч. 4 пп. 2)) и
    # налогооблагаемый доход резидента (пп. 3)); убытки льготной КИК резидент не использует
    f = C.total_cfc_profit
    assert f([-4_000_000], [1.0]) == 0
    assert f([-4_000_000], [0.5]) == 0
    assert f([10_000_000, -4_000_000], [1.0, 1.0]) == 10_000_000
    assert f([-4_000_000, -1_000_000], [1.0, 0.5]) == 0
    assert f([10_000_000, -3_000_000], [1.0, 1.0], None, None, [False, True]) == 10_000_000


def test_tcp_control_reading():
    # Р3.9-335-2 (ст. 335 п. 8): доля участия 10 %, контроль по соглашению: А: Д = 0,1, П = 10 000 000; Б: Д = 1, П = 100 000 000
    f = C.total_cfc_profit
    assert f([100_000_000], [0.1], control_flags=[True]) == pytest.approx(10_000_000)
    assert f([100_000_000], [0.1], control_flags=[True], reading_335_2='B') == pytest.approx(100_000_000)
    with pytest.raises(ValueError):
        f([100_000_000], [0.1], reading_335_2='C')


def test_tcp_exemption_grounds():
    f = C.total_cfc_profit
    # ст. 334 п. 1 пп. 3), 4): эффективная ставка «20 и более процентов»: 20 % освобождает (0), 19 % нет (10 000 000)
    for g in (3, 4):
        assert f([10_000_000], [1.0], exemption_grounds=[g], effective_rates=[0.20]) == 0
        assert f([10_000_000], [1.0], exemption_grounds=[g], effective_rates=[0.19]) == 10_000_000
    # пп. 5): доля пассивных доходов «менее 20 процентов»: 19 % освобождает, 20 % нет
    assert f([10_000_000], [1.0], exemption_grounds=[5], passive_shares_334=[0.19]) == 0
    assert f([10_000_000], [1.0], exemption_grounds=[5], passive_shares_334=[0.20]) == 10_000_000
    # пп. 5) «за исключением зарегистрированных в государствах с льготным налогообложением»: льготная КИК с долей 10 % не освобождена,
    # освобождённая по пп. 1) (через другого резидента): 0
    assert f([10_000_000], [1.0], [True], None, [True], exemption_grounds=[5], passive_shares_334=[0.10]) == 10_000_000
    assert f([10_000_000], [1.0], [True], None, [True], exemption_grounds=[1]) == 0
    with pytest.raises(ValueError):
        f([10_000_000], [1.0], exemption_grounds=[7])


@pytest.mark.parametrize('g', [1, 2, 3, 4, 5, None])
def test_tcp_exemption_documents(g):
    # ст. 334 п. 2 пп. 1)-4): без документов освобождение по п. 1 не применяется: 10 000 000
    kw = {'exemption_grounds': [g], 'effective_rates': [0.25], 'passive_shares_334': [0.1]} if g else {}
    assert C.total_cfc_profit([10_000_000], [1.0], [True], exemption_documents=[False], **kw) == 10_000_000
    assert C.total_cfc_profit([10_000_000], [1.0], [True], exemption_documents=[True], **kw) == 0
