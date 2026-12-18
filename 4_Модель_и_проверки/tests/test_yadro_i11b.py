"""Задание I11b: правки ядра по возвратам аудиторов узкого перепрогона (КПН, нерезиденты, НДС, администрирование; запись docs/v5/yadro/i11b.md).

Ожидаемые значения выписаны по тексту норм (sources/), функцию с тем же умолчанием для получения ожидаемого не вызываем."""
from datetime import date

import pytest


# --- 1. НК ст. 245 п. 1 пп. 3): compensation_income ---

def test_i11b_1_compensation_income_strahovaya_vyplata_245_pp3():
    import nk.kpn.income_items as I
    # НК ст. 245 п. 1 пп. 3) (sources/nk/st_0245.txt:5): «суммы компенсации ущерба, выплаченные страхователю ... за исключением страховых выплат
    # при утрате, порче застрахованных фиксированных активов»: страховая выплата 1 000 000 за утраченный застрахованный фиксированный актив: 0
    assert I.compensation_income(1_000_000, True, True, None) == 0
    assert I.compensation_income(1_000_000, False, True, None) == 0          # условия о вычете в пп. 3) нет
    # страховая выплата при порче застрахованных запасов (не фиксированный актив): пп. 3) без исключения, доход 1 000 000
    assert I.compensation_income(1_000_000, True, True, None, insured_fixed_asset=False) == 1_000_000
    # страховая выплата под «другими компенсациями» пп. 6) (st_0245.txt:8): противоречивый вход, а не молча 1 000 000
    with pytest.raises(ValueError):
        I.compensation_income(1_000_000, True, True, 6)
    # сохранение (строки аудитора «совпало»)
    assert I.compensation_income(1_000_000, True, False, None) == 1_000_000
    assert I.compensation_income(1_000_000, False, False, 2) == 1_000_000
    assert I.compensation_income(1_000_000, False, False, 1) == 0
    assert I.compensation_income(1_000_000, True, True, 3) == 0
    assert I.compensation_income(1_000_000, True, True, 3, insured_fixed_asset=False) == 1_000_000
    with pytest.raises(ValueError):
        I.compensation_income(1_000_000, False, False, None)                   # пп. 2), 3): 1 000 000, пп. 1), 4)-6): 0


# --- 2. НК ст. 320 п. 4 ч. 1: former_bank_forgiveness_not_income ---

FULL_320 = {k: True for k in ('issued_before_2009_10_01', 'in_list_2019', 'within_list_amount', 'has_required_document',
                              'credit_bureau', 'primary_doc', 'credit_register', 'not_insider')}


def test_i11b_2_former_bank_interest_before_2013_320_p4():
    from nk.kpn2.provisions import former_bank_forgiveness_not_income as f
    # НК ст. 320 п. 4 ч. 1 (sources/nk/st_0320.txt:29-32): «в случае прощения долга по кредиту (займу), состоящего из: задолженности по основному
    # долгу; задолженности по вознаграждению, начисленному после 31 декабря 2012 года; задолженности, связанной с кредитом (займом)»: вознаграждение,
    # начисленное до 01.01.2013, частью первой не названо: в варианте А не освобождено (False), а не отказ
    assert f({}, 2026, 'A', 'interest_before_2013') is False
    assert f(FULL_320, 2026, 'A', 'interest_before_2013') is False
    # часть вторая (строка 33): «прощения долга по кредиту (займу) ... при одновременном выполнении следующих условий»: состав долга не ограничен
    assert f(FULL_320, 2026, 'B', 'interest_before_2013') is True
    assert f({}, 2026, 'B', 'interest_before_2013') is False
    # сохранение: основной долг по варианту А освобождён, посторонний вид ValueError
    assert f({}, 2026, 'A', 'principal') is True
    with pytest.raises(ValueError):
        f({}, 2026, 'A', 'xyz')


# --- 3. НК ст. 308 п. 1, 3: transfer_to_continuing_contracts ---

