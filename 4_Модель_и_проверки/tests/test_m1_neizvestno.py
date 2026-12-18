"""М-1: третье значение «неизвестно» (nk/core/tri.py), первая партия: ст. 499/500 п. 4, ст. 829, 833, 836 НК."""
from datetime import date

import pytest

from nk.core.tri import UNKNOWN, is_unknown
from nk.nds.invoice import electronic_invoice_effective, electronic_invoice_effective_3vl
from nk.transition import (vat_refund_regime_3vl, vat_refund_regime, private_practice_vat_deregistered_3vl,
                           strategic_preferences_survive_3vl, strategic_preferences_survive)


def test_unknown_not_bool():
    with pytest.raises(TypeError):
        bool(UNKNOWN)
    assert is_unknown(UNKNOWN) and not is_unknown(False)


def test_499_classification_unknown():
    # получатель: плательщик или нет, неизвестно; подтверждения нет, отклонения нет, 3 дня: плательщик: нет силы; не плательщик: есть
    assert electronic_invoice_effective_3vl(None, False, False, 3) is UNKNOWN
    # отклонил в срок: обе ветви дают «не вступил»
    assert electronic_invoice_effective_3vl(None, False, True, 3) is False
    # факт задан: совпадает с обычной функцией
    for payer in (True, False):
        for conf in (True, False):
            for rej in (True, False):
                assert electronic_invoice_effective_3vl(payer, conf, rej, 3) == electronic_invoice_effective(payer, conf, rej, 3)


def test_499_missing_facts():
    assert electronic_invoice_effective_3vl(True, None, False, 0) is UNKNOWN
    assert electronic_invoice_effective_3vl(False, False, None, 0) is UNKNOWN
    assert electronic_invoice_effective_3vl(False, False, True, None) is UNKNOWN


def test_833_missing_date():
    assert vat_refund_regime_3vl(None) is UNKNOWN
    assert vat_refund_regime_3vl(date(2025, 12, 31)) == vat_refund_regime(date(2025, 12, 31)) == 'прежний кодекс'
    assert vat_refund_regime_3vl(date(2026, 1, 1)) == 'действующий кодекс'


def test_829_unknown_date():
    assert private_practice_vat_deregistered_3vl(None) is UNKNOWN
    assert private_practice_vat_deregistered_3vl(date(2026, 1, 1)) is True


def test_836_term_unknown():
    assert strategic_preferences_survive_3vl(True, date(2026, 6, 1), None) is UNKNOWN
    assert strategic_preferences_survive_3vl(None, date(2026, 6, 1), date(2030, 1, 1)) is UNKNOWN
    assert strategic_preferences_survive_3vl(False, date(2026, 6, 1), None) is False
    assert strategic_preferences_survive_3vl(True, date(2026, 6, 1), date(2030, 1, 1)) == strategic_preferences_survive(True, date(2026, 6, 1), date(2030, 1, 1))


def test_837_839_unknown():
    from nk.transition import investment_contract_terms_survive_3vl as f, investment_contract_terms_survive as g
    assert f(None, date(2026, 6, 1), date(2030, 1, 1), 'investment_agreement') is UNKNOWN
    assert f(date(2020, 1, 1), date(2026, 6, 1), None, 'investment_agreement') is UNKNOWN
    assert f(date(2020, 1, 1), None, date(2030, 1, 1)) is UNKNOWN
    # договор с 2026 года: не сохраняется при любом сроке, срок не нужен
    assert f(date(2026, 3, 1), date(2026, 6, 1), None, 'investment_contract_vat') == {'stability': False, 'preferences': False, 'vat_import_exemption': False}
    d = (date(2020, 1, 1), date(2026, 6, 1), date(2030, 1, 1))
    assert f(*d, instrument='investment_contract_vat') == g(*d, instrument='investment_contract_vat')


def test_846_unknown():
    from nk.transition import must_file_2025_return_3vl as f
    assert f(None) is UNKNOWN and f(True) is True and f(False) is False


def test_222_resident_unknown():
    from nk.residency import individual_resident_3vl as f, individual_resident
    # 183 дня: резидент при любом остальном
    assert f(183, None, None, None) is True
    # 100 дней, остальное не известно: неизвестно (центр интересов может быть)
    assert f(100, None, None, None) is UNKNOWN
    # 100 дней и нет гражданства: не резидент при любых остальных фактах
    assert f(100, False, None, None) is False
    # признак МФЦА не задан: между 90 и 183 неизвестно, меньше 90 нет
    assert f(120, False, False, False, None) is UNKNOWN and f(89, False, False, False, None) is False
    # родственников нет: условие не применяется
    assert f(10, True, 'нет родственников', True) is True
    # факты заданы: совпадает с обычной функцией
    assert f(100, True, True, True) == individual_resident(100, True, True, True)
    assert f(100, True, False, True) == individual_resident(100, True, False, True)


def test_222_p4_study_abroad():
    """НК ст. 222 п. 4 пп. 5): гражданин РК учится за рубежом, 0 дней, жилья в РК нет (замечание А4-35)."""
    from nk.residency import individual_resident_3vl as f, individual_resident
    # случай п. 4 не задан: нерезидент не следует из нормы
    assert f(0, True, True, False, False, None, None) is UNKNOWN
    assert f(0, True, True, False, False, None, True) is UNKNOWN
    # не гражданин и не заявитель: п. 4 не применим, остальные основания ложны
    assert f(0, True, True, False, False, None, False) is False
    # случай задан и гражданство есть: резидент, как прежняя функция
    assert f(0, True, True, False, False, 'study_treatment_abroad', True) is True
    assert individual_resident(0, True, True, False, False, 'study_treatment_abroad', True) is True
    # случай задан, гражданства нет: не резидент
    assert f(0, True, True, False, False, 'study_treatment_abroad', False) is False
    # случай задан, гражданство не известно: неизвестно
    assert f(0, True, True, False, False, 'study_treatment_abroad', None) is UNKNOWN
    # по умолчанию случая п. 4 нет
    assert f(0, True, True, False, False) is False


def test_422_must_declare_3vl():
    from nk.ipn.asset_declaration import must_declare, must_declare_3vl
    # основание установлено, статус неизвестен: итог зависит от статуса
    assert must_declare_3vl(UNKNOWN, investment_gold=True) is UNKNOWN
    # не гражданин-резидент установлен: нет обязанности, даже если основания неизвестны
    assert must_declare_3vl(False, foreign_bank_cash=UNKNOWN) is False
    # основание установлено: да, остальные факты неизвестны
    assert must_declare_3vl(True, investment_gold=True, foreign_bank_cash=None) is True
    # все основания False, один неизвестен: UNKNOWN
    assert must_declare_3vl(True, foreign_company_share=UNKNOWN) is UNKNOWN
    # обязанность по специальному закону при неизвестном статусе: да
    assert must_declare_3vl(UNKNOWN, special_law_duty=True) is True
    # освобождение п. 4 установлено: нет
    assert must_declare_3vl(True, investment_gold=True, exempt=True) is False
    assert must_declare_3vl(True, investment_gold=True, exempt=UNKNOWN) is UNKNOWN
    # порог 1000 МРП: совпадает со старой функцией при заданных фактах
    assert must_declare_3vl(True, foreign_bank_cash=3_932_000, mrp=3932) is False
    assert must_declare_3vl(True, foreign_bank_cash=3_932_001, mrp=3932) is True
    for res in (True, False):
        for gold in (True, False):
            for ex in (True, False):
                assert must_declare_3vl(res, investment_gold=gold, exempt=ex) == must_declare(res, investment_gold=gold, exempt=ex)


def test_399_cfc_exempt_3vl():
    from nk.ipn.reductions import cfc_exempt, cfc_exempt_3vl
    # основание установлено, документы неизвестны: UNKNOWN
    assert cfc_exempt_3vl(indirect_via_resident=True) is UNKNOWN
    # документов нет установлено: нет освобождения при любых фактах
    assert cfc_exempt_3vl(indirect_via_resident=True, has_documents=False) is False
    assert cfc_exempt_3vl(has_documents=False) is False
    # основание и документы установлены: да, остальное неизвестно
    assert cfc_exempt_3vl(indirect_via_resident=True, has_documents=True) is True
    # все основания установлены как не выполненные: нет, документы неизвестны
    assert cfc_exempt_3vl(False, False, 0.0, 0.0, 0.5, False, False) is False
    # ставка 10 % ровно: основание есть; 9,99 %: нет, при остальных неизвестных UNKNOWN
    assert cfc_exempt_3vl(pe_effective_rate=0.10, has_documents=True) is True
    assert cfc_exempt_3vl(pe_effective_rate=0.0999, has_documents=True) is UNKNOWN
    # пассивные доходы менее 20 % при неизвестной льготной юрисдикции: UNKNOWN; при льготной: основание не работает
    assert cfc_exempt_3vl(passive_share=0.19, has_documents=True) is UNKNOWN
    assert cfc_exempt_3vl(False, False, 0.0, 0.0, 0.19, True, False, True) is False
    assert cfc_exempt_3vl(passive_share=0.19, preferential_jurisdiction=False, has_documents=True) is True
    # при полностью заданных фактах совпадает со старой функцией
    import itertools
    for a, b, pe, ps, pj, mfc, doc in itertools.product((True, False), (True, False), (0.0, 0.1), (0.1, 0.2), (True, False), (True, False), (True, False)):
        assert cfc_exempt_3vl(a, b, pe, 0.0, ps, pj, mfc, doc) == cfc_exempt(a, b, pe, 0.0, ps, pj, mfc, doc)


