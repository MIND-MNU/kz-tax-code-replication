"""Правки ядра, задание I1: стыки между пачками (docs/v5/yadro/i1.md).
Ожидаемое считается по тексту нормы (формула и даты в комментариях), не вызовом той же функции."""
from datetime import date

import pytest


# --- 1. Перенос срока с нерабочего дня по умолчанию (НК ст. 64 п. 2 ч. 2, развилка Р2-4-21) ---
# ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7): «если последний день срока приходится на нерабочий день, то днем окончания установленного
# срока исполнения налогового обязательства считается ближайший следующий за таким днем рабочий день».

def test_i1_1_invoice_perenos_po_umolchaniyu():
    from nk.nds import invoice as I
    # ст. 493 п. 1: 15 дней; 31.01.2026 + 15 = 15.02.2026 (вс) -> 16.02.2026 (пн)
    assert I.invoice_on_time('regular', date(2026, 1, 31), date(2026, 2, 16))
    assert not I.invoice_on_time('regular', date(2026, 1, 31), date(2026, 2, 17))
    assert not I.invoice_on_time('regular', date(2026, 1, 31), date(2026, 2, 16), reading='A')    # переключатель без переноса
    # ст. 491 п. 4: 15 дней; 06.02.2026 + 15 = 21.02.2026 (сб) -> 23.02.2026 (пн)
    assert I.buyer_request_in_time(date(2026, 2, 6), date(2026, 2, 23), 'cash_register_receipt')
    assert not I.buyer_request_in_time(date(2026, 2, 6), date(2026, 2, 24), 'cash_register_receipt')
    assert not I.buyer_request_in_time(date(2026, 2, 6), date(2026, 2, 23), 'cash_register_receipt', reading='A')
    # вызывающий invoice_required передаёт тот же срок: чек ККМ, оборот 06.02.2026, требование 23.02.2026: счёт-фактура нужна
    assert I.invoice_required(True, kind='cash_register_receipt', turnover_date=date(2026, 2, 6), request_date=date(2026, 2, 23))
    # ст. 492 п. 1: 15 дней; 07.02.2026 + 15 = 22.02.2026 (вс) -> 23.02.2026 (пн)
    assert I.paper_entry_deadline('technical_errors', date(2026, 2, 7)) == date(2026, 2, 23)
    assert I.paper_entry_deadline('technical_errors', date(2026, 2, 7), reading='A') == date(2026, 2, 22)


def test_i1_1_nds_prior_period_payment_due():
    from nk.nds.payment import prior_period_payment_due
    # ст. 506 ч. 2: III квартал 2026, обычный срок 25.11.2026; ликвидационная декларация 01.10.2026 + 10 = 11.10.2026 (вс) -> 12.10.2026 (пн)
    assert prior_period_payment_due((2026, 3), date(2026, 10, 1)) == date(2026, 10, 12)
    assert prior_period_payment_due((2026, 3), date(2026, 10, 1), reading_2421='A') == date(2026, 10, 11)
    with pytest.raises(ValueError):
        prior_period_payment_due((2026, 3), date(2026, 10, 1), reading_2421='C')
    # сохранение: 10.05.2026 + 10 = 20.05.2026 (ср), раньше обычного срока 25.05.2026
    assert prior_period_payment_due((2026, 1), date(2026, 5, 10)) == date(2026, 5, 20)


def test_i1_1_property_legal_payment_dates():
    from nk.property.legal import payment_dates
    # ст. 593 п. 8: 31.03.2027 + 10 = 10.04.2027 (сб) -> 12.04.2027 (пн); п. 6: 25.02, 25.05, 25.08, 25.11.2026 рабочие (ср, пн, вт, ср)
    cur, final = payment_dates(2026)
    assert cur == [date(2026, 2, 25), date(2026, 5, 25), date(2026, 8, 25), date(2026, 11, 25)]
    assert final == date(2027, 4, 12)
    # 2028: 25.11.2028 (сб) -> 27.11.2028 (пн); 31.03.2029 + 10 = 10.04.2029 (вт)
    cur, final = payment_dates(2028)
    assert cur[3] == date(2028, 11, 27) and final == date(2029, 4, 10)
    assert payment_dates(2026, reading_2421='A')[1] == date(2027, 4, 10)
    with pytest.raises(ValueError):
        payment_dates(2026, reading_2421='C')


