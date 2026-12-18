"""Правки ядра, пачка p31: nk/prefs/invest.py, nk/prefs/sez.py (запись: docs/v5/yadro/p31.md)."""
import datetime as dt

import pytest

from nk.prefs import invest as I
from nk.prefs import sez as S


# --- solid_term: НК ст. 745 п. 2-4 «заканчивается не позднее» - предел, соглашение может дать срок короче ---
def test_solid_term_preserved():
    # ст. 745 п. 2: с 1 января 2026 до конца 10 последовательных лет с 1 января 2027: 2036
    assert I.solid_term('kpn', 2026, 4) == (2026, 2036)
    assert I.solid_term('land', 2026, 4) == (2026, 4, 2036)
    assert I.solid_term('property', 2026, 4, 2027, 9) == (2027, 9, 2035)     # п. 4: 2027 + 8


def test_solid_term_agreement_shorter():
    # соглашение 2026 года устанавливает срок до 2030 года: (2026, 2030); предел 2036 не превышается
    assert I.solid_term('kpn', 2026, 4, agreement_end_year=2030) == (2026, 2030)
    assert I.solid_term('land', 2026, 4, agreement_end_year=2030) == (2026, 4, 2030)
    assert I.solid_term('property', 2026, 4, 2027, agreement_end_year=2030) == (2027, 2030)
    assert I.solid_term('kpn', 2026, 4, agreement_end_year=2040) == (2026, 2036)   # больше предела: предел


# --- stable_rate: НК ст. 736 п. 1, 2, 3-5, 8, 9 ---
def test_stable_rate_preserved():
    # п. 8: ставка увеличена 1,5 -> 2,0: на дату заключения 1,5; снижение 2,0 -> 1,0: вариант А текущая 1,0, Б 2,0 (Р2-4-3)
    assert I.stable_rate(1.5, 2.0, False) == 1.5
    assert I.stable_rate(2.0, 1.0) == 1.0 and I.stable_rate(2.0, 1.0, True) == 2.0


def test_stable_rate_kpn_any_change():
    # п. 8 «либо изменение размера уменьшения при исчислении КПН»: уменьшение 100 % снижено законом до 50 %: 100 при обоих вариантах
    assert I.stable_rate(100, 50, False, kind='kpn_reduction') == 100
    assert I.stable_rate(100, 50, True, kind='kpn_reduction') == 100
    assert I.stable_rate(100, 50, False) == 50                       # ставка (вариант А): прежнее поведение
    with pytest.raises(ValueError):
        I.stable_rate(100, 50, kind='kpn')


def test_stable_rate_no_guarantee():
    # без стабильности действует ставка 2,0 на текущую дату
    assert I.stable_rate(1.5, 2.0, False, holder=False) == 2.0            # п. 1, п. 2 «при соблюдении условий п. 1»
    assert I.stable_rate(1.5, 2.0, False, in_pref_term=False) == 2.0      # п. 2 пп. 4), п. 3-5: вне срока преференций
    assert I.stable_rate(100, 50, False, kind='kpn_reduction', in_pref_term=False) == 50   # п. 4: вне срока КПН
    assert I.stable_rate(0.0, 2.0, False, leased_out=True) == 2.0         # п. 2 ч. 2: объект в аренде
    assert I.stable_rate(1.5, 2.0, False, early_terminated=True) == 2.0   # п. 9: аннулирование гарантии


# --- regime_year: НК ст. 737 п. 1-5, ст. 837 п. 1 ---
def test_regime_year_preserved():
    # п. 2: соглашение 2026 года, 2030 год в десяти годах (2026-2035): режим 2026; 2036 вне срока; п. 3: НДС по режиму года обязательства
    assert I.regime_year('kpn', 2026, 2030, False, None, 0.0) == 2026
    assert I.regime_year('kpn', 2026, 2035) == 2026 and I.regime_year('kpn', 2026, 2036) == 2036
    assert I.regime_year('vat', 2026, 2030, False, None, 0.0) == 2030
    assert I.regime_year('kpn', 2026, 2028, True, 2029, 0.5) == 2028          # п. 4 ч. 1: аннулирование с даты заключения
    assert I.regime_year('property', 2026, 2036, early_terminated=True, financed_share=0.95) == 2036