def test_415_tax_period_3vl():
    from datetime import date
    from nk.ipn.self_declared import tax_period, tax_period_3vl
    # неизвестная дата постановки: начало UNKNOWN, конец известен
    a, b = tax_period_3vl(date(2026, 1, 1), registered=UNKNOWN)
    assert a is UNKNOWN and b == date(2026, 12, 31)
    a, b = tax_period_3vl(date(2026, 1, 1), deregistered=UNKNOWN)
    assert a == date(2026, 1, 1) and b is UNKNOWN
    # известные даты совпадают со старой функцией
    for reg in (None, date(2025, 5, 1), date(2026, 1, 1), date(2026, 7, 15)):
        for dereg in (None, date(2026, 3, 1), date(2026, 12, 31), date(2027, 2, 1)):
            if reg == date(2026, 7, 15) and dereg == date(2026, 3, 1):
                # было: один «период» 15.07-01.03; по норме снятие 01.03 и новая постановка 15.07 дают два периода
                # (ст. 415 п. 3 пп. 2) и п. 2 пп. 2)): обе функции дают ValueError
                with pytest.raises(ValueError):
                    tax_period_3vl(date(2026, 1, 1), reg, dereg)
                continue
            assert tax_period_3vl(date(2026, 1, 1), reg, dereg) == tax_period(date(2026, 1, 1), reg, dereg)


def test_417_must_file_declaration_3vl():
    from nk.ipn.self_declared import must_file_declaration, must_file_declaration_3vl
    # основание установлено (цифровые активы), освобождение неизвестно: UNKNOWN
    assert must_file_declaration_3vl(digital_assets=True, diplomatic_exempt=UNKNOWN) is UNKNOWN
    # освобождение п. 3 установлено: False независимо от неизвестных фактов
    assert must_file_declaration_3vl(digital_assets=UNKNOWN, diplomatic_exempt=True) is False
    # основание установлено, освобождения нет: True, прочие факты неизвестны
    assert must_file_declaration_3vl(special_status=True, dividends=UNKNOWN, acquisitions_total=UNKNOWN) is True
    # пороги: ровно 1000 МРП не даёт основания, на тенге больше даёт
    assert must_file_declaration_3vl(foreign_account_amount=1000 * 4325) is False
    assert must_file_declaration_3vl(foreign_account_amount=1000 * 4325 + 1) is True
    # неизвестная сумма счёта, остальное не даёт основания: UNKNOWN
    assert must_file_declaration_3vl(foreign_account_amount=UNKNOWN) is UNKNOWN
    # пп. 5): установленная подача по ст. 422 снимает основание, неизвестная оставляет UNKNOWN
    assert must_file_declaration_3vl(foreign_or_registered_property=True, asset_declaration_filer=True) is False
    assert must_file_declaration_3vl(foreign_or_registered_property=True, asset_declaration_filer=UNKNOWN) is UNKNOWN
    # при полностью заданных фактах совпадает со старой функцией
    import itertools
    for sn, ws, only, dv, acq, fa, prop, dig, sp, filer, dip in itertools.product(
            (0.0, 1.0), (0.0, 8501 * 4325.0), (True, False), (0.0, 230001 * 4325.0), (0.0, 20001 * 4325.0), (0.0, 1001 * 4325.0),
            (True, False), (True, False), (True, False), (True, False), (True, False)):
        args = (sn, ws, only, dv, acq, fa, prop, dig, sp, 4325, filer, dip)
        assert must_file_declaration_3vl(*args) == must_file_declaration(*args)


def test_403_404_363_3vl():
    from nk.ipn.worker import (base_deduction_cum, base_deduction_cum_3vl, social_deduction, social_deduction_3vl,
                               ipn_scale, ipn_scale_3vl)
    from nk.ipn.params import Params
    p = Params()
    assert base_deduction_cum_3vl(5, p, UNKNOWN) is UNKNOWN
    assert base_deduction_cum_3vl(0, p, UNKNOWN) == 0.0          # ноль месяцев: вычета нет при любом заявлении
    assert base_deduction_cum_3vl(UNKNOWN, p, False) == 0.0      # заявления нет: 0 при любом числе месяцев
    assert base_deduction_cum_3vl(UNKNOWN, p, True) is UNKNOWN
    for m in range(0, 15):
        for ap in (True, False):
            assert base_deduction_cum_3vl(m, p, ap) == base_deduction_cum(m, p, ap)
    assert social_deduction_3vl(UNKNOWN, p) is UNKNOWN
    for g in ('inv12', 'other', None):
        assert social_deduction_3vl(g, p) == social_deduction(g, p)
    assert ipn_scale_3vl(UNKNOWN, p) is UNKNOWN
    # обрыв шкалы на 8500 МРП: на пороге 10 %, на тенге выше 15 % с превышения
    thr = p.scale_threshold
    assert ipn_scale_3vl(thr, p) == ipn_scale(thr, p) and ipn_scale_3vl(thr + 1, p) == ipn_scale(thr + 1, p)


def test_411_412_taxable_self_3vl():
    from nk.ipn.personal import Person, taxable_self, taxable_self_3vl, ipn_due, ipn_due_3vl
    from nk.ipn.params import Params
    p = Params()
    # доход ниже порога 8500 МРП: неизвестные вычеты не мешают (abz 'B')
    x = Person(self_income=1_000_000.0, social_payments=UNKNOWN, base_excess=UNKNOWN, social_group=UNKNOWN)
    assert taxable_self_3vl(x, p) == 1_000_000.0 - 0.0
    # то же при abz 'A': вычеты применяются всегда, неизвестное даёт UNKNOWN
    assert taxable_self_3vl(x, p, abz='A') is UNKNOWN
    # доход выше порога: вычеты значимы
    hi = p.scale_threshold + 1_000_000.0
    y = Person(self_income=hi, social_payments=UNKNOWN)
    assert taxable_self_3vl(y, p) is UNKNOWN
    # неизвестный доход делает порог неизвестным
    assert taxable_self_3vl(Person(self_income=UNKNOWN), p) is UNKNOWN
    assert taxable_self_3vl(Person(agent_income=UNKNOWN), p) is UNKNOWN
    # было: base_excess задан, base_months не значим (сумма вместо месяцев); по норме ст. 409 п. 2 превышение «а также не примененная ... сумма»
    # учитываются вместе, поэтому неизвестные месяцы при заданном превышении дают UNKNOWN
    z = Person(self_income=hi, base_excess=100_000.0, base_months=UNKNOWN, social_payments=50_000.0)
    assert taxable_self_3vl(z, p) is UNKNOWN
    # ipn_due: неизвестное удержанное агентом
    assert ipn_due_3vl(Person(self_income=1000.0, agent_tax_withheld=UNKNOWN), p) is UNKNOWN
    # полностью заданные факты совпадают со старыми функциями
    import itertools
    for si, ai, rg, red, sp, bm, grp, abz in itertools.product(
            (0.0, 5e5, hi), (0.0, 2e6), (0.0, 1e6), (0.0, 1e5), (0.0, 2e5), (0, 12), (None, 'inv12', 'other'), ('A', 'B')):
        q = Person(self_income=si, agent_income=ai, rent_gross=rg, reductions_400=red, social_payments=sp, base_months=bm, social_group=grp)
        assert taxable_self_3vl(q, p, abz=abz) == taxable_self(q, p, abz=abz)
        assert ipn_due_3vl(q, p, abz=abz) == ipn_due(q, p, abz=abz)


def test_417_resident_condition():
    """НК ст. 417 п. 1 вводная часть: декларацию подают резиденты; нерезидент с дивидендами 1 000 000 000 тг: обязанности нет."""
    from nk.core.tri import UNKNOWN
    from nk.ipn.self_declared import must_file_declaration, must_file_declaration_3vl
    assert must_file_declaration(dividends=1e9)
    assert not must_file_declaration(dividends=1e9, resident=False)
    assert must_file_declaration_3vl(dividends=1e9) is True
    assert must_file_declaration_3vl(dividends=1e9, resident=True) is True
    assert must_file_declaration_3vl(dividends=1e9, resident=False) is False
    assert must_file_declaration_3vl(dividends=1e9, resident=None) is UNKNOWN
    assert must_file_declaration_3vl(dividends=1e9, resident=UNKNOWN) is UNKNOWN


def test_368_370_unknown():
    """НК ст. 368 пп. 1), ст. 370 пп. 9): неизвестные факты не заменяются умолчанием; работнику банка 5 000 000 тг после продажи залога: доход."""
    import itertools
    from nk.ipn.non_income import (debt_forgiveness_not_income as d, debt_forgiveness_not_income_3vl as d3,
                                   gift_or_inheritance_not_income as g, gift_or_inheritance_not_income_3vl as g3)
    assert d3(related_to_bank=True, assigned_or_transferred=False, no_property=False, collateral_sold_below_principal=True, reason_basic=False) is False
    assert d3(reason_basic=True) is True
    assert d3(related_to_bank=False, assigned_or_transferred=False, no_property=True, collateral_sold_below_principal=UNKNOWN, reason_basic=False) is True
    assert d3(related_to_bank=UNKNOWN, assigned_or_transferred=False, no_property=True, collateral_sold_below_principal=False, reason_basic=False) is UNKNOWN
    assert d3(related_to_bank=True, no_property=True, reason_basic=UNKNOWN) is UNKNOWN
    assert d3(related_to_bank=True, no_property=True, reason_basic=False) is False
    for a in itertools.product((False, True), repeat=5):
        assert d3(*a) == d(*a)
    assert g3(from_individual=True, received_by_ip_for_business=False) is True
    assert g3(from_individual=True, received_by_ip_for_business=True) is False
    assert g3(from_individual=False) is False
    assert g3(from_individual=UNKNOWN, received_by_ip_for_business=False) is UNKNOWN
    assert g3(from_individual=True, received_by_ip_for_business=UNKNOWN) is UNKNOWN
    for a in itertools.product((False, True), repeat=2):
        assert g3(*a) == g(*a)


