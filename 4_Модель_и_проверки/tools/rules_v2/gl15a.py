B, T = "nk/admin/audit_basis.py", "tests/test_audit_basis.py"
RULES = {
 ("152", "1"): ("код", f"{B} audit_form_valid, checked_period_ok; {T}", "проверки структурных подразделений независимо от проверки юрлица: процедура"),
 ("152", "2"): ("процедура", "особый порядок проверки сотрудников органов оперативно-розыскной деятельности определяется уполномоченным органом совместно со специальными органами", "суммы не меняет"),
 ("152", "3"): ("код", f"{B} period_excluded_by_tax_audit; {T}", ""),
 ("152", "4"): ("код", f"{B} complex_audit_allowed; {T}", "коэффициенты налоговой нагрузки: акт вне sources (NEED_SOURCES.md); сравнение ст. 152 с ст. 148 и пороги ККН в nk/admin/monitoring.py"),
 ("153", "1"): ("код", f"{B} audit_grounds; {T}", ""),
 ("153", "2"): ("код", f"{B} prescription_required; {T}", ""),
 ("153", "3"): ("код", f"{B} repeat_audit_allowed; {T}", ""),
 ("153", "4"): ("код", f"{B} audit_in_horizontal_monitoring_allowed, HORIZONTAL_ALLOWED_TOPICS; {T}", ""),
 ("154", "1"): ("код", f"{B} prescription_contents; {T}", "электронный документ допускается"),
 ("154", "2"): ("код", f"{B} prescription_contents (комплексная: виды налогов не указываются); {T}", ""),
 ("154", "3"): ("код", f"{B} prescription_signer; {T}", ""),
 ("154", "4"): ("код", f"{B} additional_prescription_needed; {T}", "содержание дополнительного предписания: номер и дата предыдущего, ФИО должностных лиц и специалистов"),
}
