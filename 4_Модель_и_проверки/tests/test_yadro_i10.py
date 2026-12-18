"""Задание I10 (решение владельца 10.12.2026 по развилке Р3.9-К22, умолчание одно): срок, заданный датой или периодом, последний день которого
приходится на нерабочий день, по умолчанию переносится на ближайший следующий рабочий день.
Срок исполнения налогового обязательства: НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7). Прочие сроки (органа, права, иных действий):
закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): «Если последний день срока приходится на нерабочий день,
днем окончания срока считается ближайший следующий за ним рабочий день».
Нерабочие дни: суббота, воскресенье и праздники по закону «О праздниках» ст. 5 (sources/v4/o_prazdnikah_rus.txt:30-31): 1-2.01, 8.03, 15.03 (с 01.07.2026),
21-23.03, 1.05, 7.05, 9.05, 6.07, 25.10, 16.12; праздник в выходной переносит выходной на следующий рабочий день (ст. 5 ч. 3).
Переключатель reading_64: 'B' (по умолчанию) перенос, 'A' без переноса (прежнее поведение). Ожидаемые даты выписаны по календарю."""
from datetime import date as D

import pytest

from nk.core.calendar import shift_64
from nk.admin import closure, monitoring, vat_refund
from nk.ecom import foreign_vat
from nk.eaeu import vat_docs
from nk.excise import tax as excise
from nk.fees import gosposhlina, plata_eco, plata_land, plata_misc, plata_prirodnye
from nk.ipn import agent_source, self_declared
from nk.kpn import payment as kpn_payment, source as kpn_source
from nk.kpn2 import cfc_procedure, cfc_profit, cfc_statement
from nk.nds import invoice
from nk.nonres import individuals, pe_tax, treaty_agent, treaty_refund, withholding
from nk.property import individual as prop_ind
from nk.regimes import core as regimes_core, rules as regimes_rules
from nk.subsoil import accounting, ant, bonus, excess_profit, historic, in_kind, ndpi_min, royalty
from nk import transition