def test_regime_year_before_signing():
    # п. 2 «начиная с 1 января года, в котором заключено»: соглашение 2028 года, 2027 год: режим 2027 (было 2028)
    assert I.regime_year('kpn', 2028, 2027, False, None, 0.0) == 2027
    assert I.regime_year('kpn', 2028, 2030, False, None, 0.0) == 2028


def test_regime_year_bad_tax():
    # п. 3: опечатка в коде налога ('nds' вместо 'vat') не должна молча ставить НДС под гарантию
    with pytest.raises(ValueError):
        I.regime_year('nds', 2026, 2030, False, None, 0.0)
    with pytest.raises(ValueError):
        I.regime_year('kpn', 2026, 2030, contract_kind='contract')


def test_regime_year_report_deadline():
    # п. 4 ч. 2: расторжение 08.02.2029, +30 календарных дней = 10.03.2029 (суббота) -> понедельник 12.03.2029 (ст. 64 п. 2 ч. 2)
    assert I.regime_year('kpn', 2026, 2028, True, None, 0.5, termination_date=dt.date(2029, 2, 8),
                         with_report_deadline=True) == (2028, dt.date(2029, 3, 12))
    # 15.03.2029 + 30 = 14.04.2029 (суббота) -> 16.04.2029
    assert I.regime_year('kpn', 2026, 2028, True, 2029, 0.5, termination_date=dt.date(2029, 3, 15),
                         with_report_deadline=True)[1] == dt.date(2029, 4, 16)
    with pytest.raises(ValueError):
        I.regime_year('kpn', 2026, 2028, with_report_deadline=True)


def test_regime_year_abolished_tax():
    # п. 5: плата за негативное воздействие отменена в 2028, соглашение 2026: в 2030 уплата по режиму 2026
    assert I.regime_year('environment_fee', 2026, 2030, False, None, 0.0) == 2030
    assert I.regime_year('environment_fee', 2026, 2030, False, None, 0.0, abolished_after_signing=True) == 2026
    assert I.regime_year('environment_fee', 2026, 2040, abolished_after_signing=True) == 2040                         # А: в пределах 10 лет
    assert I.regime_year('environment_fee', 2026, 2040, abolished_after_signing=True, abolished_reading='B') == 2026  # Б: без предела


def test_regime_year_not_holder():
    # п. 1 пп. 1)-5): лицо без соглашения, не товаропроизводитель, малый бизнес, подакцизное, спецрежим: гарантии нет, режим 2030
    assert I.regime_year('kpn', 2026, 2030, False, None, 0.0, holder=False) == 2030


def test_regime_year_invest_contract_837():
    # ст. 837 п. 1 пп. 1): контракт 2015 года на 25 лет (до 2040): в 2030 режим 2015 (по десяти годам было бы 2030)
    assert I.regime_year('kpn', 2015, 2030, False, None, 0.0, contract_kind='invest_contract', contract_end_year=2040) == 2015
    # пп. 2): контракт 2019 года на 20 лет (до 2039): в 2030 режим 2019
    assert I.regime_year('kpn', 2019, 2030, False, None, 0.0, contract_kind='invest_contract', contract_end_year=2039) == 2019
    assert I.regime_year('kpn', 2019, 2040, contract_kind='invest_contract', contract_end_year=2039) == 2040
    with pytest.raises(ValueError):
        I.regime_year('kpn', 2019, 2030, contract_kind='invest_contract')


# --- solid_payable: НК ст. 744 п. 1, 2, ст. 745 п. 1, 3, 4, ст. 584 п. 2 ---
def test_solid_payable_preserved():
    # ст. 745 п. 3: соглашение в апреле 2026, земельный налог 1 200 000: к уплате январь-март 1 200 000 * 3 / 12 = 300 000
    assert I.solid_payable(1_200_000, 0, 2026, 2026, 4)['land_tax'] == pytest.approx(300_000)
    # п. 4: актив учтён в сентябре 2027 (после соглашения): 800 000 * 8 / 12 = 533 333,33 к уплате
    assert I.solid_payable(0, 800_000, 2027, 2026, 4, 2027, 9)['property_tax'] == pytest.approx(533_333.33, abs=0.01)
    assert I.solid_payable(1_200_000, 800_000, 2028, 2026, 4, 2027, 9, False, 'A') == {'land_tax': 0.0, 'property_tax': 0.0}


