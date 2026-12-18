G, T = "nk/fees/gosposhlina.py", "tests/test_gosposhlina.py"
RULES = {
 ("662", "1"): ("определение", f"{G} OBJECTS, is_fee_object: понятие государственной пошлины", ""),
 ("662", "2"): ("код", f"{G} info_report_deadline; {T}", ""),
 ("663", "1"): ("код", f"{G} payer_of_fee; {T}", ""),
 ("663", "2"): ("код", f"{G} payer_of_fee (entity_assigned_to_division); {T}", ""),
 ("664", "1"): ("код", f"{G} OBJECTS, is_fee_object; {T}", ""),
 ("664", "2"): ("код", f"{G} rate_basis; {T}", "МРП на дату уплаты"),
 ("665", "1"): ("код", f"{G} court_fee, property_claim_fee, tax_notice_claim_fee; {T}", "редакция с 01.07.2026: Н2-4-47"),
 ("665", "2"): ("процедура", "пункт исключён Законом от 11.06.2026 № 308-VIII с 01.07.2026", "содержание в sources не сохранилось: Н2-4-47"),
 ("665", "3"): ("код", f"{G} cassation_fee; {T}", ""),
 ("665", "4"): ("код", f"{G} combined_claim_fee; {T}", ""),
 ("666",): ("код", f"{G} visa_and_documents_fee, VISA_MRP; {T}", ""),
}
