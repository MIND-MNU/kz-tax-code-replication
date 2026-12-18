"""Правки ядра, пачка p17: nk/kpn/core.py, nk/kpn/deduct_interest.py, nk/kpn/deductions.py (карточки перепроверки, строки
«расхождение» и «не закодировано»). Ожидаемые значения посчитаны по норме, формула в комментарии."""
import pytest

from nk.kpn.core import rate


# --- nk/kpn/core.py::rate (карточка docs/v5/pereprogon/2/nk.kpn.core__rate.csv) ---

def test_rate_sohranenie():
    assert rate('agri', 2026) == 0.03          # НК ст. 357 п. 2 пп. 1)
    assert rate('agri_coop', 2026) == 0.06     # пп. 2)
    assert rate('social', 2026) == 0.05        # пп. 3), 2026
    assert rate('social', 2027) == 0.10        # пп. 3), с 2027
    assert rate('bank', 2026) == 0.25          # пп. 4)
    assert rate('other', 2026) == 0.20         # пп. 5)


def test_rate_agri_ne_sobstvennaya_produkciya():
    # НК ст. 357 п. 2 пп. 1): переработка продукции «собственного производства» юрлицом-производителем; покупная продукция, перекупщик: пп. 5) 20%
    assert rate('agri', 2026, agri_own_production=False) == 0.20


def test_rate_coop_pp1():
    # НК ст. 357 п. 2 пп. 2): «кроме соответствующих подпункту 1)»: кооператив-производитель 3%
    assert rate('agri_coop', 2026, coop_meets_pp1=True) == 0.03


def test_rate_npo_330():
    # НК ст. 357 п. 2 пп. 3) «кроме применяющих статью 330»: НКО по пп. 5) 20%
    assert rate('social', 2026, npo_art330=True) == 0.20


def test_rate_social_reading_a():
    # Р3.2-11 вариант А: доля 95%: 0,95 x 5% + 0,05 x 20% = 5,75%
    assert rate('social', 2026, social_reading='A', social_share=0.95) == pytest.approx(0.0575)
    assert rate('social', 2026, social_reading='B', social_share=0.95) == 0.05
    with pytest.raises(ValueError):
        rate('social', 2026, social_reading='a')


def test_rate_bank():
    # НК ст. 357 п. 2 пп. 4): БВУ, кроме кредитования субъектов предпринимательства; иначе пп. 5) 20%
    assert rate('bank', 2026, bank_sme_lending=True) == 0.20
    assert rate('bank', 2026, bank_second_tier=False) == 0.20
    assert rate('casino', 2026, bank_sme_lending=True) == 0.25


def test_rate_neizvestnyj_vid():
    with pytest.raises(KeyError):
        rate('agro', 2026)


# --- nk/kpn/core.py::kpn_year (карточка docs/v5/pereprogon/3/nk.kpn.core__kpn_year.csv) ---
from nk.kpn.core import kpn_year, LossBook  # noqa: E402


def _k(cgd=10_000_000, red=0.0, book=None, activity='other', credits=0.0, withheld=0.0, **kw):
    return kpn_year(cgd, 0.0, red, book if book is not None else LossBook(), 2026, activity, credits, withheld, True, False, **kw)


def test_kpn_year_sohranenie():
    assert _k().kpn == 2_000_000                                            # 10 000 000 x 20% (ст. 357 п. 2 пп. 5))
    assert _k(book=LossBook({2025: 3_000_000.0}), cgd=5_000_000).taxable == 2_000_000   # ст. 339 п. 1
    assert _k(activity='social').kpn == 500_000                             # пп. 3), вариант Б
    assert _k(activity='bank').kpn == 2_500_000                             # пп. 4)
    r = _k(withheld=2_500_000.0)
    assert (r.kpn, r.carry) == (0.0, 500_000)                               # ст. 345 п. 4
    assert _k(red=300_000.0).taxable == 9_700_000