def test_i1_1_property_individual_payment_date():
    from nk.property.individual import payment_date
    # ст. 603 п. 7: 01.10.2028 (вс) -> 02.10.2028 (пн); 01.10.2027 (пт) без изменения
    assert payment_date(2027) == date(2028, 10, 2)
    assert payment_date(2026) == date(2027, 10, 1)
    assert payment_date(2027, reading_2421='A') == date(2028, 10, 1)
    with pytest.raises(ValueError):
        payment_date(2027, reading_2421='C')


# --- 2. opvr передаёт agent_exempt в opvr_rate (Соцкодекс ст. 248 п. 6 ч. 3) ---
# ст. 248 п. 6 ч. 3 (sources/social/st_0248.txt строка 26): «От уплаты обязательных пенсионных взносов работодателя ... освобождается агент за: ...»

def test_i1_2_opvr_agent_exempt():
    from nk.social.contrib import opvr
    assert opvr(500_000, agent_exempt=True) == 0.0
    assert opvr(50_000, payee_kind='self_employed', agent_exempt=True) == 0.0
    # сохранение: ст. 251 п. 1: 3,5% в 2026: 500 000 x 0,035 = 17 500; самозанятый ст. 101-1 п. 5: 1% x 50 000 = 500
    assert opvr(500_000) == pytest.approx(17_500)
    assert opvr(50_000, payee_kind='self_employed') == pytest.approx(500)
    # ст. 251 п. 2: не менее 1 МЗП (85 000): доход 40 000 -> 85 000 x 0,035 = 2 975; 2027: 4,5% x 500 000 = 22 500
    assert opvr(40_000) == pytest.approx(2_975)
    assert opvr(500_000, year=2027) == pytest.approx(22_500)


# --- 3. Доход самозанятого выше порога режима (НК ст. 718 п. 2 пп. 3)) ---
# ст. 718 п. 2 (sources/nk/st_0718.txt строки 3, 7): самозанятыми признаются лица, «доход которых за календарный месяц не превышает 300-кратный размер
# месячного расчетного показателя»: 300 x 4 325 = 1 297 500.

def test_i1_3_platform_vyshe_poroga():
    from nk.social.contrib import platform_executor_contrib
    with pytest.raises(ValueError):
        platform_executor_contrib(1_297_501)
    # ровно порог: режим есть, ОПВ 1% x 1 297 500 = 12 975 (Соцкодекс ст. 102-1 п. 3)
    assert platform_executor_contrib(1_297_500)['opv'] == pytest.approx(12_975)
    # прежнее прочтение остаётся переключателем: база обрезается порогом
    assert platform_executor_contrib(1_400_000, over_threshold='cap')['opv'] == pytest.approx(12_975)


def test_i1_3_soglasovannost_umolchanij():
    from nk.social.rules import self_employed_contrib
    from nk.regimes.core import self_employed_month
    with pytest.raises(ValueError):
        self_employed_contrib(1_297_501)
    assert self_employed_month(1_297_501)['eligible'] is False


# --- 4. Авансовый платёж после декларации при отрицательном КПН прошлого периода (НК ст. 350) ---
# ст. 350 п. 1 (sources/nk/st_0350.txt строка 2): авансовые платежи «уплачивают»; п. 5 (строка 12): «подлежат уплате в бюджет»;
# п. 4 (строка 10): «не могут иметь отрицательное значение». Отрицательной суммы к уплате норма не предписывает: 0.

def test_i1_4_advance_otricatelnyj_kpn():
    from nk.kpn.payment import advance_after_declaration
    assert advance_after_declaration(-120_000) == 0
    assert advance_after_declaration(-120_000, negative_prev_kpn='literal') == pytest.approx(-10_000)    # переключатель: -120 000 / 12
    # сохранение: ст. 350 п. 2 пп. 1): 1 200 000 / 12 = 100 000
    assert advance_after_declaration(1_200_000) == pytest.approx(100_000)


# --- 5. Игорный бизнес: месяц ввода или выбытия вне квартала, выбытие раньше ввода (НК ст. 608, ст. 609 п. 2) ---
# ст. 608 (sources/nk/st_0608.txt строка 2): «Налоговым периодом ... является календарный квартал»: месяц квартала 1..3.