def test_423_debt_reportable_3vl():
    from nk.ipn.asset_declaration import debt_reportable, debt_reportable_3vl
    # договор по пп. 1) установлен, остальные факты неизвестны: отражается
    assert debt_reportable_3vl(True, with_entity_has_act_and_contract=UNKNOWN, court_decision_in_force=None) is True
    # краудфандинг МФЦА установлен: не отражается при любых основаниях
    assert debt_reportable_3vl(True, court_decision_in_force=True, crowdfunding_mfca=True) is False
    # краудфандинг неизвестен при установленном основании: UNKNOWN
    assert debt_reportable_3vl(True, crowdfunding_mfca=UNKNOWN) is UNKNOWN
    # пп. 2): акт сверки есть, адресат банк: основание не действует
    assert debt_reportable_3vl(False, True, True, False) is False
    # пп. 2): акт сверки есть, адресат банк не известен: UNKNOWN
    assert debt_reportable_3vl(False, True, UNKNOWN, False) is UNKNOWN
    # основания не установлены, хотя бы одно неизвестно: UNKNOWN; все ложны: False
    assert debt_reportable_3vl(False, False, False, UNKNOWN) is UNKNOWN
    assert debt_reportable_3vl() is False
    # при заданных фактах совпадает со старой функцией
    import itertools
    for a, b, c, d, e in itertools.product((True, False), repeat=5):
        assert debt_reportable_3vl(a, b, c, d, e) is debt_reportable(a, b, c, d, e)


def test_gains_3vl():
    from nk.ipn.gains import (vehicle_gain_taxable, vehicle_gain_taxable_3vl, ddu_assignment_exempt, ddu_assignment_exempt_3vl,
                              housing_exempt_ddu, housing_exempt_ddu_3vl)
    s = date(2026, 6, 1)
    # ст. 384 п. 1: регистрация неизвестна, прирост есть: UNKNOWN; прироста нет: 0 при любой дате
    assert vehicle_gain_taxable_3vl(5_000_000, 4_000_000, 'kz', UNKNOWN, s) is UNKNOWN
    assert vehicle_gain_taxable_3vl(4_000_000, 4_000_000, 'kz', None, s) == 0.0
    assert vehicle_gain_taxable_3vl(5_000_000, 4_000_000, 'foreign', None, None) == 1_000_000
    assert vehicle_gain_taxable_3vl(5_000_000, 4_000_000, 'kz', date(2024, 1, 1), s) == vehicle_gain_taxable(5_000_000, 4_000_000, 'kz', date(2024, 1, 1), s)
    assert vehicle_gain_taxable_3vl(5_000_000, 4_000_000, 'kz', date(2026, 1, 1), s) == 1_000_000
    # ст. 382 п. 6: дата договора не задана
    assert ddu_assignment_exempt_3vl(None, s) is UNKNOWN
    assert ddu_assignment_exempt_3vl(date(2023, 1, 1), s) is ddu_assignment_exempt(date(2023, 1, 1), s) is True
    assert ddu_assignment_exempt_3vl(date(2025, 1, 1), s, date(2020, 1, 1)) is True
    assert ddu_assignment_exempt_3vl(date(2020, 1, 1), s, date(2025, 1, 1)) is False
    # ст. 382 п. 5 пп. 2): договор 3 года есть, регистрация неизвестна: True; обе неизвестны или короткий срок: UNKNOWN
    assert housing_exempt_ddu_3vl(UNKNOWN, date(2020, 1, 1), s) is True
    assert housing_exempt_ddu_3vl(None, date(2025, 1, 1), s) is UNKNOWN
    assert housing_exempt_ddu_3vl(date(2025, 1, 1), date(2025, 1, 1), s) is False
    assert housing_exempt_ddu_3vl(date(2025, 1, 1), date(2025, 1, 1), s) is housing_exempt_ddu(date(2025, 1, 1), date(2025, 1, 1), s)
    assert housing_exempt_ddu_3vl(date(2020, 1, 1), None, UNKNOWN) is UNKNOWN


def test_383_real_estate_gain_3vl():
    from nk.ipn.property import real_estate_gain, real_estate_gain_3vl
    s = date(2026, 6, 1)
    # ст. 383 п. 1 пп. 1): дата регистрации неизвестна, прирост есть: UNKNOWN; прироста нет: 0 при любой дате
    assert real_estate_gain_3vl(30_000_000, 20_000_000, UNKNOWN, s) is UNKNOWN
    assert real_estate_gain_3vl(30_000_000, 20_000_000, None, None) is UNKNOWN
    assert real_estate_gain_3vl(20_000_000, 20_000_000, None, s) == 0.0
    # дата не нужна: прочая недвижимость (пп. 3), вне РК (пп. 4), вариант Б развилки Р-9
    assert real_estate_gain_3vl(30_000_000, 20_000_000, None, None, kind='other') == 10_000_000
    assert real_estate_gain_3vl(30_000_000, 20_000_000, None, None, in_kz=False) == 10_000_000
    assert real_estate_gain_3vl(30_000_000, 20_000_000, None, None, parking_land=True, parking_land_variant='B') == 10_000_000
    # даты заданы: совпадает со старой функцией (ст. 382 п. 5 пп. 1))
    for reg in (date(2023, 1, 1), date(2025, 1, 1)):
        assert real_estate_gain_3vl(30_000_000, 20_000_000, reg, s) == real_estate_gain(30_000_000, 20_000_000, reg, s)
    assert real_estate_gain_3vl(30_000_000, 20_000_000, date(2023, 1, 1), s) == 0.0
    assert real_estate_gain_3vl(30_000_000, 20_000_000, date(2025, 1, 1), s) == 10_000_000
    # совместная собственность супругов (п. 1 ч. 3): срок с этой даты, reg не нужна
    assert real_estate_gain_3vl(30_000_000, 20_000_000, None, s, spouses_joint_reg=date(2020, 1, 1)) == 0.0


def test_a4_49_unknown_alt_start_not_substituted():
    """А4-49: НК ст. 382 п. 6 пп. 2), ст. 383 п. 1 ч. 3: неизвестная дата альтернативного начала срока не подменяется другой."""
    from nk.ipn.gains import ddu_assignment_exempt, ddu_assignment_exempt_3vl
    from nk.ipn.property import real_estate_gain, real_estate_gain_3vl
    # уступка была, дата приобретения права неизвестна: UNKNOWN (раньше True по дате договора)
    assert ddu_assignment_exempt_3vl(date(2020, 1, 1), date(2026, 6, 1), UNKNOWN) is UNKNOWN
    # уступки не было (None): срок с договора
    assert ddu_assignment_exempt_3vl(date(2020, 1, 1), date(2026, 6, 1), None) is True
    # при заданной дате уступки совпадает с базовой (2025-01-01: меньше трёх лет, False)
    assert ddu_assignment_exempt_3vl(date(2020, 1, 1), date(2026, 6, 1), date(2025, 1, 1)) is ddu_assignment_exempt(
        date(2020, 1, 1), date(2026, 6, 1), date(2025, 1, 1)) is False
    # супруги: дата регистрации совместной собственности неизвестна
    s = date(2026, 6, 1)
    assert real_estate_gain_3vl(30e6, 20e6, date(2025, 1, 1), s, spouses_joint_reg=UNKNOWN) is UNKNOWN
    assert real_estate_gain_3vl(20e6, 20e6, date(2025, 1, 1), s, spouses_joint_reg=UNKNOWN) == 0.0
    assert real_estate_gain(30e6, 20e6, date(2015, 1, 1), s) == 0


def test_366_388_389_unknown_part11():
    """М-1 часть 11: НК ст. 366 пп. 2), ст. 388 п. 1-2, 5, ст. 389 п. 5."""
    from nk.ipn.non_income import per_diem_taxable, per_diem_taxable_3vl
    from nk.ipn.gains import derivative_gain, derivative_gain_3vl, digital_asset_gain, digital_asset_gain_3vl
    # суточные: 20 дней, выплата 400 000: по РК лимит 6 x 4325 x 20 = 519 000 (дохода нет), за границей лимит больше: тоже 0
    assert per_diem_taxable_3vl(400_000, 20, UNKNOWN) == 0.0
    # 20 дней, 800 000: по РК 800 000 - 519 000 = 281 000, за границей 800 000 - 692 000 = 108 000: UNKNOWN
    assert per_diem_taxable_3vl(800_000, 20, None) is UNKNOWN
    assert per_diem_taxable_3vl(800_000, 20, False) == per_diem_taxable(800_000, 20, False) == 281_000
    assert per_diem_taxable_3vl(800_000, 20, True) == per_diem_taxable(800_000, 20, True) == 108_000
    assert per_diem_taxable_3vl(800_000, UNKNOWN, False) is UNKNOWN
    assert per_diem_taxable_3vl(0, None, UNKNOWN) == 0.0
    # ПФИ: льготная регистрация неизвестна, первоначальная стоимость 0: исход один
    assert derivative_gain_3vl(1_000_000, 0, False, None, UNKNOWN) == 1_000_000
    assert derivative_gain_3vl(1_000_000, 400_000, False, None, UNKNOWN) is UNKNOWN
    assert derivative_gain_3vl(1_000_000, 400_000, False, None, False) == derivative_gain(1_000_000, 400_000)
    assert derivative_gain_3vl(1_000_000, 400_000, False, None, True) == 1_000_000
    # поставочность неизвестна: расходится с расчётом по базовому активу: UNKNOWN; совпало: исход
    assert derivative_gain_3vl(1_000_000, 400_000, UNKNOWN, 100_000, False) is UNKNOWN
    assert derivative_gain_3vl(1_000_000, 400_000, None, 600_000, False) == 600_000
    assert derivative_gain_3vl(1_000_000, 400_000, True, 100_000, False) == 100_000
    # Е4-3: поставочность неизвестна и доход по базовому активу не задан: UNKNOWN (ст. 388 п. 1 ч. 2)
    assert derivative_gain_3vl(100, 50, UNKNOWN, None, False) is UNKNOWN
    assert derivative_gain_3vl(100, 0, UNKNOWN, None, UNKNOWN) is UNKNOWN
    assert derivative_gain_3vl(100, 50, None, UNKNOWN, False) is UNKNOWN
    # цифровые активы
    assert digital_asset_gain_3vl(1_000_000, 400_000, UNKNOWN) is UNKNOWN
    assert digital_asset_gain_3vl(1_000_000, 0, None) == 1_000_000
    assert digital_asset_gain_3vl(1_000_000, 400_000, True) == digital_asset_gain(1_000_000, 400_000, True) == 1_000_000
    assert digital_asset_gain_3vl(1_000_000, 400_000, False) == 600_000