def test_i11b_3_odin_prodolzhayushchiy_kontrakt_308():
    import nk.kpn2.subsoil_balances as b
    # НК ст. 308 п. 1 (sources/nk/st_0308.txt:2): баланс «переносится на продолжающий (продолжающие) контракт (контракты)»; п. 3 (строка 8):
    # распределение по запасам только «в случае заключения недропользователем нескольких продолжающих контрактов»: один контракт, перенос 100 %
    # баланса 1 000 000: 1 000 000 (запасы не нужны)
    assert b.transfer_to_continuing_contracts(1_000_000, 1.0, [0]) == [1_000_000]
    assert b.transfer_to_continuing_contracts(1_000_000, 0.4, [500]) == [400_000]      # п. 2: «в части» 40 %
    # сохранение: два контракта по удельному весу запасов 3/4 и 1/4; нулевой общий объём при нескольких контрактах ValueError
    assert b.transfer_to_continuing_contracts(1_000_000, 1.0, [300, 100]) == [750_000, 250_000]
    with pytest.raises(ValueError):
        b.transfer_to_continuing_contracts(1_000_000, 1.0, [0, 0])


# --- 4. НК ст. 683 п. 7: is_tax_agent (nk/nonres/withholding.py) ---

def test_i11b_4_is_tax_agent_vne_perechnya_683_p7():
    import nk.nonres.withholding as w
    # НК ст. 683 п. 7 (sources/nk/st_0683.txt:15-23) перечисляет агентов пп. 1)-7); опечатка в виде плательщика, тексте или налоге не даёт ответа молча
    for kw in (dict(payer='xyz'), dict(payer='resident_legal_entity', text='eng'), dict(payer='resident_branch', branch_designated_by_resident=True, tax='НДС')):
        with pytest.raises(ValueError):
            w.is_tax_agent(**kw)
    # сохранение: пп. 4) «юридическое лицо – резидента» агент; нерезидент без присутствия не агент; подразделение по ИПН при решении резидента агент
    assert w.is_tax_agent('resident_legal_entity') is True
    assert w.is_tax_agent('nonresident_without_presence') is False
    assert w.is_tax_agent('resident_branch', branch_designated_by_resident=True, tax='ИПН') is True


# --- 5. НК ст. 832, Р3.9-178: credit_period_date ---

def test_i11b_5_credit_period_car_data_vypiski_832():
    import nk.nds.credit as C
    # НК ст. 832 (sources/nk/st_0832.txt:2): «если дата получения легкового автомобиля ... или дата выписки счета-фактуры по его приобретению
    # приходится на период с 1 января 2026 года, то сумма налога ... относится в зачет в 2026 году»: получение 01.01.2027, выписка 30.12.2026:
    # дата выписки в 2026 году, зачёт в 2026 году (по ней) при обоих прочтениях Р3.9-178
    for r in ('A', 'B'):
        assert C.credit_period_date('domestic', receipt=date(2027, 1, 1), invoice_issue=date(2026, 12, 30),
                                    passenger_car_fixed_asset=True, reading_178=r) == date(2026, 12, 30)
    # получение 20.12.2025, выписка 10.01.2026: дата выписки с 01.01.2026: зачёт в 2026 году
    assert C.credit_period_date('domestic', receipt=date(2025, 12, 20), invoice_issue=date(2026, 1, 10),
                                passenger_car_fixed_asset=True) == date(2026, 1, 10)
    # сохранение: обе даты в 2027 году: А общие правила (дата получения), Б 31.12.2026 (допущение: день 2026 года норма не называет)
    d = date(2027, 3, 15)
    assert C.credit_period_date('domestic', receipt=d, invoice_issue=d, passenger_car_fixed_asset=True, reading_178='A') == d
    assert C.credit_period_date('domestic', receipt=d, passenger_car_fixed_asset=True, reading_178='B') == date(2026, 12, 31)
    assert C.credit_period_date('domestic', receipt=date(2026, 5, 1), passenger_car_fixed_asset=True) == date(2026, 5, 1)
    # не автомобиль: дата выписки не влияет (ст. 481 п. 1)
    assert C.credit_period_date('domestic', receipt=date(2027, 1, 1), invoice_issue=date(2026, 12, 30)) == date(2027, 1, 1)


# --- 6. НК ст. 348 п. 1 пп. 5), ст. 331 п. 1-3: advance_payer(disabled_reading), развилка Р3.9-К348-1 ---

