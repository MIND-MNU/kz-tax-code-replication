R, T = "nk/subsoil/rent_export.py", "tests/test_rent_export.py"
RULES = {
 ("746",): ("код", f"{R} is_payer, taxable_volume (приостановка до 2027 по ст. 835); {T}", "субпозиция 2709 00: признак экспорта нефти и нефтепродуктов на входе"),
 ("747", "", "1)"): ("код", f"{R} is_export; {T}", ""),
 ("747", "", "2)"): ("код", f"{R} is_export; {T}", ""),
 ("747", "", "3)"): ("код", f"{R} is_export; {T}", ""),
 ("748", "1"): ("код", f"{R} weighted_barrel_coefficient, rent_export_tax, tax; {T}", "мировая цена по ст. 776 п. 3: входом до пункта 8.8"),
 ("748", "2"): ("код", f"{R} in_kind_allowed; {T}", "порядок натуральной уплаты ст. 819: глава 93"),
 ("749",): ("код", f"{R} RATE_TABLE, rate_for_price, effective_marginal_rate; {T}", "обрыв у порога: Н2-4-7, развилка Р2-4-5"),
 ("750",): ("код", f"{R} period, period_of_obligation; {T}", ""),
 ("751",): ("код", f"{R} payment_due; {T}", ""),
 ("752",): ("код", f"{R} return_due; {T}", "срок декларации"),
}
