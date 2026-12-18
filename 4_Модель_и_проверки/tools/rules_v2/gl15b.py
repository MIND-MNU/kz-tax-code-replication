B, T = "nk/admin/audit_proc.py", "tests/test_audit_proc.py"
RULES = {
 ("156", "1"): ("определение", f"{B} thematic_topic_valid: тематическая проверка по отдельным налогам, платежам, социальным обязательствам и иным требованиям", ""),
 ("156", "2"): ("код", f"{B} thematic_topic_valid, THEMATIC_TOPICS_COUNT; {T}", "тридцать пять вопросов: каждый ведёт к расчёту соответствующей главы кодекса"),
 ("156", "3"): ("код", f"{B} thematic_invoice_check_allowed; {T}", ""),
 ("156", "4"): ("код", f"{B} associations_may_join; {T}", ""),
 ("156", "5"): ("код", f"{B} vat_excess_verified_together; nk/admin/vat_refund.py (возврат НДС, 20 периодов); {T}", ""),
}