def test_400_404_unknown_part12():
    """М-1 часть 12: НК ст. 400 п. 1 пп. 4)-6), 14); ст. 404 п. 1."""
    from nk.ipn.reductions import reduction_400, reduction_400_3vl, social_deduction_full, social_deduction_full_3vl
    # акции: владение 4 года, не недропользователь, доля 30%: полный вычет 10 000 000
    assert reduction_400_3vl(4, 10_000_000, 4, False, 0.3) == reduction_400(4, 10_000_000, 4, False, 0.3) == 10_000_000
    # срок владения не задан: UNKNOWN; но нулевая сумма не зависит от факта
    assert reduction_400_3vl(4, 10_000_000, UNKNOWN, False, 0.3) is UNKNOWN
    assert reduction_400_3vl(4, 0, None) == 0.0
    # установленное нарушение условия исключает вычет, даже если другой факт неизвестен
    assert reduction_400_3vl(4, 10_000_000, 2, UNKNOWN, UNKNOWN) == 0.0
    assert reduction_400_3vl(4, 10_000_000, UNKNOWN, True, 0.3) == 0.0
    # граница 50%: рус включена, каз нет
    assert reduction_400_3vl(4, 1_000_000, 4, False, 0.5) == 1_000_000
    assert reduction_400_3vl(4, 1_000_000, 4, False, 0.5, text='kaz') == 0.0
    # пп. 5): льготное государство даёт 0 при остальных неизвестных; неизвестность льготности: UNKNOWN
    assert reduction_400_3vl(5, 1_000_000, UNKNOWN, UNKNOWN, UNKNOWN, True) == 0.0
    assert reduction_400_3vl(5, 1_000_000, 4, False, 0.1, UNKNOWN) is UNKNOWN
    assert reduction_400_3vl(5, 1_000_000, 4, False, 0.1, False) == 1_000_000
    # пп. 6): открытые торги не заданы
    assert reduction_400_3vl(6, 500_000, listed_on_kz_exchange_open_trading=UNKNOWN) is UNKNOWN
    assert reduction_400_3vl(6, 500_000, listed_on_kz_exchange_open_trading=False) == 0.0
    # пп. 14): моральный вред не задан
    assert reduction_400_3vl(14, 3_000_000, moral_damage=UNKNOWN) is UNKNOWN
    assert reduction_400_3vl(14, 3_000_000, moral_damage=1_000_000) == 2_000_000
    # ст. 404: инвалидность 1-2 группы (5000 МРП = 21 625 000), ребёнок с инвалидностью (882 МРП = 3 814 650)
    assert social_deduction_full_3vl(4325, True, False, 1, 0, 0, 0, False) == social_deduction_full(4325, True, False, 1) == 25_439_650
    assert social_deduction_full_3vl(4325, UNKNOWN, False, 0, 0, 0, 0, False) is UNKNOWN
    assert social_deduction_full_3vl(4325, False, False, 0, 0, 0, 0, UNKNOWN) == 0.0
    assert social_deduction_full_3vl(4325, False, False, UNKNOWN, 0, 0, 0, False) is UNKNOWN
    # опекун по службе: число детей не нужно
    assert social_deduction_full_3vl(4325, False, False, UNKNOWN, 0, 0, 0, True) == 0.0



def test_agent_source_unknown_part13():
    """М-1 часть 13: nk/ipn/agent_source.py, НК ст. 429, 433, 435, 436, 437 п. 3: неизвестная оговорка не подменяется умолчанием."""
    from nk.ipn.agent_source import (reduction_lph, reduction_lph_3vl, reduction_listed_dividends_3vl,
                                     base_deduction_carryover_3vl, reduction_unconditional_3vl, reduction_unconditional)
    # ЛПХ: документы есть, нет, не заданы
    assert reduction_lph_3vl(1_000_000, 4325, True) == reduction_lph(1_000_000) == 1_000_000
    assert reduction_lph_3vl(1_000_000, 4325, False) == 0.0
    assert reduction_lph_3vl(1_000_000) is UNKNOWN
    assert reduction_lph_3vl(0.0) == 0.0
    # дивиденды листинговых бумаг
    assert reduction_listed_dividends_3vl(500_000, True) == 500_000
    assert reduction_listed_dividends_3vl(500_000, False) == 0.0
    assert reduction_listed_dividends_3vl(500_000) is UNKNOWN
    assert reduction_listed_dividends_3vl(0.0) == 0.0
    # перенос базового вычета при смене агента (ст. 437 п. 3 ч. 3)
    assert base_deduction_carryover_3vl(100, False) == 100.0
    assert base_deduction_carryover_3vl(100, True, False) == 0.0
    assert base_deduction_carryover_3vl(100, True, True) == 100.0
    assert base_deduction_carryover_3vl(100, True) is UNKNOWN
    assert base_deduction_carryover_3vl(100, UNKNOWN, True) == 100.0
    assert base_deduction_carryover_3vl(100) is UNKNOWN
    assert base_deduction_carryover_3vl(0.0) == 0.0
    # безусловные уменьшения: оговорки
    assert reduction_unconditional_3vl(429, 1, 1000, customs_officer=False) == 1000
    assert reduction_unconditional_3vl(429, 1, 1000, customs_officer=True) == 0.0
    assert reduction_unconditional_3vl(429, 1, 1000) is UNKNOWN
    assert reduction_unconditional_3vl(429, 1, 0.0) == 0.0
    assert reduction_unconditional_3vl(429, 3, 1000) == 1000          # у пп. 3) оговорки нет
    assert reduction_unconditional_3vl(429, 4, 1000) is UNKNOWN
    assert reduction_unconditional_3vl(429, 4, 1000, conditions_met=True) == 1000
    assert reduction_unconditional_3vl(436, 5, 1000) is UNKNOWN
    assert reduction_unconditional_3vl(436, 8, 1000, is_wages=True) == 0.0
    assert reduction_unconditional_3vl(436, 9, 1000) is UNKNOWN
    assert reduction_unconditional_3vl(436, 9, 1000, moral_damage=400) == reduction_unconditional(436, 9, 1000, moral_damage=400) == 600
    assert reduction_unconditional_3vl(436, 11, 1000) is UNKNOWN
    assert reduction_unconditional_3vl(436, 11, 1000, child_age=10) == 1000
    assert reduction_unconditional_3vl(436, 11, 1000, child_age=16) == 0.0
    # ст. 433 пп. 1): предел 647 МРП = 2 798 275; ниже предела неизвестность не влияет
    assert reduction_unconditional_3vl(433, 1, 1_000_000) == 1_000_000
    assert reduction_unconditional_3vl(433, 1, 3_000_000) is UNKNOWN
    assert reduction_unconditional_3vl(433, 1, 3_000_000, social_support=True) == 2_798_275
    # ст. 435 пп. 3): рус. текст оговорки не имеет, каз. текст зависит от вида аннуитета
    assert reduction_unconditional_3vl(435, 3, 1000) == 1000
    assert reduction_unconditional_3vl(435, 3, 1000, text='kaz') is UNKNOWN
    assert reduction_unconditional_3vl(435, 3, 1000, annuity_not_prepension=True, text='kaz') == 0.0


