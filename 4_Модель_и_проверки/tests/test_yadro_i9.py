"""Задание I9: решения владельца 10.12.2026 по четырём открытым вопросам (запись docs/v5/yadro/i9.md).

Даты выписаны по норме и календарю закона «О праздниках» (nk/core/calendar.py), числа по формулам норм; функцию с тем же умолчанием для
получения ожидаемого значения не вызываем."""
from datetime import date

import pytest


# --- 1. Перенос срока с нерабочего дня (развилка Р3.9-К22): закон «О правовых актах» ст. 14 п. 3 ч. 2 к срокам применяется ---

def test_i9_1_limitation_expiry_perenos_po_umolchaniyu():
    from nk.admin.obligation import limitation_expiry
    # НК ст. 65 п. 3: давность три года после окончания периода 31.12.2030: 31.12.2033 (суббота); закон «О правовых актах» ст. 14 п. 3 ч. 2
    # (sources/v4/o_pravovyh_aktah_rus.txt:205): «днем окончания срока считается ближайший следующий за ним рабочий день»:
    # 01-02.01.2034 праздники (закон «О праздниках»), 03.01.2034 воскресенье: 04.01.2034
    assert date(2033, 12, 31).weekday() == 5
    assert limitation_expiry(date(2030, 12, 31), 3) == date(2034, 1, 4)
    # 30.09.2026 + 3 года = 30.09.2029 (воскресенье) -> 01.10.2029
    assert limitation_expiry(date(2026, 9, 30), 3) == date(2029, 10, 1)
    # рабочий день не сдвигается: 31.12.2026 + 3 = 31.12.2029 (понедельник)
    assert limitation_expiry(date(2026, 12, 31), 3) == date(2029, 12, 31)
    # переключатель без переноса (прочтение I5)
    assert limitation_expiry(date(2030, 12, 31), 3, shift_nonworking=False) == date(2033, 12, 31)


def test_i9_1_davnost_i_okno_vozvrata_nerezidenta_odno_umolchanie():
    # До I9 давность (limitation_expiry) без переноса, окно заявления на возврат «до истечения давности» (НК ст. 699 п. 8) с переносом.
    # Теперь обе с переносом: налог уплачен в 2025 году, давность 31.12.2028 (воскресенье) -> 03.01.2029 (01-02.01.2029 праздники)
    from nk.admin.obligation import limitation_expiry
    from nk.nonres.treaty_refund import filing_window
    assert limitation_expiry(date(2025, 12, 31), 3) == date(2029, 1, 3)
    assert filing_window('works_services', date(2025, 3, 1), tax_paid_date=date(2025, 3, 1))[1] == date(2029, 1, 3)


def test_i9_1_self_employed_month_social_due_perenos():
    from nk.regimes.core import self_employed_month
    # Соцкодекс ст. 246 п. 10: не позднее 25 числа следующего месяца; март 2026: 25.04.2026 (суббота) -> 27.04.2026 (понедельник)
    assert date(2026, 4, 25).weekday() == 5
    r = self_employed_month(100_000, period=(2026, 3))
    assert r['social_due'] == date(2026, 4, 27) and r['ipn_due'] == date(2026, 4, 27)
    assert self_employed_month(100_000, period=(2026, 3), reading_social_due='A')['social_due'] == date(2026, 4, 25)
    # январь 2026: 25.02.2026 среда, без сдвига
    assert self_employed_month(100_000, period=(2026, 1))['social_due'] == date(2026, 2, 25)


def test_i9_1_social_rules_payment_deadline_perenos():
    from nk.social import rules as R
    # Соцкодекс ст. 246 п. 1, ст. 248 п. 9: не позднее 25 числа месяца, следующего за отчётным. Март 2026: 25.04.2026 (сб) -> 27.04.2026
    assert R.payment_deadline(date(2026, 3, 31)) == date(2026, 4, 27)
    assert R.payment_deadline(date(2026, 3, 31), reading_social_due='A') == date(2026, 4, 25)
    # июль 2026: 25.08.2026 вторник; декабрь 2026: 25.01.2027 понедельник
    assert R.payment_deadline(date(2026, 7, 31)) == date(2026, 8, 25)
    assert R.payment_deadline(date(2026, 12, 31)) == date(2027, 1, 25)
    # сентябрь 2026: 25.10.2026 воскресенье и День Республики, выходной переносится на 26.10.2026 (закон «О праздниках» ст. 5): срок 27.10.2026
    assert R.payment_deadline(date(2026, 9, 30)) == date(2026, 10, 27)
    with pytest.raises(ValueError):
        R.payment_deadline(date(2026, 3, 31), reading_social_due='X')


def test_i9_1_self_employed_contrib_deadline_perenos():
    from nk.social.rules import self_employed_contrib
    # Соцкодекс ст. 248 п. 9 пп. 6-1): доход марта 2026, срок 25.04.2026 (суббота) -> 27.04.2026; сумма взносов от срока не зависит
    r = self_employed_contrib(200_000, month_paid=date(2026, 3, 31))
    assert r['deadline'] == date(2026, 4, 27)
    assert r['opv'] == pytest.approx(0.01 * 200_000)          # ст. 101-1 п. 4: 1 %
    assert self_employed_contrib(200_000, month_paid=date(2026, 3, 31), reading_social_due='A')['deadline'] == date(2026, 4, 25)