def test_kpn_year_ubytki_vidy():
    b = LossBook({2025: 3_000_000.0})
    assert _k(cgd=5_000_000, book=b, loss_carry_forward=False).taxable == 5_000_000      # ст. 339 п. 2
    b = LossBook({2025: 3_000_000.0})
    assert _k(cgd=5_000_000, book=b, book_from_merger=True).taxable == 5_000_000         # ст. 344 п. 2
    b = LossBook({2025: 3_000_000.0})
    assert _k(cgd=5_000_000, book=b, book_from_merger=True, merger_by_government_decision=True).taxable == 2_000_000   # п. 3
    # ст. 341 п. 6, ст. 342 п. 2: убыток по ценным бумагам или ПФИ 3 000 000, дохода того же вида нет: 5 000 000; доход вида 1 000 000: 4 000 000
    assert _k(cgd=5_000_000, restricted_losses=[(LossBook({2025: 3_000_000.0}), 0.0)]).taxable == 5_000_000
    assert _k(cgd=5_000_000, restricted_losses=[(LossBook({2025: 3_000_000.0}), 1_000_000.0)]).taxable == 4_000_000
    b = LossBook()
    _k(cgd=-1_000_000, book=b, loss_carry_forward=False)
    assert b.losses == {}


def test_kpn_year_dva_vida():
    # ст. 345 п. 1, 2: 5 000 000 x 3% + 5 000 000 x 20% = 150 000 + 1 000 000 = 1 150 000
    assert _k(taxable_by_activity={'agri': 5_000_000, 'other': 5_000_000}).kpn == pytest.approx(1_150_000)


def test_kpn_year_dokumenty_uderzhaniya():
    # ст. 345 п. 1: без документов удержанное 500 000 не вычитается: 2 000 000; с документами 1 500 000
    assert _k(withheld=500_000.0, withheld_documented=False).kpn == 2_000_000
    assert _k(withheld=500_000.0).kpn == 1_500_000


def test_kpn_year_kik():
    # ст. 345 п. 1, 3, ст. 357 п. 1 пп. 5): 2 000 000 + 1 000 000 x 20% = 2 200 000
    assert _k(cfc_taxable=1_000_000.0).kpn == pytest.approx(2_200_000)


def test_kpn_year_social():
    assert _k(activity='social', npo_art330=True).kpn == 0.0                 # ст. 330: 100% уменьшение
    # ст. 15 п. 1: доход видов п. 2 85% СГД (< 90%): 20%, 2 000 000
    assert _k(activity='social', social_gross=8_500_000.0).kpn == pytest.approx(2_000_000)
    # Р3.2-11 А: 9 000 000 x 5% + 1 000 000 x 20% = 650 000
    assert _k(activity='social', social_reading='A', social_part=9_000_000.0).kpn == pytest.approx(650_000)


def test_kpn_year_bank_kreditovanie():
    # ст. 357 п. 2 пп. 4): всё от кредитования бизнеса: 10 000 000 x 20% = 2 000 000; половина: 5 млн x 25% + 5 млн x 20% = 2 250 000
    assert _k(activity='bank', bank_sme_lending_part=10_000_000.0).kpn == pytest.approx(2_000_000)
    assert _k(activity='bank', bank_sme_lending_part=5_000_000.0).kpn == pytest.approx(2_250_000)


def test_kpn_year_chistyj_dohod():
    # ст. 689 п. 1: (10 000 000 - 2 000 000) x 15% = 1 200 000 отдельно от КПН ст. 345 п. 1
    r = _k(nonresident_pe=True)
    assert (r.kpn, r.kpn_net_income) == (2_000_000, pytest.approx(1_200_000))


def test_kpn_year_umenshenie_337():
    assert _k(reductions_337=[('charity', {'actual': 1_000_000.0})]).taxable == pytest.approx(9_600_000)     # пп. 2): 4%
    assert _k(reductions_337=[('charity', {'actual': 400_000.0, 'monitored': True})]).taxable == pytest.approx(9_700_000)   # пп. 1): 3%
    assert _k(reductions_337=[('lease', {'lease_remuneration': 12_000_000.0})]).taxable == pytest.approx(5_000_000)      # п. 2 пп. 1)
    # пп. 4): 120 x 4 325 = 519 000
    assert _k(reductions_337=[('training_disabled', {'costs_per_worker': 1_000_000.0})]).taxable == pytest.approx(9_481_000)
    kw5 = {'costs': 500_000.0, 'employed_within_3_months': True, 'kept_years': 3.0}
    assert _k(reductions_337=[('training_nonemployee', dict(kw5, contract=False))]).taxable == 10_000_000   # пп. 5): без договора
    assert _k(reductions_337=[('training_nonemployee', dict(kw5, contract=True))]).taxable == 9_500_000
    assert _k(reductions_337=[('rnd', {'deducted_rnd_269': 1_000_000.0, 'in_rk': True})]).taxable == 8_000_000   # пп. 6): 200%
    assert _k(reductions_337=[('rnd', {'deducted_rnd_269': 1_000_000.0, 'in_rk': False})]).taxable == 10_000_000
    e = {'amount': 1_000_000.0, 'recipient_is_target_capital_fund': True, 'documents': True}
    assert _k(reductions_337=[('endowment', dict(e, irrevocable=False))]).taxable == 10_000_000   # пп. 7)
    assert _k(reductions_337=[('endowment', dict(e, irrevocable=True))]).taxable == 9_000_000
    with pytest.raises(ValueError):
        _k(reductions_337=[('blago', {})])


