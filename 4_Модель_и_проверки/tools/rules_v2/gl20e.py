L, T = "nk/admin/leasing.py", "tests/test_leasing.py"
RULES = {
 ("212", "1"): ("код", f"{L} is_financial_leasing; {T}", ""),
 ("212", "2"): ("код", f"{L} lease_term_with_extension; {T}", ""),
 ("212", "3"): ("код", f"{L} subject_value, non_lease_rental_as_services; {T}", ""),
 ("213", "1"): ("код", f"{L} qualifies (для пп. 1) п. 2 ст. 337 и ст. 478); {T}", ""),
 ("213", "2"): ("код", f"{L} meets_art213_p2, term_over_75pct, pv_over_90pct, secondary_leasing_ok, value_for_secondary; {T}", "ставка дисконтирования: вход pv_of_payments"),
 ("213", "3"): ("код", f"{L} excluded_from_financial_leasing; {T}", "Н2-4-42"),
}