def test_i9_1_sroki_klassa_N_perenos_po_umolchaniyu():
    # Перечень i6.md, класс Н: умолчание уже перенос, решение владельца его закрепляет
    from nk.nds.invoice import buyer_request_in_time as nds_req, paper_entry_deadline as nds_paper
    from nk.admin.np_invoice import buyer_request_in_time as np_req, paper_entry_deadline as np_paper
    from nk.subsoil.ant import right_period_ok
    from nk.nonres import treaty_agent as a
    # НК ст. 491 п. 4, ст. 208 п. 4: 06.02.2026 + 15 = 21.02.2026 (сб) -> 23.02.2026
    assert nds_req(date(2026, 2, 6), date(2026, 2, 23), 'cash_register_receipt') is True
    assert np_req(date(2026, 2, 6), date(2026, 2, 23), 'simplified_regime', 'cash_register_receipt') is True
    # НК ст. 492 п. 1, ст. 209 п. 1: 07.02.2026 + 15 = 22.02.2026 (вс) -> 23.02.2026
    assert nds_paper('technical_errors', date(2026, 2, 7)) == date(2026, 2, 23)
    assert np_paper('technical_errors', date(2026, 2, 7)) == date(2026, 2, 23)
    # НК ст. 812 п. 1 ч. 3: 06.03.2026 + 30 = 05.04.2026 (вс) -> 06.04.2026
    assert right_period_ok(True, 31, registered_on=date(2026, 3, 6), notified_on=date(2026, 4, 6)) is True
    # НК ст. 706 п. 5: три года от 15.09.2026 = 15.09.2029 (сб) -> 17.09.2029
    assert a.excess_withheld_refund(150_000, 100_000, True, True, True, date(2026, 9, 15), date(2029, 9, 17)) == 50_000


# --- 2. Доход ИП на общем режиме для ОПВ и СО за себя (развилка Р-39): умолчание «до зачёта убытка», «после» альтернатива ---

def test_i9_2_ip_general_vznosy_do_i_posle_ubytka():
    from nk import total
    assert total.IP_CONTRIB_LOSS == 'before'
    # Пример Р-39: прибыль 10 000 000, убыток прошлых лет 4 000 000, заявлен весь доход (Р-7 'full'); МЗП 85 000.
    # Соцкодекс ст. 249 п. 1 пп. 2): ОПВ 10 %, «не более дохода, определяемого для целей налогообложения»:
    #   до убытка (НК ст. 393 п. 2): 10 % x 10 000 000 = 1 000 000; после убытка (ст. 393 п. 1): 10 % x 6 000 000 = 600 000.
    # Ст. 245 п. 2: СО 5 % от дохода в месяц не более 7 МЗП = 595 000: до 5 % x 595 000 x 12 = 357 000; после 500 000 в месяц: 5 % x 500 000 x 12 = 300 000.
    b = total.ip_general(10_000_000, loss_prior=4_000_000)['taxes']
    a = total.ip_general(10_000_000, loss_prior=4_000_000, contrib_loss='after')['taxes']
    assert b['ОПВ за себя'] == pytest.approx(1_000_000) and a['ОПВ за себя'] == pytest.approx(600_000)
    assert b['СО за себя'] == pytest.approx(357_000) and a['СО за себя'] == pytest.approx(300_000)
    # без убытка варианты совпадают
    assert total.ip_general(10_000_000, contrib_loss='after')['taxes'] == total.ip_general(10_000_000)['taxes']
    # убыток больше дохода: база после убытка 0, ниже 1 МЗП поднимается до 1 МЗП (ст. 245 п. 2 ч. 3; ОПВ: право ст. 249 п. 1 пп. 2) ч. 4, умолчание пользуется):
    # ОПВ 10 % x 85 000 x 12 = 102 000, СО 5 % x 85 000 x 12 = 51 000
    z = total.ip_general(1_000_000, loss_prior=2_000_000, contrib_loss='after')['taxes']
    assert z['ОПВ за себя'] == pytest.approx(102_000) and z['СО за себя'] == pytest.approx(51_000)
    with pytest.raises(ValueError):
        total.ip_general(10_000_000, contrib_loss='X')