def test_391_394_unknown_part14():
    from datetime import date
    from nk.ipn.ip_income import (practice_income_date_3vl, claim_assignment_gain_3vl, ddu_claim_gain_3vl,
                                  claim_assignment_gain, ddu_claim_gain)
    d1, d2, d3 = date(2026, 3, 1), date(2026, 4, 1), date(2026, 5, 1)
    # ст. 394 п. 4, п. 3: дата признания дохода
    assert practice_income_date_3vl(d1, d2) == d1
    assert practice_income_date_3vl(None, d2) == d2
    assert practice_income_date_3vl(None, None) is None
    assert practice_income_date_3vl(d1, d2, d3) == d3
    assert practice_income_date_3vl() is UNKNOWN
    assert practice_income_date_3vl(d1, d2, UNKNOWN) is UNKNOWN
    assert practice_income_date_3vl(UNKNOWN, d2, d3) == d3
    assert practice_income_date_3vl(None, UNKNOWN) is UNKNOWN
    # ст. 391 п. 1
    assert claim_assignment_gain_3vl(1000, 400, None) == claim_assignment_gain(1000, 400) == 600
    assert claim_assignment_gain_3vl(1000, 400, 500) == 500
    assert claim_assignment_gain_3vl(1000, 400) is UNKNOWN
    assert claim_assignment_gain_3vl(300, 400) == 0.0
    # Е4-8: вариант Б Р-10 при неизвестной стоимости приобретения зависит от неё
    assert claim_assignment_gain(300, 400, 100, 'B') == 200
    assert claim_assignment_gain_3vl(300, 400, UNKNOWN, 'B') is UNKNOWN
    assert claim_assignment_gain_3vl(0, 400, UNKNOWN, 'B') == 0.0
    assert claim_assignment_gain_3vl(-5, 400, UNKNOWN, 'B') == 0.0
    assert claim_assignment_gain_3vl(300, 0, UNKNOWN, 'B') == 300 == claim_assignment_gain(300, 0, 50, 'B')
    assert claim_assignment_gain_3vl(1000, UNKNOWN, None) is UNKNOWN
    # ст. 391 п. 2-3
    assert ddu_claim_gain_3vl(1000, 600, 2.0, None) == ddu_claim_gain(1000, 600, 2.0) == 400
    assert ddu_claim_gain_3vl(1000, 600, 3.0, None) == 0.0
    assert ddu_claim_gain_3vl(1000, UNKNOWN, 2.0, None) is UNKNOWN
    assert ddu_claim_gain_3vl(1000, 600, UNKNOWN, None) is UNKNOWN
    assert ddu_claim_gain_3vl(1000, 600, 2.0, 700, 1.0) == 300
    assert ddu_claim_gain_3vl(1000, 600, 2.0, 700, 4.0) == 0.0
    assert ddu_claim_gain_3vl(1000, 600, 2.0, 700) is UNKNOWN
    assert ddu_claim_gain_3vl(1000, 600, 3.5, UNKNOWN, 4.0) == 0.0        # оба исхода 0
    assert ddu_claim_gain_3vl(1000, 600, 2.0) is UNKNOWN


def test_kpn_deductions_unknown_part15():
    from nk.kpn.deduct_general import (general_deduction, general_deduction_3vl, fx_indexation_expense_3vl, penalty_deduction,
                                       penalty_deduction_3vl, moral_damage_deduction_3vl, board_member_trip_deduction,
                                       board_member_trip_deduction_3vl, representation_deduction, representation_deduction_3vl,
                                       vat_to_deduction, vat_to_deduction_3vl)
    # ст. 257 п. 1, 2, 4: известные входы совпадают со старой функцией
    assert general_deduction_3vl(1000, True, True, False) == general_deduction(1000, True, True) == 1000
    assert general_deduction_3vl(1000, True, True, True) == 0.0
    # любое установленное отрицание даёт 0, остальное неизвестно
    assert general_deduction_3vl(1000, False, UNKNOWN, UNKNOWN) == 0.0
    assert general_deduction_3vl(1000, UNKNOWN, False) == 0.0
    assert general_deduction_3vl(1000, True, True) is UNKNOWN  # капитальность не задана
    assert general_deduction_3vl(1000, True, UNKNOWN, False) is UNKNOWN
    assert general_deduction_3vl(0, UNKNOWN, UNKNOWN) == 0.0
    assert general_deduction_3vl(UNKNOWN, True, True, False) is UNKNOWN
    # ст. 257 п. 7
    assert fx_indexation_expense_3vl(500, True) == 500
    assert fx_indexation_expense_3vl(500, False) == 0.0
    assert fx_indexation_expense_3vl(500) is UNKNOWN
    # ст. 258 п. 3
    assert penalty_deduction_3vl(700, False, False) == penalty_deduction(700) == 700
    assert penalty_deduction_3vl(700, True) == 0.0
    assert penalty_deduction_3vl(700, UNKNOWN, True) == 0.0
    assert penalty_deduction_3vl(700, False) is UNKNOWN
    # ст. 258 п. 8 пп. 1)
    assert moral_damage_deduction_3vl(900, False) == 900
    assert moral_damage_deduction_3vl(900, True) == 0.0
    assert moral_damage_deduction_3vl(900) is UNKNOWN
    # ст. 261 п. 1
    assert board_member_trip_deduction_3vl(10, 20, 30, 5, True, False) == board_member_trip_deduction(10, 20, 30, 5, True, False) == 65
    assert board_member_trip_deduction_3vl(10, 20, 30, 5, True, True) == 0.0
    assert board_member_trip_deduction_3vl(10, 20, 30, 5, False, UNKNOWN) == 0.0
    assert board_member_trip_deduction_3vl(10, 20, 30, 5, True) is UNKNOWN
    assert board_member_trip_deduction_3vl(10, UNKNOWN, 30) is UNKNOWN
    # ст. 262 п. 2-3
    assert representation_deduction_3vl(50, 10000, True) == representation_deduction(50, 10000) == 50
    assert representation_deduction_3vl(500, 10000, True) == 100
    assert representation_deduction_3vl(500, UNKNOWN, False) == 0.0
    assert representation_deduction_3vl(500, UNKNOWN, True) is UNKNOWN
    assert representation_deduction_3vl(500, 10000) is UNKNOWN
    assert representation_deduction_3vl(0, UNKNOWN) == 0.0
    # ст. 259 п. 3
    assert vat_to_deduction_3vl(120, False) == vat_to_deduction(120) == 120
    assert vat_to_deduction_3vl(120, True) == 0.0
    assert vat_to_deduction_3vl(120) is UNKNOWN
    assert vat_to_deduction_3vl(0) == 0.0


def test_452_459_unknown_part16():
    from nk.nds.turnover import (is_sale_turnover_3vl, claim_assignment_is_turnover_3vl, place_of_goods_in_kz_3vl, place_of_service_in_kz_3vl,
                                 is_sale_turnover, claim_assignment_is_turnover, place_of_goods_in_kz, place_of_service_in_kz)
    # ст. 452 п. 1 пп. 7)
    assert is_sale_turnover_3vl('sale') is True
    assert is_sale_turnover_3vl('work_or_service') is True
    assert is_sale_turnover_3vl('nothing') is False
    assert is_sale_turnover_3vl('loss_in_free_zone', True, False) is True == is_sale_turnover('loss_in_free_zone', True, False)
    assert is_sale_turnover_3vl('loss_in_free_zone', False) is False
    assert is_sale_turnover_3vl('loss_in_free_zone', UNKNOWN, True) is False
    assert is_sale_turnover_3vl('loss_in_free_zone', True) is UNKNOWN
    assert is_sale_turnover_3vl('loss_in_free_zone') is UNKNOWN
    assert is_sale_turnover_3vl(UNKNOWN) is UNKNOWN
    # ст. 452 п. 2 пп. 5)
    assert claim_assignment_is_turnover_3vl(True, False) is True == claim_assignment_is_turnover(True, False)
    assert claim_assignment_is_turnover_3vl(False) is False
    assert claim_assignment_is_turnover_3vl(UNKNOWN, True) is False
    assert claim_assignment_is_turnover_3vl(True) is UNKNOWN
    assert claim_assignment_is_turnover_3vl() is UNKNOWN
    # ст. 459 п. 1
    assert place_of_goods_in_kz_3vl(True) is True and place_of_goods_in_kz_3vl(False) is False
    assert place_of_goods_in_kz_3vl(None, True) is True and place_of_goods_in_kz_3vl(None, False) is False
    assert place_of_goods_in_kz_3vl(None) is UNKNOWN
    assert place_of_goods_in_kz_3vl() is UNKNOWN
    assert place_of_goods_in_kz_3vl(None, True) == place_of_goods_in_kz(None, True)
    # ст. 459 п. 2-5
    assert place_of_service_in_kz_3vl('real_estate', immovable_in_kz=True, nonresident_pe_to_kz_taxpayer=False) is True
    assert place_of_service_in_kz_3vl('real_estate', immovable_in_kz=False, nonresident_pe_to_kz_taxpayer=False) is False
    assert place_of_service_in_kz_3vl('real_estate', nonresident_pe_to_kz_taxpayer=False) is UNKNOWN
    assert place_of_service_in_kz_3vl('real_estate', immovable_in_kz=False) is UNKNOWN      # постоянное учреждение не установлено
    assert place_of_service_in_kz_3vl('real_estate', seller_in_kz=True, nonresident_pe_to_kz_taxpayer=False) is UNKNOWN          # продавец не тот факт
    assert place_of_service_in_kz_3vl('consulting', buyer_in_kz=True, nonresident_pe_to_kz_taxpayer=False) is True
    assert place_of_service_in_kz_3vl('cargo_transport', seller_in_kz=True, transport_links_kz=False, nonresident_pe_to_kz_taxpayer=False) is False
    assert place_of_service_in_kz_3vl('cargo_transport', seller_in_kz=False, nonresident_pe_to_kz_taxpayer=False) is False
    assert place_of_service_in_kz_3vl('cargo_transport', seller_in_kz=True, nonresident_pe_to_kz_taxpayer=False) is UNKNOWN
    assert place_of_service_in_kz_3vl('other', seller_in_kz=True, nonresident_pe_to_kz_taxpayer=False) is True
    # п. 4: постоянное учреждение перекрывает
    assert place_of_service_in_kz_3vl('real_estate', immovable_in_kz=False, nonresident_pe_to_kz_taxpayer=True) is True
    assert place_of_service_in_kz_3vl('real_estate', nonresident_pe_to_kz_taxpayer=True) is True
    assert place_of_service_in_kz_3vl('real_estate', immovable_in_kz=False, nonresident_pe_to_kz_taxpayer=False) is False
    assert place_of_service_in_kz_3vl('real_estate', immovable_in_kz=True, nonresident_pe_to_kz_taxpayer=UNKNOWN) is True
    assert place_of_service_in_kz_3vl('real_estate', immovable_in_kz=False, nonresident_pe_to_kz_taxpayer=UNKNOWN) is UNKNOWN
    # п. 3: вспомогательная услуга
    assert place_of_service_in_kz_3vl('consulting', ancillary_main_in_kz=False, nonresident_pe_to_kz_taxpayer=False) is False
    assert place_of_service_in_kz_3vl('consulting', ancillary_main_in_kz=UNKNOWN, nonresident_pe_to_kz_taxpayer=False) is UNKNOWN
    assert place_of_service_in_kz_3vl('consulting', ancillary_main_in_kz=UNKNOWN, nonresident_pe_to_kz_taxpayer=True) is True
    # совпадение со старой функцией при заданных фактах
    for k in ('real_estate', 'repair', 'sport', 'legal', 'passenger_transport', 'other'):
        assert place_of_service_in_kz_3vl(k, True, True, True, True, True, True, False) == place_of_service_in_kz(k, True, True, True, True, True, True, False)