# (функция, аргументы, без переноса 'A', с переносом 'B' по умолчанию, почему нерабочий)
CASES = [
    # девять сроков, названных в задании I10
    (foreign_vat.payment_deadline, (3, 2028), D(2028, 11, 25), D(2028, 11, 27), 'ст. 422: 25.11.2028 суббота'),
    (kpn_payment.final_payment_deadline, (D(2027, 3, 31),), D(2027, 4, 10), D(2027, 4, 12), 'ст. 347 п. 2: 31.03 + 10 дней = 10.04.2027 суббота'),
    (closure.additional_report_payment_deadline, (D(2026, 1, 1),), D(2026, 1, 11), D(2026, 1, 12), '11.01.2026 воскресенье'),
    (individuals.self_assessed_payment_deadline, (D(2027, 7, 1),), D(2027, 7, 11), D(2027, 7, 12), '11.07.2027 воскресенье'),
    (individuals.immigrant_excess_payment_deadline, (D(2027, 7, 1),), D(2027, 7, 11), D(2027, 7, 12), '11.07.2027 воскресенье'),
    (plata_eco.payment_deadline, (2027, 1, 10), D(2027, 3, 20), D(2027, 3, 25),
     '20.03.2027 суббота, 21.03 воскресенье и праздник, 22-23.03 праздники, 24.03 перенесённый выходной (ст. 5 ч. 3)'),
    (plata_misc.ad_payment_deadline, (2026, 1), '2026-01-25', '2026-01-26', '25.01.2026 воскресенье (функция возвращает строку)'),
    (regimes_rules.farm_payment_deadlines, (2026,),
     {'first': D(2026, 11, 10), 'second': D(2027, 4, 10), 'declaration': D(2027, 3, 31)},
     {'first': D(2026, 11, 10), 'second': D(2027, 4, 12), 'declaration': D(2027, 3, 31)}, '10.04.2027 суббота'),
    # остальные сроки, найденные тем же поиском по nk/
    (monitoring.horizontal_check_deadline, (2027,), D(2029, 6, 30), D(2029, 7, 2), '30.06.2029 суббота (срок органа)'),
    (vat_refund.state_fee_refund_deadline, (D(2026, 1, 1),), D(2029, 1, 1), D(2029, 1, 3), '1-2.01.2029 праздники (срок права)'),
    (vat_docs.export_invoice_deadline, (D(2026, 3, 1),), D(2026, 3, 21), D(2026, 3, 26), '21-23.03.2026 праздники, 24-25.03 перенесённые выходные'),
    (vat_docs.importer_resale_invoice_deadline, (D(2026, 5, 31), True), D(2026, 6, 20), D(2026, 6, 22), '20.06.2026 суббота'),
    (vat_docs.refusal_fix_deadline, (D(2026, 1, 2),), D(2026, 1, 17), D(2026, 1, 19), '17.01.2026 суббота'),
    (excise.declaration_deadline, (D(2026, 1, 31),), D(2026, 3, 15), D(2026, 3, 16), '15.03.2026 воскресенье'),
    (excise.individual_declaration_deadline, (D(2026, 1, 10),), D(2026, 2, 15), D(2026, 2, 16), '15.02.2026 воскресенье'),
    (excise.export_confirmation_deadline, (D(2026, 1, 5),), D(2026, 7, 4), D(2026, 7, 7), '4-5.07.2026 выходные, 6.07 праздник'),
    (gosposhlina.info_report_deadline, (2028, 4), D(2029, 1, 20), D(2029, 1, 22), '20.01.2029 суббота'),
    (plata_eco.buyout_deadline, (2027,), D(2027, 3, 20), D(2027, 3, 25), 'как plata_eco.payment_deadline'),
    (plata_land.early_termination_deadline, (2, 2026), D(2026, 3, 25), D(2026, 3, 26), '25.03.2026 перенесённый выходной'),
    (plata_land.report_deadline, (False, None, None, 2027), D(2027, 2, 20), D(2027, 2, 22), '20.02.2027 суббота'),
    (plata_misc.radio_reporting_deadline, (2029, None), D(2029, 2, 25), D(2029, 2, 26), '25.02.2029 воскресенье'),
    (plata_misc.mining_deadlines, (2026, 2), (D(2026, 8, 15), D(2026, 8, 25)), (D(2026, 8, 17), D(2026, 8, 25)), '15.08.2026 суббота'),
    (plata_prirodnye.water_deadline, (2028, 3), D(2028, 11, 25), D(2028, 11, 27), '25.11.2028 суббота'),
    (plata_prirodnye.water_declaration_deadline, (2026, 2), D(2026, 8, 15), D(2026, 8, 17), '15.08.2026 суббота'),
    (plata_prirodnye.quarterly_deadlines, (2027, 'timber_standing'), [D(2027, 4, 15), D(2027, 7, 15), D(2027, 10, 15), D(2028, 1, 15)],
     [D(2027, 4, 15), D(2027, 7, 15), D(2027, 10, 15), D(2028, 1, 17)], '15.01.2028 суббота'),
    (agent_source.transfer_deadline, (D(2026, 2, 28),), D(2026, 3, 25), D(2026, 3, 26), '25.03.2026 перенесённый выходной'),
    (agent_source.agent_return_deadline, (D(2026, 6, 30),), D(2026, 8, 15), D(2026, 8, 17), '15.08.2026 суббота'),
    (self_declared.declaration_deadlines, (2026,), {'declaration': D(2027, 9, 15), 'payment': D(2027, 9, 25)},
     {'declaration': D(2027, 9, 15), 'payment': D(2027, 9, 27)}, '25.09.2027 суббота'),
    (kpn_payment.advance_deadline, (D(2026, 1, 31),), D(2026, 1, 25), D(2026, 1, 26), '25.01.2026 воскресенье'),
    (kpn_source.transfer_deadline, (D(2026, 2, 28),), D(2026, 3, 25), D(2026, 3, 26), '25.03.2026 перенесённый выходной'),
    (kpn_source.return_deadline, (D(2026, 6, 30),), D(2026, 8, 15), D(2026, 8, 17), '15.08.2026 суббота'),
    (cfc_procedure.audited_statements_deadline, (D(2026, 1, 5),), D(2026, 9, 12), D(2026, 9, 14), '12.09.2026 суббота'),
    (cfc_profit.no_statements_deadline, (2027,), D(2029, 3, 31), D(2029, 4, 2), '31.03.2029 суббота'),
    (cfc_statement.statement_deadline, (2028,), D(2029, 3, 31), D(2029, 4, 2), '31.03.2029 суббота'),
    (invoice.invoice_deadline, ('regular', D(2026, 3, 10)), D(2026, 3, 25), D(2026, 3, 26), '25.03.2026 перенесённый выходной'),
    (individuals.quarterly_report_deadline, (2, 2026), D(2026, 8, 15), D(2026, 8, 17), '15.08.2026 суббота'),
    (individuals.individual_declaration_deadline, (2027,), D(2028, 7, 1), D(2028, 7, 3), '1.07.2028 суббота'),
    (pe_tax.pe_net_income_tax_deadline, (D(2027, 3, 31),), D(2027, 4, 10), D(2027, 4, 12), '10.04.2027 суббота'),
    (treaty_agent.copy_of_residency_document_deadline, (D(2027, 2, 15),), D(2027, 2, 20), D(2027, 2, 22), '20.02.2027 суббота'),
    (treaty_refund.appeal_resubmission_deadline, (D(2026, 1, 4),), D(2026, 4, 4), D(2026, 4, 6), '4.04.2026 суббота'),
    (treaty_refund.appeal_deadline, (D(2026, 3, 1),), D(2026, 5, 30), D(2026, 6, 1), '30.05.2026 суббота'),
    (treaty_refund.certificate_deadline, (D(2026, 1, 1),), D(2026, 1, 11), D(2026, 1, 12), '11.01.2026 воскресенье'),
    (withholding.transfer_deadline, ('paid', D(2026, 3, 10)), D(2026, 4, 25), D(2026, 4, 27), '25.04.2026 суббота'),
    (withholding.report_deadline, (2, 2026), D(2026, 8, 15), D(2026, 8, 17), '15.08.2026 суббота'),
    (withholding.nonresident_branch_declaration_deadline, (2028,), D(2029, 3, 31), D(2029, 4, 2), '31.03.2029 суббота'),
    (withholding.resident_report_deadline, (2, 2026), D(2026, 8, 15), D(2026, 8, 17), '15.08.2026 суббота'),
    (prop_ind.assessment_deadline, (2027,), D(2028, 7, 1), D(2028, 7, 3), '1.07.2028 суббота (срок органа)'),
    (regimes_core.unified_remittance_date, (2026, 2), D(2026, 3, 25), D(2026, 3, 26), '25.03.2026 перенесённый выходной'),
    (regimes_rules.self_employed_deadlines, (D(2026, 2, 28),), D(2026, 3, 25), D(2026, 3, 26), '25.03.2026 перенесённый выходной'),
    (regimes_rules.simplified_deadlines, (D(2026, 6, 30),), {'declaration': D(2026, 8, 15), 'payment': D(2026, 8, 25)},
     {'declaration': D(2026, 8, 17), 'payment': D(2026, 8, 25)}, '15.08.2026 суббота'),
    (accounting.reissue_notification_deadline, (2028,), D(2029, 3, 31), D(2029, 4, 2), '31.03.2029 суббота'),
    (ant.return_due, (2028,), D(2029, 3, 31), D(2029, 4, 2), '31.03.2029 суббота'),
    (bonus.return_due, (2026, 2), D(2026, 8, 15), D(2026, 8, 17), '15.08.2026 суббота'),
    (excess_profit.return_due, (2028,), D(2029, 3, 31), D(2029, 4, 2), '31.03.2029 суббота'),
    (historic.installment_due, (2028, 3), D(2028, 11, 25), D(2028, 11, 27), '25.11.2028 суббота'),
    (historic.return_due, ('quarterly', 2026, 2), D(2026, 8, 15), D(2026, 8, 17), '15.08.2026 суббота'),
    (in_kind.recipient_return_due, (2028,), D(2029, 3, 31), D(2029, 4, 2), '31.03.2029 суббота'),
    (ndpi_min.return_due, (2026, 3), D(2026, 11, 15), D(2026, 11, 16), '15.11.2026 воскресенье'),
    (royalty.return_due, (2027, 1), D(2027, 5, 15), D(2027, 5, 17), '15.05.2027 суббота'),
]


