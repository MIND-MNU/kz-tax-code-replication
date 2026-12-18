A, T = "nk/subsoil/ant.py", "tests/test_ant.py"
RULES = {
 ("812", "1"): ("код", f"{A} eligible, right_period_ok; {T}", "уведомление в 30 дней: right_period_ok; Р2-4-6 для пп. 2)"),
 ("812", "2"): ("код", f"{A} right_period_ok (signed_before_2018); {T}", ""),
 ("812", "3"): ("код", f"{A} right_period_ok (без уведомления - порядок глав 88, 89, 91: nk/subsoil/historic.py, ndpi_hc.py, excess_profit.py); {T}", ""),
 ("812", "4"): ("код", f"{A} eligible (complex_project), right_period_ok; {T}", ""),
 ("813", "1"): ("код", f"{A} ant (по каждому контракту отдельно); {T}", ""),
 ("813", "2"): ("код", f"{A} tax_base, carry_forward; {T}", "перенос 10 лет только по сложным морским проектам: Н2-4-30"),
 ("813", "3"): ("код", f"{A} tax_base (fx_gain_excess, art255_reduction); {T}", ""),
 ("813", "4"): ("код", f"{A} tax_base (interest_in_deductions, fx_loss_excess_in_deductions, kpn_in_deductions); {T}", ""),
 ("813", "5"): ("код", f"{A} tax_base (overlap); {T}", ""),
 ("813", "6"): ("код", f"{A} ant; {T}", ""),
 ("814",): ("код", f"{A} TABLE, rate; {T}", "обрыв у порога: Н2-4-29"),
 ("815",): ("код", f"{A} tax_period; {T}", ""),
 ("816",): ("код", f"{A} payment_due; {T}", ""),
 ("817",): ("код", f"{A} return_due; {T}", ""),
}