def test_361_363_372_unknown_part16():
    from nk.ipn.income_kinds import is_tax_agent_3vl, worker_noncash_income_3vl, worker_noncash_income
    from nk.ipn.other import ipn_ip_general_3vl, ipn_ip_general
    # ст. 361 п. 1-2
    assert is_tax_agent_3vl('ip') is True and is_tax_agent_3vl('individual') is False
    assert is_tax_agent_3vl() is UNKNOWN and is_tax_agent_3vl(None) is UNKNOWN
    with pytest.raises(ValueError):
        is_tax_agent_3vl('нечто')
    # ст. 372 п. 3 последний абзац и п. 4: имущество 100 000 при НДС 16%
    assert worker_noncash_income_3vl(100000.0, receivable_created=False, vat_applies=True) == pytest.approx(116000.0)
    assert worker_noncash_income_3vl(100000.0, receivable_created=False, vat_applies=False) == 100000.0
    assert worker_noncash_income_3vl(100000.0, receivable_created=True) == 0.0
    assert worker_noncash_income_3vl(100000.0, receivable_created=False) is UNKNOWN
    assert worker_noncash_income_3vl(100000.0, vat_applies=True) is UNKNOWN
    # имущества и работ нет, акциза нет: оба факта не влияют
    assert worker_noncash_income_3vl(0.0, goods_book_value=50000.0, goods_sold_price=20000.0) == 30000.0
    assert worker_noncash_income_3vl(0.0, goods_book_value=50000.0, goods_sold_price=20000.0) == worker_noncash_income(
        0.0, goods_book_value=50000.0, goods_sold_price=20000.0)
    # получен долг: пп. 1)-3) не применяются при любом значении НДС
    assert worker_noncash_income_3vl(100000.0, receivable_created=True, debt_forgiven=7.0) == 7.0
    # ст. 363 пп. 4): КФХ
    assert ipn_ip_general_3vl(0.0) == 0.0
    assert ipn_ip_general_3vl(1000000.0, is_farm=False) == ipn_ip_general(1000000.0) == 100000.0
    assert ipn_ip_general_3vl(1000000.0, farm_agri_share=0.5, is_farm=True) == pytest.approx(65000.0)
    assert ipn_ip_general_3vl(1000000.0, farm_agri_share=0.0, is_farm=True) == 100000.0
    assert ipn_ip_general_3vl(1000000.0, farm_agri_share=0.0) == 100000.0
    assert ipn_ip_general_3vl(1000000.0) is UNKNOWN
    assert ipn_ip_general_3vl(1000000.0, farm_agri_share=0.5) is UNKNOWN
    assert ipn_ip_general_3vl(1000000.0, is_farm=True) is UNKNOWN


def test_461_464_465_unknown_part17():
    from nk.nds.turnover_size import (excise_in_turnover_3vl, adjust_turnover_3vl, doubtful_claim_reduction_3vl,
                                      excise_in_turnover, adjust_turnover, doubtful_claim_reduction)
    # ст. 461 п. 3
    assert excise_in_turnover_3vl(1000.0, True) == 0.0 == excise_in_turnover(1000.0, True)
    assert excise_in_turnover_3vl(1000.0, False) == 1000.0
    assert excise_in_turnover_3vl(1000.0) is UNKNOWN
    assert excise_in_turnover_3vl(0.0) == 0.0
    # ст. 464
    assert adjust_turnover_3vl(1000.0, -300.0, 'price_change', True, False) == -300.0 == adjust_turnover(1000.0, -300.0, 'price_change')
    assert adjust_turnover_3vl(1000.0, -3000.0, 'discount', True, False) == -1000.0
    assert adjust_turnover_3vl(1000.0, -300.0, 'discount', False) == 0.0
    assert adjust_turnover_3vl(1000.0, -300.0, 'discount', UNKNOWN, True) == 0.0
    assert adjust_turnover_3vl(1000.0, -300.0, 'discount') is UNKNOWN
    assert adjust_turnover_3vl(1000.0, -300.0, 'discount', True) is UNKNOWN
    assert adjust_turnover_3vl(1000.0, -300.0, 'discount', True, False) == -300.0    # реимпорт не нужен для причины не «return»
    assert adjust_turnover_3vl(1000.0, -300.0, 'return', True, False) is UNKNOWN
    assert adjust_turnover_3vl(1000.0, -300.0, 'return', True, False, True) == 0.0
    assert adjust_turnover_3vl(1000.0, -300.0, 'return', True, False, False) == -300.0
    assert adjust_turnover_3vl(1000.0, 0.0, 'return') == 0.0
    # ст. 465: требование 500 000, ранее отражённый оборот 400 000
    assert doubtful_claim_reduction_3vl(500000.0, 400000.0, 3, False, False, True) == 400000.0 == doubtful_claim_reduction(500000.0, 400000.0, 3.0)
    assert doubtful_claim_reduction_3vl(500000.0, 400000.0, 2, False, False, True) == 0.0
    assert doubtful_claim_reduction_3vl(500000.0, 400000.0, 3, False, False, False) == 0.0
    assert doubtful_claim_reduction_3vl(500000.0, 400000.0, 3, False, False) is UNKNOWN
    assert doubtful_claim_reduction_3vl(500000.0, 400000.0, UNKNOWN, True, False, True) == 400000.0
    assert doubtful_claim_reduction_3vl(500000.0, 400000.0, UNKNOWN, False, False, True) is UNKNOWN
    assert doubtful_claim_reduction_3vl(500000.0, 400000.0) is UNKNOWN
    assert doubtful_claim_reduction_3vl(0.0, 400000.0) == 0.0


def test_447_483_484_unknown_part18():
    from nk.nds.payers import is_vat_payer_3vl, is_vat_payer
    from nk.nds.credit import (exclusion_applies_3vl, exclusion_applies, spoilage_adjustment_applies_3vl, spoilage_adjustment_applies)
    # ст. 447 п. 1, 3
    assert is_vat_payer_3vl(registered=True) is True
    assert is_vat_payer_3vl(False, False, False) is False == is_vat_payer()
    assert is_vat_payer_3vl(False, True) is True
    assert is_vat_payer_3vl(False, False) is UNKNOWN
    assert is_vat_payer_3vl() is UNKNOWN
    # ст. 483 п. 1
    for c in (1, 2, 3):
        assert exclusion_applies_3vl(c) is True
    assert exclusion_applies_3vl(4) is UNKNOWN
    assert exclusion_applies_3vl(4, True) is False == exclusion_applies(4, True)
    assert exclusion_applies_3vl(4, False) is True
    with pytest.raises(ValueError):
        exclusion_applies_3vl(5)
    # ст. 484 п. 2 пп. 2)
    assert spoilage_adjustment_applies_3vl(False, False, True, False, False) is True == spoilage_adjustment_applies()
    assert spoilage_adjustment_applies_3vl(within_natural_loss_norm=True) is False
    assert spoilage_adjustment_applies_3vl(True, False, True, False, False) is False == spoilage_adjustment_applies(True, documents_ok=True)
    assert spoilage_adjustment_applies_3vl(True, False, UNKNOWN, False, False) is UNKNOWN
    assert spoilage_adjustment_applies_3vl(True, False, False, False, False) is True
    assert spoilage_adjustment_applies_3vl(False, True, True, False, True) is True
    assert spoilage_adjustment_applies_3vl(False, True, True, False, False) is False
    assert spoilage_adjustment_applies_3vl(False, True, True, False, UNKNOWN) is UNKNOWN
    assert spoilage_adjustment_applies_3vl() is UNKNOWN