def test_i9_2_subject_burden_pereklyuchatel():
    from types import SimpleNamespace
    from nk import run
    # ИП общего режима без работников: прибыль 10 000 000, убыток 4 000 000. Разница вариантов во взносах за себя: ОПВ 400 000, СО 57 000;
    # ВОСМС (5 % от 1,4 МЗП, закон об ОСМС ст. 28 п. 3) от дохода не зависит. ИПН (НК ст. 411 п. 2) уменьшается на ОПВ, поэтому при 'after' растёт на 10 % x 400 000 = 40 000.
    row = SimpleNamespace(type='ip_general', turnover=30_000_000, profit_before_tax=10_000_000, wage_bill=0.0, employees=0, loss_prior_periods=4_000_000)
    b = run.subject_burden(row)
    a = run.subject_burden(row, contrib_loss='after')
    assert b['tax:ОПВ за себя'] - a['tax:ОПВ за себя'] == pytest.approx(400_000)
    assert b['tax:СО за себя'] - a['tax:СО за себя'] == pytest.approx(57_000)
    assert a['tax:ИПН'] - b['tax:ИПН'] == pytest.approx(40_000)
    assert b['total'] - a['total'] == pytest.approx(400_000 + 57_000 - 40_000)
    assert run.subject_burden(row, contrib_loss='before') == b


# --- 3. Дивиденды ТОО от прибыли года до зачёта убытка (вариант расчёта, w1b): оставить «до», переключатель сохранить ---

def test_i9_3_too_general_dividendy_do_i_posle_ubytka():
    from nk import total
    assert total.DIVIDEND_BASE == 'before'
    # Субъект 47 (w1b): прибыль 667 118 007, убыток прошлых лет 481 278 316. НК ст. 339 п. 1: КПН 0,2 x (667 118 007 - 481 278 316) = 37 167 938,2.
    # НК ст. 363 пп. 3): ИПН с дивидендов 5 %: 'before' 0,05 x (667 118 007 - 37 167 938,2) = 31 497 503,44;
    # 'after' 0,05 x (185 839 691 - 37 167 938,2) = 7 433 587,64
    b = total.too_general(1_000_000_000, 1_000_000_000 - 667_118_007, loss_prior=481_278_316)['taxes']
    a = total.too_general(1_000_000_000, 1_000_000_000 - 667_118_007, loss_prior=481_278_316, dividend_base='after')['taxes']
    assert b['КПН'] == pytest.approx(37_167_938.2) and a['КПН'] == pytest.approx(37_167_938.2)
    assert b['ИПН с дивидендов'] == pytest.approx(31_497_503.44)
    assert a['ИПН с дивидендов'] == pytest.approx(7_433_587.64)
    # убыток больше прибыли (3 000 000 и 5 000 000): КПН 0; 'before' 0,05 x 3 000 000 = 150 000, 'after' база 0: дивидендов нет
    b = total.too_general(12_000_000, 9_000_000, loss_prior=5_000_000)['taxes']
    a = total.too_general(12_000_000, 9_000_000, loss_prior=5_000_000, dividend_base='after')['taxes']
    assert b['ИПН с дивидендов'] == pytest.approx(150_000) and 'ИПН с дивидендов' not in a
    # без убытка варианты совпадают: 0,05 x (3 000 000 - 600 000) = 120 000
    assert total.too_general(12_000_000, 9_000_000, dividend_base='after')['taxes']['ИПН с дивидендов'] == pytest.approx(120_000)
    with pytest.raises(ValueError):
        total.too_general(12_000_000, 9_000_000, dividend_base='X')


# --- 4. Кооператив, развилка Р3.9-6: общим вариант Б (достаточно любой части ст. 16 п. 2 ч. 2) ---

def test_i9_4_coop_reading_b_obshchim():
    import inspect
    from nk.kpn import core as C, rates as R
    from nk.kpn.core import LossBook, kpn_year
    from nk.nds.credit_methods import additional_credit_eligible
    assert C.COOP_READING == 'B'
    assert inspect.signature(additional_credit_eligible).parameters['beekeeping_reading'].default == 'B'
    # Кооператив без земли только перерабатывает и реализует собственный мёд (ст. 16 п. 2 ч. 2, вариант Б): ставка ст. 357 п. 2 пп. 2) 6 %:
    # 6 % x 1 000 000 = 60 000; вариант А: пп. 5) 20 % = 200 000; разница 140 000 на 1 000 000 налогооблагаемого дохода
    assert R.kpn_by_activity(1_000_000, 'agri_coop', 2026, False, True, coop_bee_production=False) == pytest.approx(60_000)
    assert R.kpn_by_activity(1_000_000, 'agri_coop', 2026, False, True, coop_bee_production=False, reading_r39_6='A') == pytest.approx(200_000)
    assert kpn_year(1_000_000, 0.0, 0.0, LossBook(), 2026, 'agri_coop', 0.0, 0.0, False, False, coop_bee_processing_only=True).kpn == pytest.approx(60_000)
    assert kpn_year(1_000_000, 0.0, 0.0, LossBook(), 2026, 'agri_coop', 0.0, 0.0, False, False, coop_bee_processing_only=True,
                    coop_reading='A').kpn == pytest.approx(200_000)
    # НК ст. 490 п. 1 пп. 3), ст. 16 п. 2: дополнительный зачёт НДС кооперативу без земли, только переработка своего мёда: Б есть, А нет
    assert additional_credit_eligible('agri_cooperative', False, True, False, False, True, coop_beekeeping_full=False) is True
    assert additional_credit_eligible('agri_cooperative', False, True, False, False, True, coop_beekeeping_full=False, beekeeping_reading='A') is False
