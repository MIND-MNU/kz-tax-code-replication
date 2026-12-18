V, T = "nk/eaeu/vat_docs.py", "tests/test_eaeu_vat_docs.py"
RULES = {
 ("515", "4"): ("код", f"{V} auxiliary_service_place; {T}", ""),
 ("516", "3"): ("код", f"{V} lease_import_date; {T}", ""),
 ("517", "3"): ("код", f"{V} loan_in_kind_export_value; {T}", ""),
 ("517", "4"): ("код", f"{V} export_turnover_correction_period; {T}", ""),
 ("518", "4"): ("код", f"{V} barter_import_value; {T}", ""),
 ("518", "5"): ("код", f"{V} tolling_import_value; {T}", ""),
 ("518", "6"): ("код", f"{V} lease_import_value; {T}", ""),
 ("518", "7"): ("код", f"{V} authority_correction_allowed; {T}", "порядок корректировки: уполномоченный орган"),
 ("518", "8"): ("код", f"{V} price_increase_correction_base, price_increase_notice_deadline; {T}", ""),
}