def test_i11b_6_advance_payer_organizaciya_lic_s_invalidnostyu_331():
    import nk.kpn.payment as P
    # НК ст. 348 п. 1 пп. 5) (sources/nk/st_0348.txt:7): «организации лиц с инвалидностью, соответствующие условиям статьи 331»; ст. 331 п. 1
    # (st_0331.txt:2-4) 51 % численности и 51 % фонда оплаты; п. 2 (строки 8-10) «при соблюдении следующих условий»: 90 % доходов с участием лиц с
    # инвалидностью, нет работы в других таких организациях; п. 3 (строки 12-13) размеры уменьшения (от 3 работников), не условие.
    # Организация: 2 из 3 работников (67 %), фонд 60 / 100 (60 %) в отчётном и предшествующем периодах, доля доходов 0,95, СГД 3 млрд выше
    # порога 600 000 МРП
    org = dict(avg_disabled=2, avg_workers=3, disabled_wage=60, total_wage=100, prev=(2, 3, 60, 100), income_share_participation=0.95,
               double_employment=False, disabled_count=2)
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=org) is False                         # вариант А (п. 1 и 2): не плательщик
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=org, disabled_reading='p1') is False  # вариант Б (только п. 1)
    # п. 2 не выполнен (доля 0,5): по А плательщик, по Б нет
    org_p2 = dict(org, income_share_participation=0.5)
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=org_p2) is True
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=org_p2, disabled_reading='p1') is False
    # п. 1 не выполнен (1 из 3): плательщик при обоих
    for r in ('all', 'p1'):
        assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(org, avg_disabled=1), disabled_reading=r) is True
    # сохранение: 3 работника с инвалидностью при выполненных условиях: не плательщик
    assert P.advance_payer(3_000_000_000, 3692, disabled_org=dict(org, disabled_count=3)) is False


# --- 7. НК ст. 282 п. 1 и п. 4: small_balance_deduction(reading_282_p1), развилка Р3.9-К282 ---

def test_i11b_7_small_balance_vybytie_gruppy_I_282():
    from nk.kpn.fixed_assets import small_balance_deduction as f
    # НК ст. 282 п. 1 (sources/nk/st_0282.txt:2-3): при выбытии объекта группы I баланс «признается результатом от выбытия», «сумма корректировки не
    # подлежит вычету»; п. 4 (строка 6): вправе вычесть баланс объекта группы I, «меньшую, чем 300-кратный размер» МРП (300 x 4 325 = 1 297 500).
    # Баланс 1 000 000, объект выбыл: А (п. 1 специальный) 0; Б (п. 4 без оговорки о выбытии) 1 000 000
    assert f(1_000_000, disposed_group1=True) == 0
    assert f(1_000_000, disposed_group1=True, reading_282_p1='B') == 1_000_000
    assert f(1_297_500, disposed_group1=True, reading_282_p1='B') == 0            # «меньшую»: ровно 300 МРП не меньше
    with pytest.raises(ValueError):
        f(1_000_000, reading_282_p1='C')
    # сохранение: без выбытия вычет малого баланса; безвозмездная передача по Р3.9-A56
    assert f(1_000_000) == 1_000_000
    assert f(1_000_000, gratuitous=True) == 0 and f(1_000_000, gratuitous=True, reading_282='B') == 1_000_000


# --- 8. НК ст. 121 п. 4, ст. 753 п. 3: подписной бонус, offset_or_refund_allowed(signing_bonus_p4_reading), развилка Р3.9-К121 ---