def test_480_482_unknown_part19():
    from nk.nds.credit import credit_allowed_basic, credit_allowed_basic_3vl, not_credited_reasons, not_credited_reasons_3vl
    # НДС 160 000: все условия известны и выполнены, результат как у обычной функции
    assert credit_allowed_basic_3vl(160000, True, True, 'invoice', True, True, True) == credit_allowed_basic(160000, True, True, 'invoice') == 160000
    # поставщик не плательщик на дату выписки: 0 при любых прочих неизвестных
    assert credit_allowed_basic_3vl(160000, UNKNOWN, UNKNOWN, 'invoice', False, True, UNKNOWN) == 0.0
    # отметка в системе не задана, остальное хорошо: неизвестно
    assert credit_allowed_basic_3vl(160000, True, True, 'invoice', True, True) is UNKNOWN
    # документ п. 7 (ГТД): условий поставщика нет
    assert credit_allowed_basic_3vl(160000, True, True, 'customs_declaration', marked_in_e_system=True) == 160000
    assert credit_allowed_basic_3vl(160000, True, True, 'receipt', True, True, True) == 0.0
    # ст. 482: наличные 5 000 000 > 1000 x 4325 = 4 325 000: причина 2.3; 4 000 000 нет; не задана: неясна
    allf = dict.fromkeys(['used_for_exempt_with_separate_accounting', 'invoice_defects', 'no_digital_signature', 'paper_invoice_violation',
                          'liquidation_fund', 'autonomous_education_target_contribution', 'commission_agent_for_principal', 'forwarder_for_client'], False)
    assert not_credited_reasons_3vl(cash_payment=5_000_000, **allf) == (['2.3'], [])
    assert not_credited_reasons_3vl(cash_payment=4_000_000, **allf) == ([], [])
    assert not_credited_reasons_3vl(**allf) == ([], ['2.3'])
    assert not_credited_reasons(cash_payment=5_000_000) == ['2.3']
    assert not_credited_reasons_3vl(cash_payment=0, **{**allf, 'invoice_defects': UNKNOWN}) == ([], ['2.2'])
    assert not_credited_reasons_3vl(cash_payment=0, **{**allf, 'invoice_defects': UNKNOWN, 'no_digital_signature': True}) == (['2.2'], [])


def test_481_484_unknown_part20():
    from nk.nds.credit import credit_period_date, credit_period_date_3vl, reduction_applies, reduction_applies_3vl
    U = UNKNOWN
    assert credit_period_date_3vl('domestic', receipt=date(2026, 3, 5)) == credit_period_date('domestic', receipt=date(2026, 3, 5))
    assert credit_period_date_3vl('domestic') is U
    assert credit_period_date_3vl('import_non_eaeu', release=None) is U
    assert credit_period_date_3vl('import_eaeu', payment=date(2026, 4, 1), import_period_end=U) is U
    assert credit_period_date_3vl('import_eaeu', payment=date(2026, 4, 1), import_period_end=date(2026, 3, 31)) == date(2026, 4, 20)
    with pytest.raises(ValueError):
        credit_period_date_3vl('x')
    assert reduction_applies_3vl(1, True) is False
    assert reduction_applies_3vl(1, False) is True and reduction_applies(1)
    assert reduction_applies_3vl(1) is U
    assert reduction_applies_3vl(2) is True
    with pytest.raises(ValueError):
        reduction_applies_3vl(99)


def test_467_unknown_part21():
    from nk.nds.zero_rate import export_is_zero_rate_3vl, export_is_zero_rate
    base = {'contract', 'declaration_with_marks', 'shipping_docs'}
    f = False
    assert export_is_zero_rate_3vl(f, base, f, f, f, f, f, f, f) is True == export_is_zero_rate(False, base)
    assert export_is_zero_rate_3vl(True, base, f, f, f, f, f, f, f) is False
    assert export_is_zero_rate_3vl(True) is False
    assert export_is_zero_rate_3vl(f, {'contract', 'shipping_docs'}, f, f, f, f, f, f, f) is False == export_is_zero_rate(False, {'contract', 'shipping_docs'})
    assert export_is_zero_rate_3vl(f, {'contract', 'shipping_docs'}, UNKNOWN, f, f, f, f, f, f) is UNKNOWN
    assert export_is_zero_rate_3vl(f, {'contract', 'shipping_docs'}, True, f, f, f, f, f, f) is True == export_is_zero_rate(False, {'contract', 'shipping_docs'}, True)
    assert export_is_zero_rate_3vl(f, {'contract'}, f, f, f, f, f, f, f) is False
    assert export_is_zero_rate_3vl(f, {'contract', 'declaration_with_marks'}, f, f, f, True, True, f, f) is True == export_is_zero_rate(False, {'contract', 'declaration_with_marks'}, False, False, False, True, True)
    assert export_is_zero_rate_3vl(f, {'contract', 'declaration_with_marks'}, f, f, f, True, f, f, f) is False
    assert export_is_zero_rate_3vl(f, base, f, True, f, f, f, f, f) is False
    assert export_is_zero_rate_3vl(f, base, f, True, UNKNOWN, f, f, f, f) is UNKNOWN
    assert export_is_zero_rate_3vl(f, base, f, f, f, f, f, f, True) is False
    assert export_is_zero_rate_3vl(f, base | {'periodic_change_decl'}, f, f, f, f, f, f, True) is True
    t = base | {'foreign_import_decl', 'foreign_change_decl', 'tolling_change_decl', 'tolling_decl'}
    assert export_is_zero_rate_3vl(f, t, f, f, f, f, f, True, f) is True == export_is_zero_rate(False, t, further_export_after_tolling=True)
    assert export_is_zero_rate_3vl(f, base, f, f, f, f, f, True, f) is False
    assert export_is_zero_rate_3vl(f, base, f, f, f, f, f, UNKNOWN, f) is UNKNOWN
    assert export_is_zero_rate_3vl(f, None, f, f, f, f, f, f, f) is UNKNOWN
    assert export_is_zero_rate_3vl() is UNKNOWN


def test_557_249_unknown_part22():
    from nk.social.contrib import social_tax, social_tax_3vl, ip_self_contrib, ip_self_contrib_3vl
    # доход 200 000: объект выше 14 МРП, признак найма не нужен
    assert social_tax_3vl(200000) == social_tax(200000)
    # доход 50 000: объект в диапазоне до 14 МРП, признак не задан: неизвестно; при заданном совпадает с обычной функцией
    assert social_tax_3vl(50000) is UNKNOWN
    assert social_tax_3vl(50000, True) == social_tax(50000, new_or_dismissed_month=True)
    assert social_tax_3vl(50000, False) == social_tax(50000, new_or_dismissed_month=False)
    # ИП: доход 50 000 ниже 1 МЗП (85 000), право не задано: ОПВ неизвестно, СО известно
    r = ip_self_contrib_3vl(50000)
    assert r['opv'] is UNKNOWN and r['so'] == 4250
    assert ip_self_contrib_3vl(50000, opv_min_mzp=True)['opv'] == 8500 and ip_self_contrib_3vl(50000, opv_min_mzp=False)['opv'] == 5000
    assert ip_self_contrib_3vl(200000)['opv'] == 20000
def test_468_469_472_478_unknown_part23():
    from nk.nds.zero_rate import (intl_transport_kind_3vl, aircraft_fuel_is_zero_rate_3vl, refined_gold_is_zero_rate_3vl,
                                  aircraft_fuel_is_zero_rate, refined_gold_is_zero_rate)
    from nk.nds.exempt_list import finance_lease_payments_exempt_3vl
    assert intl_transport_kind_3vl(True, False, False, False, True) is True
    assert intl_transport_kind_3vl(True, False, False, False, False) is False
    assert intl_transport_kind_3vl(False, False, False, False, True) is False
    assert intl_transport_kind_3vl(True, unified_docs=UNKNOWN) is UNKNOWN
    assert intl_transport_kind_3vl(unified_docs=True) is UNKNOWN
    d = {'contract', 'fuel_order', 'payment_doc'}
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, d, True, False, False) is True == aircraft_fuel_is_zero_rate('airport', True, True, d)
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, d - {'payment_doc'}, True, False, False) is False
    assert aircraft_fuel_is_zero_rate_3vl('port', True, True) is False
    assert aircraft_fuel_is_zero_rate_3vl('airport', False) is False
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, None) is UNKNOWN
    assert aircraft_fuel_is_zero_rate_3vl(None, True, True, d, True, False, False) is UNKNOWN
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, d, UNKNOWN, False, False) is True
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, d - {'contract'}, UNKNOWN, False, False) is False
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, (d - {'contract'}) | {'request'}, UNKNOWN, False, False) is UNKNOWN
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, {'request', 'fuel_order', 'payment_doc'}, False, False, False) is True
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, {'request', 'fuel_order', 'payment_doc'}, False, True, False) is False
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, {'request', 'fuel_order', 'payment_doc'}, False, True, False, reading='B') is True == aircraft_fuel_is_zero_rate('airport', True, True, {'request', 'fuel_order', 'payment_doc'}, False, True, False, 'B')
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, {'contract', 'payment_doc'}, True, False, True) is False
    assert aircraft_fuel_is_zero_rate_3vl('airport', True, True, {'contract', 'payment_doc', 'aviation_conclusion'}, True, False, True) is True
    assert refined_gold_is_zero_rate_3vl(True, True, True, True) is True == refined_gold_is_zero_rate(True, True, True)
    assert refined_gold_is_zero_rate_3vl(True, True, True) is UNKNOWN
    assert refined_gold_is_zero_rate_3vl(False, True, True, True) is False
    assert refined_gold_is_zero_rate_3vl(False, True, True, True, True, 'B') is True
    assert refined_gold_is_zero_rate_3vl(False, True, True, True, UNKNOWN, 'B') is UNKNOWN
    assert refined_gold_is_zero_rate_3vl(True, False, UNKNOWN, UNKNOWN) is False
    assert finance_lease_payments_exempt_3vl(True, True, False) is True
    assert finance_lease_payments_exempt_3vl(True, False, False) is False
    assert finance_lease_payments_exempt_3vl(False) is False
    assert finance_lease_payments_exempt_3vl(True, None, False) is UNKNOWN
    assert finance_lease_payments_exempt_3vl() is UNKNOWN