@pytest.mark.parametrize('f,args,a,b,why', CASES, ids=[f'{c[0].__module__}.{c[0].__name__}' for c in CASES])
def test_i10_perenos_po_umolchaniyu(f, args, a, b, why):
    """Умолчание: перенос на ближайший рабочий день; reading_64='A': прежняя дата без переноса; иное значение: ValueError."""
    assert f(*args) == b, why
    assert f(*args, reading_64='B') == b
    assert f(*args, reading_64='A') == a
    with pytest.raises(ValueError):
        f(*args, reading_64='C')


def test_i10_shift_64():
    assert shift_64(D(2026, 3, 21)) == D(2026, 3, 26) and shift_64(D(2026, 3, 21), 'A') == D(2026, 3, 21)
    assert shift_64(D(2026, 3, 20)) == D(2026, 3, 20)          # рабочий день не сдвигается
    with pytest.raises(ValueError):
        shift_64(D(2026, 3, 21), 'X')


def test_i10_rabochiy_den_ne_sdvigaetsya():
    """Если номинальный срок рабочий, оба прочтения совпадают: 25.02.2027 четверг (НК ст. 823 п. 5)."""
    assert regimes_core.unified_remittance_date(2027, 1) == regimes_core.unified_remittance_date(2027, 1, reading_64='A') == D(2027, 2, 25)


def test_i10_pension_recalc_window():
    """НК ст. 828 п. 2, Р2-4-15 вариант А: выплата 2025 года, окно до 31.12.2028 (воскресенье); 1-2.01.2029 праздники, поэтому конец окна
    03.01.2029 (срок права: закон «О правовых актах» ст. 14 п. 3 ч. 2)."""
    pay = D(2025, 6, 1)
    assert transition.pension_recalc_window(pay, D(2029, 1, 3)) is True
    assert transition.pension_recalc_window(pay, D(2029, 1, 3), reading_64='A') is False
    assert transition.pension_recalc_window(pay, D(2029, 1, 4)) is False


def test_i10_dvoynoy_perenos_ne_menyaet_rezultat():
    """Вызывающие, которые уже переносили срок сами (nk/compare.py, historic.schedule), дают ту же дату: next_workday идемпотентна."""
    from nk.core.calendar import next_workday
    for m in range(1, 13):
        d = regimes_core.unified_remittance_date(2026, m)
        assert next_workday(d) == d == next_workday(regimes_core.unified_remittance_date(2026, m, reading_64='A'))


def test_i10_water_deadline_kfh_stroka():
    """Ветка «ст. 732» (КФХ) возвращает ссылку, не дату: перенос не применяется."""
    assert plata_prirodnye.water_deadline(2028, 3, kfh_regime=True) == 'ст. 732'