def test_i1_5_gambling_quarter_tax_vhod():
    from nk.gambling.tax import quarter_tax
    for kw in (dict(commission=(4, 1)), dict(commission=(0, 10)), dict(retirement=(4, 10)), dict(retirement=(0, 1)),
               dict(commission=(3, 1), retirement=(2, 10)), dict(commission=(2, 20), retirement=(2, 10))):
        with pytest.raises(ValueError):
            quarter_tax('slot_machine', **kw)
    # сохранение: ст. 607 п. 1 пп. 2): автомат 60 МРП = 259 500 в месяц; ввод 10 числа 2-го месяца (до 15 включительно, полная ставка, ст. 609 п. 2):
    # 2 x 259 500 = 519 000; ввод и выбытие в одном месяце (1, 10)-(1, 20), вариант А: 1 + 1 - 1 = 1 ставка = 259 500
    assert quarter_tax('slot_machine', commission=(2, 10)) == pytest.approx(519_000)
    assert quarter_tax('slot_machine', 3, (1, 10), (1, 20)) == pytest.approx(259_500)


# --- 6. Ст. 841 доходит до расчёта имущественного дохода (НК ст. 382 п. 5, 6, ст. 841) ---
# ст. 841 пп. 1) (sources/nk/st_0841.txt строки 5-6): «один год и более с даты регистрации права собственности, произведенной до 1 января 2026 года;
# два года и более ... после 1 января 2026 года»; пп. 2) (строки 21-26): договор ДДУ или уступка до 1 января 2026 года: «два года и более».
# Приостановка «до 1 января 2028 года» (строка 2).

def test_i1_6_real_estate_gain_841():
    from nk.ipn.property import real_estate_gain
    D = date
    # жильё: регистрация 01.03.2025, продажа 01.03.2026: год владения; прирост 10 000 000 - 8 000 000 = 2 000 000
    assert real_estate_gain(10_000_000, 8_000_000, D(2025, 3, 1), D(2026, 3, 1)) == 2_000_000          # без флага: основной срок 2 года
    assert real_estate_gain(10_000_000, 8_000_000, D(2025, 3, 1), D(2026, 3, 1), transition_841=True) == 0
    # регистрация после 01.01.2026: два года и по ст. 841; 01.03.2026 - 02.03.2027 меньше двух лет
    assert real_estate_gain(10_000_000, 8_000_000, D(2026, 3, 1), D(2027, 3, 2), transition_841=True) == 2_000_000
    # земля под ИЖС (ст. 841 пп. 1), редакция пп. 4) п. 5 ст. 382): регистрация 10.05.2025, продажа 10.05.2026
    assert real_estate_gain(5_000_000, 3_000_000, D(2025, 5, 10), D(2026, 5, 10), kind='land_private', transition_841=True) == 0
    # регистрация ровно 01.01.2026 (Р2-4-20): 'A' как «после», 'B' как «до»; продажа 02.01.2027
    assert real_estate_gain(10_000_000, 8_000_000, D(2026, 1, 1), D(2027, 1, 2), transition_841=True) == 2_000_000
    assert real_estate_gain(10_000_000, 8_000_000, D(2026, 1, 1), D(2027, 1, 2), transition_841=True, boundary='B') == 0


def test_i1_6_ddu_841():
    from nk.ipn.gains import housing_exempt_ddu, ddu_assignment_exempt, housing_exempt_ddu_3vl, ddu_assignment_exempt_3vl
    D = date
    # ДДУ: договор 01.06.2024, продажа 01.06.2026: два года с договора до 2026 года (ст. 841 пп. 1), редакция пп. 2) п. 5 ст. 382)
    assert housing_exempt_ddu(None, D(2024, 6, 1), D(2026, 6, 1)) is False                     # основной срок 3 года
    assert housing_exempt_ddu(None, D(2024, 6, 1), D(2026, 6, 1), transition_841=True) is True
    assert housing_exempt_ddu_3vl(None, D(2024, 6, 1), D(2026, 6, 1), transition_841=True) is True
    # регистрация 01.02.2025, продажа 01.02.2026: один год
    assert housing_exempt_ddu(D(2025, 2, 1), None, D(2026, 2, 1), transition_841=True) is True
    # уступка: договор 01.03.2024, уступка 01.03.2026: два года (ст. 841 пп. 2))
    assert ddu_assignment_exempt(D(2024, 3, 1), D(2026, 3, 1)) is False
    assert ddu_assignment_exempt(D(2024, 3, 1), D(2026, 3, 1), transition_841=True) is True
    assert ddu_assignment_exempt_3vl(D(2024, 3, 1), D(2026, 3, 1), transition_841=True) is True
    # договор 01.02.2026 (после 01.01.2026): три года; уступка 31.12.2027: меньше трёх лет
    assert ddu_assignment_exempt(D(2026, 2, 1), D(2027, 12, 31), transition_841=True) is False