def test_kpn_year_zachet_r3_7_1():
    r = kpn_year(1000, 1000, 0.0, LossBook(), 2026, 'other', 20.0, 0.0, True, False)
    assert (r.kpn, r.credit_unused) == (0.0, 20.0)          # вариант А
    r = kpn_year(1000, 1000, 0.0, LossBook(), 2026, 'other', 20.0, 0.0, True, False, credit_reading='B')
    assert (r.kpn, r.credit_unused) == (-20.0, 0.0)         # вариант Б
    with pytest.raises(ValueError):
        kpn_year(1000, 1000, 0.0, LossBook(), credit_reading='b')


def test_kpn_year_coop_r3_9_6():
    # Р3.9-6: кооператив без земли, только переработка собственного мёда: А 20% (2 000 000), Б 6% (600 000).
    # было: без параметра 2 000 000 (умолчание 'A'); стало 600 000 (умолчание 'B' (решение владельца 10.12.2026, задание I9: общим вариант Б)), вариант А явно
    assert kpn_year(10_000_000, 0.0, 0.0, LossBook(), 2026, 'agri_coop', 0.0, 0.0, False, False, coop_bee_processing_only=True,
                    coop_reading='A').kpn == 2_000_000
    assert kpn_year(10_000_000, 0.0, 0.0, LossBook(), 2026, 'agri_coop', 0.0, 0.0, False, False, coop_bee_processing_only=True).kpn == pytest.approx(600_000)
    assert kpn_year(10_000_000, 0.0, 0.0, LossBook(), 2026, 'agri_coop', 0.0, 0.0, False, False, coop_bee_processing_only=True,
                    coop_reading='B').kpn == pytest.approx(600_000)


def test_kpn_year_srok_perenosa():
    # ст. 345 п. 4, ст. 65 п. 2, 3: перенос 500 000 за 2026 год доступен по 2029 год (3 года), крупному по 2031 (5 лет)
    assert _k(withheld=2_500_000.0).carry_until == 2029
    assert _k(withheld=2_500_000.0, limitation_5y=True).carry_until == 2031
    assert _k().carry_until is None


# --- nk/kpn/deduct_interest.py::related_nonresident_services_deduction (карточка 3/nk.kpn.deduct_interest__related_nonresident_services_deduction.csv) ---
from datetime import date  # noqa: E402
from nk.kpn.deduct_interest import related_nonresident_services_deduction as rns, doubtful_claim_start as dcs  # noqa: E402


def test_rns_sohranenie():
    assert rns(10_000_000, 100_000_000) == 3_000_000      # НК ст. 264 п. 1: 3% x 100 000 000
    assert rns(1_000_000, 100_000_000) == 1_000_000


def test_rns_usloviya():
    # НК ст. 264 п. 1: нет льготного государства (рус. текст), платёж вне перечня, сторона не взаимосвязана (п. 2): вычет по общим правилам 10 000 000
    assert rns(10_000_000, 100_000_000, preferential_state=False) == 10_000_000
    assert rns(10_000_000, 100_000_000, payment_kind='other') == 10_000_000
    assert rns(10_000_000, 100_000_000, related=False) == 10_000_000
    # Н3.9-RK264-1, казахский текст: услуги ограничены 3% при любой стране, права на ОИС только при льготном государстве
    assert rns(10_000_000, 100_000_000, preferential_state=False, text_reading='kaz') == 3_000_000
    assert rns(10_000_000, 100_000_000, preferential_state=False, payment_kind='ip_rights', text_reading='kaz') == 10_000_000
    with pytest.raises(ValueError):
        rns(10_000_000, 100_000_000, payment_kind='goods')
    with pytest.raises(ValueError):
        rns(10_000_000, 100_000_000, text_reading='kk')


# --- nk/kpn/deduct_interest.py::doubtful_claim_start (карточка 7/nk.kpn.deduct_interest__doubtful_claim_start.csv) ---