def test_i11b_8_podpisnoy_bonus_zapret_121_p4():
    from nk.admin.vat_refund import offset_or_refund_allowed as f
    # НК ст. 121 п. 4 (sources/nk/st_0121.txt:21): «Не подлежат зачету и возврату излишне уплаченная сумма налога, платы за пользование земельными
    # участками ... в период: ... приостановления представления налоговой отчетности ... налоговой проверки». Ст. 120 п. 3 пп. 4) снимает запрет
    # п. 3 для бонуса (аукцион недействителен), возврат допустим
    kw = dict(within_art_120_p3_p4_exception=True, operation='refund')
    assert f('signing_bonus', **kw) is True
    # вариант А (ст. 201 п. 1 пп. 1), st_0201.txt:3, 9: «налоги: ... специальные платежи и налоги недропользователей»): бонус «налог», в период
    # проверки возврата нет
    assert f('signing_bonus', suspended_reporting_or_audit=True, **kw) is False
    # вариант Б (ст. 753 п. 3, st_0753.txt:4-5: «Специальные платежи и налоги недропользователей включают: 1) подписной бонус»): бонус платёж,
    # п. 4 платежей не называет: возврат и в период проверки
    assert f('signing_bonus', suspended_reporting_or_audit=True, signing_bonus_p4_reading='B', **kw) is True
    # переключатель касается только бонуса: КПН в период проверки при Б тоже запрещён
    assert f('cit', suspended_reporting_or_audit=True, signing_bonus_p4_reading='B') is False
    with pytest.raises(ValueError):
        f('signing_bonus', signing_bonus_p4_reading='C', **kw)
    # сохранение: без случая ст. 120 возврата бонуса нет (п. 3) при обоих вариантах; сбор за проезд не налог: True
    for r in ('A', 'B'):
        assert f('signing_bonus', operation='refund', signing_bonus_p4_reading=r) is False
    assert f('road_transit_fee', suspended_reporting_or_audit=True, **kw) is True


# --- 9. НК ст. 351 п. 2 пп. 2), п. 3, ст. 682 п. 1 пп. 7): source_tax для нерезидента без постоянного учреждения ---

def test_i11b_9_source_tax_nerezident_bez_pu_351():
    from nk.kpn.source import source_tax
    # НК ст. 351 п. 1 (sources/nk/st_0351.txt:2) и п. 2 пп. 1) (строка 6): «если иное не предусмотрено пунктом 3»; п. 2 пп. 2) (строка 7, доходы
    # нерезидента без постоянного учреждения по ст. 679) такой оговорки не содержит; освобождения таких доходов даёт ст. 681. Вознаграждение по займу
    # 1 000 000 нерезиденту без ПУ, выплачено организации, осуществляющей отдельные виды банковских операций (п. 3 пп. 10)): ставка ст. 682 п. 1
    # пп. 7) (sources/nk/st_0682.txt:19) «вознаграждения по кредитам (займам), долговым ценным бумагам – 10 процентов»: 1 000 000 x 10 % = 100 000
    assert source_tax('remuneration', 1_000_000, exemption=10, recipient='nonresident', nonres_category='loan_or_debt_interest') == pytest.approx(100_000)
    # сохранение: резиденту то же вознаграждение освобождено п. 3 пп. 10): 0; без освобождения 15 % (ст. 352 п. 1): 150 000
    assert source_tax('remuneration', 1_000_000, exemption=10) == 0
    assert source_tax('remuneration', 1_000_000) == pytest.approx(150_000)
    assert source_tax('remuneration', 1_000_000, exemption=10, recipient='nonresident_pe') == 0     # п. 2 пп. 1): оговорка о п. 3 есть
    with pytest.raises(KeyError):
        source_tax('remuneration', 1_000_000, exemption=25, recipient='nonresident', nonres_category='loan_or_debt_interest')


# --- 10. Р3.9-К682: переключатель варианта Б (nk/nonres/rates.py::tax_at_source(treaty_reading)) ---

def test_i11b_10_k682_variant_b():
    from nk.nonres.rates import tax_at_source as t
    # НК ст. 682 п. 1 пп. 4) (sources/nk/st_0682.txt:6): «доходы от оказания услуг по международной перевозке – 5 процентов»; договор 10 %.
    # А («вправе применить», строка 31): min(1 000 000 x 5 %, 1 000 000 x 10 %) = 50 000; Б (ст. 22 п. 5, приоритет договора): 1 000 000 x 10 % = 100 000
    assert t('carriage', 1_000_000, treaty_rate=0.10) == pytest.approx(50_000)
    assert t('carriage', 1_000_000, treaty_rate=0.10, treaty_reading='B') == pytest.approx(100_000)
    # договор ниже Кодекса: оба варианта 3 %: 30 000; без договора переключатель не действует: 50 000
    assert t('carriage', 1_000_000, treaty_rate=0.03, treaty_reading='B') == pytest.approx(30_000)
    assert t('carriage', 1_000_000, treaty_reading='B') == pytest.approx(50_000)
    with pytest.raises(ValueError):
        t('carriage', 1_000_000, treaty_reading='C')