def test_474_unknown_part26():
    """М-1 часть 26 (исполнитель 5): НК ст. 474. При всех заданных фактах is_exempt_3vl совпадает с is_exempt; известный исход
    не меняется ни при каком доопределении неизвестных; UNKNOWN только когда доопределения дают разные исходы (лишних UNKNOWN нет)."""
    import itertools
    from nk.nds.exempt import is_exempt, is_exempt_3vl, disabled_employer_exempt_3vl, _SPEC_KEYS, SUNSET
    ok = [(12, 20, 60, 100)] * 5
    bad_old = [(1, 20, 1, 100)] + [(12, 20, 60, 100)] * 5      # первый период (начало долгосрочного контракта) не выполняет условия
    assert disabled_employer_exempt_3vl(ok, False, True, False) is True
    assert disabled_employer_exempt_3vl(ok, True) is False                 # ч. 4: подакцизные
    assert disabled_employer_exempt_3vl(ok) is UNKNOWN
    assert disabled_employer_exempt_3vl(None, False, True, False) is UNKNOWN
    assert disabled_employer_exempt_3vl(bad_old, False, True, UNKNOWN) is UNKNOWN   # ч. 5 решает исход
    assert disabled_employer_exempt_3vl(bad_old, False, True, False) is True
    assert disabled_employer_exempt_3vl(bad_old, False, True, True) is False
    assert is_exempt_3vl(14) is UNKNOWN                                        # место и условие не заданы
    assert is_exempt_3vl(14, place_in_kz=False) is False
    assert is_exempt_3vl(14, place_in_kz=True, condition_met=True) is True
    k = next(iter(SUNSET))
    assert is_exempt_3vl(k, SUNSET[k]) is False                                # срок подпункта истёк (ст. 848 п. 2)

    def bools(n):
        return itertools.product([True, False, UNKNOWN], repeat=n)

    def completions(vals):
        return itertools.product(*[[True, False] if v is UNKNOWN else [v] for v in vals])

    checked = 0
    for kind, keys in list(_SPEC_KEYS.items()) + [(14, ('condition_met',))]:
        keys = sorted(keys - {'seller_role'}) if isinstance(keys, set) else list(keys)
        roles = ['producer', 'representative', 'other', UNKNOWN] if kind == 40 else [None]
        for role in roles:
            for place, *vals in bools(1 + len(keys)):
                c = dict(zip(keys, vals))
                if kind == 40:
                    c['seller_role'] = role
                got = is_exempt_3vl(kind, 2026, place, **c)
                outs = set()
                for comp in completions([place] + vals):
                    for r in (['producer', 'representative', 'other'] if role is UNKNOWN else [role]):
                        cc = dict(zip(keys, comp[1:]))
                        if kind == 40:
                            cc['seller_role'] = r
                        outs.add(is_exempt(kind, 2026, comp[0], **cc))
                assert (got is UNKNOWN) == (len(outs) == 2), (kind, role, place, vals, got, outs)
                if got is not UNKNOWN:
                    assert outs == {got}, (kind, role, place, vals, got, outs)
                checked += 1
    for series in (ok, bad_old, [(5, 20, 60, 100)] * 5, ok[:3]):
        for place, exc, part, lt in bools(4):
            got = is_exempt_3vl(7, 2026, place, periods=series, excise_goods=exc, with_disabled_participation=part, long_term_contract=lt)
            outs = {is_exempt(7, 2026, p, periods=series, excise_goods=e, with_disabled_participation=w, long_term_contract=l)
                    for p, e, w, l in completions([place, exc, part, lt])}
            assert (got is UNKNOWN) == (len(outs) == 2) and (got is UNKNOWN or outs == {got}), (series, place, exc, part, lt, got, outs)
            checked += 1
    assert checked > 700
def test_480_e4_13_unknown_media_register_mark():
    """Е4-13 (аудит 5, запуск 12): НК ст. 480 п. 6 пп. 3), п. 7 пп. 3), п. 8."""
    from nk.nds.credit import credit_allowed_basic, credit_allowed_basic_3vl
    # (1) налоговый регистр п. 7 пп. 3): без подтверждения, собственности и признака реорганизации исход не известен
    assert credit_allowed_basic_3vl(100.0, True, True, 'tax_register', marked_in_e_system=True) is UNKNOWN
    assert credit_allowed_basic_3vl(100.0, True, True, 'tax_register', register_confirmed=True, owned_at_registration=True,
                                    reorganization_new_entity=False) == 100.0
    assert credit_allowed_basic_3vl(100.0, True, True, 'tax_register', reorganization_new_entity=True) == 0.0
    assert credit_allowed_basic(100.0, True, True, 'tax_register', reorganization_new_entity=True) == 0.0
    # (2) СМИ п. 6 пп. 3): часть, приходящаяся на полученные в периоде издания
    assert credit_allowed_basic_3vl(100.0, True, True, 'media_invoice', True, True, True) is UNKNOWN
    assert credit_allowed_basic_3vl(100.0, True, True, 'media_invoice', True, True, True, media_vat_received_in_period=30.0) == 30.0
    assert credit_allowed_basic(100.0, True, True, 'media_invoice', media_vat_received_in_period=30.0) == 30.0
    # (3) п. 8: отметка только по электронному счёту-фактуре
    assert credit_allowed_basic(100, True, True, 'customs_declaration', marked_in_e_system=False) == 100
    assert credit_allowed_basic_3vl(100.0, True, True, 'customs_declaration') == 100.0
    assert credit_allowed_basic_3vl(100.0, True, True, 'ticket', True, True) == 100.0                 # билет: отметка не нужна
    assert credit_allowed_basic(100, True, True, 'invoice', marked_in_e_system=False) == 0             # электронный счёт-фактура без отметки
    assert credit_allowed_basic(100, True, True, 'invoice', marked_in_e_system=False, electronic_invoice=False) == 100
    assert credit_allowed_basic_3vl(100.0, True, True, 'invoice', True, True, False, electronic_invoice=False) == 100.0
    assert credit_allowed_basic_3vl(100.0, True, True, 'invoice', True, True, False) is UNKNOWN       # форма счёта не задана
    assert credit_allowed_basic_3vl(100.0, True, True, 'nonresident_services_invoice', marked_in_e_system=False) == 0.0


def test_e4_16_nds_turnover_offset_unknown():
    """Е4-16 пп. 6), 7) (исполнитель 5): turnover_class_3vl (НК ст. 449-450), offset_method_applies_3vl (ст. 508-509).
    Перебор: при всех заданных фактах совпадает со старой функцией; известный исход устойчив ко всем доопределениям; UNKNOWN только при разных исходах."""
    import itertools
    from nk.nds.payers import turnover_class, turnover_class_3vl
    from nk.nds.payment import offset_method_applies, offset_method_applies_3vl, OFFSET_GOODS
    assert turnover_class_3vl('sale') is UNKNOWN                      # место и освобождение не заданы
    assert turnover_class_3vl('sale', place_in_kz=False) == 'non_taxable'
    # было 'taxable'; по норме место реализации и освобождение по ст. 474 решают (ст. 454 п. 1, п. 3 пп. 1)), не заданы: UNKNOWN
    assert turnover_class_3vl('nonresident_purchase') is UNKNOWN
    assert turnover_class_3vl('nonresident_purchase', place_in_kz=True, exempt=False) == 'taxable'
    assert turnover_class_3vl('sale', True, False, False, False, False, leasing_exempt_condition_213_failed=False) == 'taxable'
    assert turnover_class_3vl('remaining_goods', goods_under_474=True) == 'non_taxable'
    assert turnover_class_3vl('remaining_goods', goods_under_474=False, nds_credited_on_purchase=True, reorganized_into_payers=True) is UNKNOWN  # форма реорганизации решает
    assert offset_method_applies_3vl('aircraft') is UNKNOWN
    assert offset_method_applies_3vl('aircraft', importer_is_payer=False) is False
    # было True; по норме международный финансовый лизинг исключён и в пп. 1) (ст. 508 п. 2 пп. 1)): international_lease не задан: UNKNOWN
    assert offset_method_applies_3vl('aircraft', True, False, in_government_list=True) is UNKNOWN
    assert offset_method_applies_3vl('aircraft', True, False, in_government_list=True, international_lease=False) is True
    assert offset_method_applies_3vl('aircraft', True, True, True, in_government_list=True, international_lease=True) is False
    with pytest.raises(ValueError):
        offset_method_applies_3vl('yacht')
    U = [True, False, UNKNOWN]
    forms = ['merger', 'division', UNKNOWN]
    n = 0
    for kind in ('sale', 'remaining_goods'):
        for vals in itertools.product(U, U, U, U, U, U, U, U, forms, U):
            names = ['place_in_kz', 'exempt', 'special_regime', 'gambling', 'lottery', 'goods_under_474', 'nds_credited_on_purchase',
                     'reorganized_into_payers', 'reorganization_form', 'leasing_exempt_condition_213_failed']
            got = turnover_class_3vl(kind, **dict(zip(names, vals)))
            doms = [([True, False] if v is UNKNOWN else [v]) if nm != 'reorganization_form' else
                    (['merger', 'accession', 'division', 'separation'] if v is UNKNOWN else [v]) for nm, v in zip(names, vals)]
            outs = {turnover_class(kind, **dict(zip(names, c))) for c in itertools.product(*doms)}
            assert (got is UNKNOWN) == (len(outs) > 1) and (got is UNKNOWN or outs == {got})
            n += 1
    for good in sorted(OFFSET_GOODS):
        for vals in itertools.product(U, repeat=6):
            got = offset_method_applies_3vl(good, *vals)
            outs = {offset_method_applies(good, *c) for c in itertools.product(*[[True, False] if v is UNKNOWN else [v] for v in vals])}
            assert (got is UNKNOWN) == (len(outs) > 1) and (got is UNKNOWN or outs == {got})
            n += 1
    assert n > 100000