def test_i1_6_real_estate_gain_3vl_841():
    from nk.ipn.property import real_estate_gain_3vl
    assert real_estate_gain_3vl(10_000_000, 8_000_000, date(2025, 3, 1), date(2026, 3, 1), transition_841=True) == 0
    assert real_estate_gain_3vl(10_000_000, 8_000_000, date(2025, 3, 1), date(2026, 3, 1)) == 2_000_000


# --- 7. Невозвращённая возвратная тара: стоимость на какую дату (НК ст. 462 п. 14, развилка Р3.9-A79) ---
# ст. 462 п. 14 (sources/nk/st_0462.txt строка 51): «балансовая стоимость такой тары ... на дату ее возврата без учета переоценки и обесценения».
# Пример реестра: 1 000 000 на дату срока возврата 31 января, 880 000 на фактическую дату 31 марта.

def test_i1_7_unreturned_container_reading():
    from nk.nds.turnover_size import unreturned_container_size as f
    assert f(1_000_000) == 1_000_000                                         # 'A' по умолчанию: срок возврата по договору
    assert f(1_000_000, 'B', 880_000) == 880_000                             # 'B': фактическая дата возврата
    with pytest.raises(ValueError):
        f(1_000_000, 'B')                                                    # 'B': не возвращена совсем, оборот не определён
    with pytest.raises(ValueError):
        f(1_000_000, 'C')


# --- 8. Частная практика в пробах awkward_probes: ОПВ как у ИП (Соцкодекс ст. 248 п. 4 пп. 1), ст. 249 п. 1 пп. 2)) ---
# ст. 248 п. 4 пп. 1) (sources/social/st_0248.txt строка 15): самостоятельно уплачивают «лицами, занимающимися частной практикой, в свою пользу»;
# ст. 249 п. 1 пп. 2) (sources/social/st_0249.txt строки 5-8): 10% от дохода, определяемого лицом самостоятельно, не более 50 МЗП.

def test_i1_8_practice_probes_opv_ip(monkeypatch):
    import nk.ipn.worker as W
    from nk.analysis import awkward_probes as AP
    calls = []
    real = W.opv

    def spy(g, *a, **kw):
        calls.append(kw.get('payer', a[1] if len(a) > 1 else 'employee'))
        return real(g, *a, **kw)
    monkeypatch.setattr(W, 'opv', spy)
    rows = AP.practice_probes()
    assert calls.count('ip') == 6      # по одному вызову ОПВ лица частной практики на строку; 'employee' остаются у работника (withhold_year)
    # 100 МРП = 432 500 в месяц: ОПВ 10% = 43 250 (ниже 50 МЗП), за год 519 000; та же сумма, что у работника: числа проб не меняются
    assert real(432_500, payer='ip') == pytest.approx(43_250)
    assert [r['mrp_per_month'] for r in rows] == [1, 14, 25, 60, 100, 300]


# --- 9. Неизвестный вариант ЕП и ставка ОПВР после 2028 года ---

def test_i1_9_unified_payment_variant():
    from nk.regimes.core import unified_payment
    for v in ('E', 'a', 'G'):
        with pytest.raises(ValueError):
            unified_payment(100_000, variant=v)
    # сохранение: НК ст. 822 п. 1: 24,8% в 2026: 100 000 x 0,248 = 24 800
    assert unified_payment(100_000)['total'] == pytest.approx(24_800)


def test_i1_9_opvr_rate_posle_2028():
    from nk.social.rules import opvr_rate
    from nk.social.contrib import opvr
    # Соцкодекс ст. 251 п. 1 (sources/social/st_0251.txt строка 7): «с 1 января 2028 года – в размере 5 процентов» без срока окончания
    assert opvr_rate(2029) == 0.05 and opvr_rate(2035) == 0.05
    assert opvr(500_000, year=2030) == pytest.approx(25_000)        # 5% x 500 000
    # сохранение: строки 3-6: 2024 1,5%, 2025 2,5%, 2026 3,5%, 2027 4,5%, 2028 5%
    assert [opvr_rate(y) for y in (2024, 2025, 2026, 2027, 2028)] == [0.015, 0.025, 0.035, 0.045, 0.05]
    with pytest.raises(ValueError):
        opvr_rate(2023)                                             # ставки до 2024 года ст. 251 п. 1 не задаёт