def test_solid_payable_asset_before_agreement():
    # ст. 745 п. 4 и ст. 744 п. 1 пп. 1): актив учтён в январе 2026, соглашение в апреле 2026: льгота с апреля, к уплате 800 000 * 3 / 12 = 200 000 (было 0)
    assert I.solid_payable(1_200_000, 800_000, 2026, 2026, 4, 2026, 1, False, 'A')['property_tax'] == pytest.approx(200_000)
    # актив учтён в 2024, соглашение в апреле 2026, 2025 год: соглашения ещё нет, 800 000 (было 0)
    assert I.solid_payable(1_200_000, 800_000, 2025, 2026, 4, 2024, 1, False, 'A')['property_tax'] == 800_000


def test_solid_payable_no_prefs():
    full = {'land_tax': 1_200_000, 'property_tax': 800_000}
    a = (1_200_000, 800_000, 2028, 2026, 4, 2027, 9, False, 'A')
    assert I.solid_payable(*a, agreement_provides_prefs=False) == full          # ст. 745 п. 1 «может предусматривать», ст. 744 п. 1 пп. 1)
    assert I.solid_payable(*a, excisable_producer=True) == full                 # ст. 744 п. 1 пп. 2)
    assert I.solid_payable(*a, special_regime=True) == full                     # ст. 744 п. 1 пп. 3)
    assert I.solid_payable(*a, land_used_for_agreement=False) == {'land_tax': 1_200_000, 'property_tax': 0.0}     # ст. 745 п. 1 пп. 2)
    assert I.solid_payable(*a, property_used_for_agreement=False) == {'land_tax': 0.0, 'property_tax': 800_000}   # ст. 745 п. 1 пп. 3)


def test_solid_payable_early_termination():
    a = (1_200_000, 800_000, 2028, 2026, 4, 2027, 9, False, 'A')
    # ст. 744 п. 2 ч. 1: прекращение в 2030 году, финансирование 50 %: аннулирование с даты заключения, за 2028 год налоги в полной сумме
    assert I.solid_payable(*a, early_terminated=True, termination_year=2030, financed_share=0.5) == {'land_tax': 1_200_000, 'property_tax': 800_000}
    # ч. 3 (вариант А Р2-4-2а): финансирование 90 %: с 1 января 2030 года, 2028 год сохраняет льготу
    assert I.solid_payable(*a, early_terminated=True, termination_year=2030, financed_share=0.9) == {'land_tax': 0.0, 'property_tax': 0.0}
    with pytest.raises(ValueError):
        I.solid_payable(*a, early_terminated=True)


def test_solid_payable_partial_land_ownership():
    # ст. 584 п. 2: владение весь 2026 год, налог 700 000, соглашение в апреле: к уплате январь-март 700 000 * 3 / 12 = 175 000
    assert I.solid_payable(700_000, 0, 2026, 2026, 4, None, 1, False, 'A')['land_tax'] == pytest.approx(175_000)
    # участок получен в июне 2026, налог 700 000 исчислен за июнь-декабрь, весь в сроке п. 3 (с апреля): к уплате 0 (было 175 000)
    assert I.solid_payable(700_000, 0, 2026, 2026, 4, None, 1, False, 'A', land_owned_from_month=6)['land_tax'] == 0
    # участок получен в феврале, налог 1 100 000 за февраль-декабрь (11 месяцев): в сроке апрель-декабрь 9: к уплате 1 100 000 * 2 / 11 = 200 000
    assert I.solid_payable(1_100_000, 0, 2026, 2026, 4, land_owned_from_month=2)['land_tax'] == pytest.approx(200_000)


# --- sez.ip_reduction: НК ст. 734 п. 2, 3, ст. 735 п. 5 ---
def test_ip_reduction_preserved():
    # ст. 735 п. 5: ИП в СЭЗ на границе ЕАЭС: ИПН по приоритетным видам 1 000 000 уменьшается на 100 %
    assert S.ip_reduction(1_000_000, 0, True, True, True, 0, True)['reduction'] == 1_000_000
    assert S.ip_reduction(100, 50, False) == {'reduction': 0.0, 'to_pay': 150}


