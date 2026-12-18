V, T = "nk/eaeu/vat_docs.py", "tests/test_eaeu_vat_docs.py"
RULES = {
 ("530", "1"): ("отсылка", "глава 51 (исчисление и уплата НДС): nk/nds/payment.py", ""),
 ("530", "2"): ("код", f"{V} import_notice_deadline, lease_documents_schedule; перечень документов пп. 1)-7): процедура, сумма не меняется; {T}", ""),
 ("530", "3"): ("код", f"{V} paper_notice_required; {T}", ""),
 ("530", "4"): ("код", f"{V} paper_notice_required (электронная форма без документов); {T}", ""),
 ("530", "5"): ("код", f"{V} import_vat_payment_deadline; {T}", ""),
 ("530", "6"): ("код", f"{V} import_period; {T}", ""),
 ("530", "7"): ("код", f"{V} confirmation_deadline; {T}", ""),
 ("530", "8"): ("код", f"{V} confirmation_deadline; {T}", ""),
 ("530", "9"): ("код", f"{V} refusal_fix_deadline; {T}", ""),
 ("530", "10"): ("код", f"{V} price_increase_notice_deadline; {T}", ""),
}