def test_dcs_sohranenie():
    assert dcs('seller', 'loan', date(2026, 3, 31)) == date(2026, 4, 1)                 # ст. 267 п. 4 пп. 1)
    assert dcs('assignee', 'other', date(2026, 3, 31), None, date(2026, 5, 1)) == date(2026, 5, 1)   # п. 4 пп. 2), «наиболее поздняя»


def test_dcs_rashozhdeniya():
    with pytest.raises(ValueError):
        dcs('buyer', 'loan', date(2026, 3, 31))               # holder вне ('seller', 'assignee')
    with pytest.raises(ValueError):
        dcs('assignee', 'other', date(2026, 3, 31), None, date(2026, 5, 1), 'B')   # прочтение вне ('latest', 'case')


def test_dcs_usloviya():
    # п. 1 пп. 2), п. 5: штрафы и пени по суду, акт вступил 15.06.2026: срок с 15.06.2026
    assert dcs('seller', 'loan', date(2026, 3, 31), court_act_date=date(2026, 6, 15)) == date(2026, 6, 15)
    # п. 1 пп. 1): должник физлицо (не ИП): не сомнительное
    assert dcs('seller', 'other', date(2026, 3, 31), debtor_eligible=False) is None
    # п. 2 пп. 3): право приобретено у другого приобретателя
    assert dcs('assignee', 'other', date(2026, 3, 31), None, date(2026, 2, 1), acquired_from_seller=False) is None
    # п. 6 пп. 1)-4): банк с правом на провизии, начислено после 31.12.2012
    for item in ('deposit', 'documentary', 'contingent'):
        assert dcs('seller', 'other', date(2026, 3, 31), bank_323_item=item) is None
    assert dcs('seller', 'loan', date(2026, 3, 31), bank_323_item='loan') is None
    assert dcs('seller', 'lease', date(2026, 3, 31), bank_323_item='loan') == date(2026, 4, 1)   # пп. 2): кроме финансового лизинга
    assert dcs('seller', 'loan', date(2026, 3, 31), bank_323_item='loan', accrued_after_2012=False) == date(2026, 4, 1)


# --- nk/kpn/deductions.py::purchase_deduction (карточка 6/nk.kpn.deductions__purchase_deduction.csv) ---
from nk.kpn.deductions import purchase_deduction as pd  # noqa: E402


def test_pd_sohranenie():
    assert pd(1_000_000, 'SIMPL') == 0                    # ст. 286 пп. 16)
    assert pd(1_000_000, 'GEN') == 1_000_000
    assert pd(5_000_000, 'GEN', True, True, True, 4325, 'A', 0.16) == 0          # пп. 13), А: 5 800 000 > 4 325 000
    assert pd(5_000_000, 'GEN', True, False, True, 4325, 'A', 0.16) == 5_000_000  # покупатель ИП не плательщик НДС


def test_pd_rashozhdeniya():
    with pytest.raises(ValueError):
        pd(1_000_000, 'упрощёнка', False, True, True, 4325, 'B', 0.16)
    with pytest.raises(ValueError):
        pd(5_000_000, 'GEN', True, True, True, 4325, 'C', 0.16)


def test_pd_usloviya():
    # пп. 16): режим на дату получения: на дату передачи общий режим: вычет 1 000 000; на упрощёнке: 0
    assert pd(1_000_000, 'SIMPL', supplier_regime_on_receipt='GEN') == 1_000_000
    assert pd(1_000_000, 'GEN', supplier_regime_on_receipt='SIMPL') == 0
    # пп. 13): покупатель юрлицо без регистрации по НДС, наличные 5 800 000 > 4 325 000, вариант А: 0
    assert pd(5_000_000, 'GEN', True, False, True, 4325, 'A', 0.16, buyer_legal_entity=True) == 0
    for kw in ({'business_purpose': False}, {'actual_supply': False}, {'non_depreciable_asset': True}, {'npo_329_funded': True},
               {'art337_p2_pp14': True}, {'national_film_337': True}, {'energy_subsidy_funded': True}):
        assert pd(1_000_000, 'GEN', **kw) == 0                       # пп. 1), 2), 10), 12), 14), 15), 17)
    assert pd(1_000_000, 'GEN', national_film_337=True, year=2028) == 1_000_000     # пп. 15) до 01.01.2028 (ст. 848 п. 2 пп. 2))
    assert pd(1_000_000, 'GEN', energy_subsidy_funded=True, year=2029) == 1_000_000  # пп. 17) до 01.01.2029
    assert pd(1_000_000, 'GEN', norm_limit=600_000) == 600_000       # пп. 4): сверх нормы 600 000 не вычитается