# --- 11. НК ст. 166 п. 3, 4, ст. 504: vat_audit_periods ---

def test_i11b_11_vat_audit_periods_kvartal_i_st129():
    from nk.admin.audit_proc import vat_audit_periods as f
    # НК ст. 504 (sources/nk/st_0504.txt:2): «Налоговым периодом по налогу на добавленную стоимость является календарный квартал»: заявление за март 2026
    # и контракт с ноября 2025 (ст. 166 п. 4 пп. 2), st_0166.txt:14-16): IV квартал 2025 и I квартал 2026, оба первым месяцем: [202510, 202601]
    assert f('application', 202603, start_period=202511) == [202510, 202601]
    assert 202601 in f('application', 202603, start_period=202511)
    # ст. 166 п. 4 (строка 14): «с целью подтверждения достоверности предъявленной к возврату суммы ... в соответствии со статьей 129»: требование без
    # права по ст. 129 (ст. 129 п. 1, art129_eligible=False): только период требования (п. 3 пп. 2)), II квартал 2026
    assert f('demand', demand_period=202605, start_period=202511, art129_eligible=False) == [202604]
    assert f('demand', demand_period=202605, start_period=202511) == [202510, 202601, 202604]
    # п. 3 пп. 3): два месяца одного квартала это один налоговый период
    assert f('demand', demand_period=202605, unchecked_periods=[202401, 202402]) == [202401, 202604]


# --- 11. НК ст. 129 п. 9 пп. 2): refund_deadline, вид 'art129_big_project' ---

def test_i11b_11_refund_deadline_st129_p9_pp2():
    from nk.admin.vat_refund import refund_deadline
    from nk.core.calendar import is_workday
    # НК ст. 129 п. 9 пп. 2) (sources/nk/st_0129.txt:28): «в течение пятидесяти пяти рабочих дней после истечения последней даты, установленной настоящим
    # Кодексом для представления в налоговый орган декларации по налогу»: декларация за II квартал 2026 года не позднее 15.08.2026 (суббота): с переносом
    # на 17.08.2026 (ст. 64 п. 2, Р2-4-21 вариант Б) 55 рабочих дней (31.08 и 26.10 выходные по закону «О праздниках»): 03.11.2026; без переноса 02.11.2026
    # (те же даты, что у ст. 128 п. 5 в tests/test_yadro_i6.py: формулировка одинаковая)
    assert refund_deadline('art129_big_project', date(2026, 8, 15), is_workday) == date(2026, 11, 3)
    assert refund_deadline('art129_big_project', date(2026, 8, 15), is_workday, reading_64='A') == date(2026, 11, 2)
    with pytest.raises(ValueError):
        refund_deadline('art129', date(2026, 8, 15), is_workday)


# --- 11. НК ст. 493 п. 9: invoice_on_time, перенос срока с нерабочего дня ---

def test_i11b_11_invoice_on_time_nerezident_perenos_493_p9():
    from nk.nds.invoice import invoice_on_time as f
    # НК ст. 493 п. 9 (sources/nk/st_0493.txt:26): счёт-фактура «выписывается покупателем после уплаты в бюджет налога ... за нерезидента ..., но не позднее
    # пяти календарных дней со дня такой уплаты»: уплата 06.07.2026, срок 11.07.2026 (суббота); по Р2-4-21 вариант Б (ст. 64 п. 2 ч. 2) перенос на
    # 13.07.2026 (понедельник), по варианту А без переноса
    pay, turn = date(2026, 7, 6), date(2026, 7, 1)
    assert f('nonresident_purchase', turn, date(2026, 7, 13), pay) is True
    assert f('nonresident_purchase', turn, date(2026, 7, 13), pay, reading='A') is False
    assert f('nonresident_purchase', turn, date(2026, 7, 11), pay, reading='A') is True
    assert f('nonresident_purchase', turn, date(2026, 7, 14), pay) is False
    assert f('nonresident_purchase', turn, date(2026, 7, 5), pay) is False          # до уплаты: «после уплаты»