def test_ip_reduction_not_participant():
    a = (1_000_000, 0, True, True, True, 0, True)
    assert S.ip_reduction(*a, subsoil_user=True)['reduction'] == 0       # ст. 734 п. 3 пп. 1): недропользователь
    assert S.ip_reduction(*a, foreign_person=True)['reduction'] == 0     # ст. 734 п. 3 ч. 2: иностранное физическое лицо
    assert S.ip_reduction(*a, has_branches=True)['reduction'] == 0       # ст. 734 п. 2 пп. 3): обособленное подразделение
    assert S.ip_reduction(*a, registered_in_sez_tax_office=False)['to_pay'] == 1_000_000   # п. 2 пп. 2)
    assert S.ip_reduction(*a, priority_activity=False)['reduction'] == 0  # п. 2 пп. 4)


# --- sez.kpn_reduction: НК ст. 735 п. 4, 6, 10, ст. 345 п. 1, 3, 4 ---
def test_kpn_reduction_preserved():
    # ст. 735 п. 4, п. 7: приоритетные 1 000 000, иные 500 000, ставка 20 %: исчислено 300 000, уменьшение 200 000, к уплате 100 000
    assert S.kpn_reduction(1_000_000, 500_000) == {'assessed': 300_000, 'reduction': 200_000, 'to_pay': 100_000}


def test_kpn_reduction_term_p10():
    d24 = dt.date(2024, 3, 1)
    # категория А, договор 01.03.2024, 7 лет (до 28.02.2031): 2030 весь год в сроке, 2032 вне срока, 2031: январь-февраль, 200 000 * 2 / 12
    assert S.kpn_reduction(1_000_000, 500_000, category='A', contract_date=d24, year=2030)['reduction'] == 200_000
    assert S.kpn_reduction(1_000_000, 500_000, category='A', contract_date=d24, year=2032)['reduction'] == 0
    assert S.kpn_reduction(1_000_000, 500_000, category='A', contract_date=d24, year=2031)['reduction'] == pytest.approx(200_000 * 2 / 12)
    # категория В, 15 лет: 2040 вне срока; категория С, 25 лет: 2050 вне срока (до 28.02.2049)
    assert S.kpn_reduction(1_000_000, 500_000, category='B', contract_date=d24, year=2040)['reduction'] == 0
    assert S.kpn_reduction(1_000_000, 500_000, category='C', contract_date=d24, year=2050)['reduction'] == 0
    # договор 01.03.2023 (до 01.01.2024): сроки категорий не применяются, 2032 год: 200 000
    assert S.kpn_reduction(1_000_000, 500_000, category='A', contract_date=dt.date(2023, 3, 1), year=2032)['reduction'] == 200_000
    # Р2-4-1: договор 01.01.2024, 2032 год: А срок 7 лет применяется -> 0; Б договор не «после 1 января» -> 200 000
    assert S.kpn_reduction(1_000_000, 500_000, category='A', contract_date=dt.date(2024, 1, 1), year=2032)['reduction'] == 0
    assert S.kpn_reduction(1_000_000, 500_000, category='A', contract_date=dt.date(2024, 1, 1), year=2032,
                           p10_boundary_reading='B')['reduction'] == 200_000
    with pytest.raises(ValueError):
        S.kpn_reduction(1_000_000, 0, category='D', contract_date=d24, year=2030)
    with pytest.raises(ValueError):
        S.kpn_reduction(1_000_000, 0, category='A')


def test_kpn_reduction_separate_accounting_p6():
    assert S.kpn_reduction(1_000_000, 500_000, separate_accounting=False)['reduction'] == 0


def test_kpn_reduction_art345():
    # ст. 345 п. 1: удержано у источника 15 % с вознаграждения 100 000 = 15 000: исчислено 300 000 - 15 000 = 285 000
    assert S.kpn_reduction(1_000_000, 500_000, withheld_at_source=15_000)['assessed'] == 285_000
    # ст. 345 п. 1, 3: КПН с облагаемого дохода КИК 200 000 x 20 % = 40 000 не уменьшается: к уплате 100 000 + 40 000 = 140 000
    assert S.kpn_reduction(1_000_000, 500_000, cfc_kpn=40_000)['to_pay'] == 140_000
    # ст. 345 п. 4: перенос превышения удержанного 30 000: к уплате 100 000 - 30 000 = 70 000
    assert S.kpn_reduction(1_000_000, 500_000, withheld_carryforward=30_000)['to_pay'] == 70_000
    # зачёт ст. 346: 10 000: исчислено 290 000
    assert S.kpn_reduction(1_000_000, 500_000, foreign_tax_credit=10_000)['assessed'] == 290_000
