B, T = "nk/admin/audit_proc.py", "tests/test_audit_proc.py"
P = "процедура"
S = "суммы налога не меняет"
RULES = {
 ("166", "1"): ("код", f"{B} vat_audit_required; {T}", ""),
 ("166", "2"): ("код", f"{B} vat_audit_required (проверка по двум вопросам одновременно: thematic_topic_valid, vat_excess_verified_together); {T}", ""),
 ("166", "3"): ("код", f"{B} vat_audit_periods; {T}", ""),
 ("166", "4"): ("код", f"{B} vat_audit_periods (unchecked_periods: с периода начала строительства или контракта на недропользование); {T}", ""),
 ("166", "5"): (P, "учёт результатов ранее проведённых проверок, включая встречные (до 1.1.2013)", S),
 ("166", "6"): ("код", f"{B} export_evidence_ok; {T}", ""),
 ("166", "7"): ("код", f"{B} currency_proceeds_required; {T}", ""),
 ("166", "8"): ("код", f"{B} barter_documents_ok; {T}", ""),
 ("166", "9"): ("код", f"{B} barter_documents_ok (to_eaeu); {T}", ""),
 ("166", "10"): (P, "система управления налоговыми рисками и аналитический отчёт «Пирамида по поставщикам»: сопоставительный контроль ЭСФ", "используется как основание отказа п. 11 пп. 2)"),
 ("166", "11"): ("код", f"{B} vat_refund_amount, REFUND_DENIAL_REASONS; nk/admin/vat_refund.py; {T}", "семь оснований отказа; Н2-4-44"),
 ("166", "12"): ("код", f"{B} vat_audit_required (комплексная проверка включает вопрос); {T}", ""),
}
