B, T = "nk/admin/audit_proc.py", "tests/test_audit_proc.py"
P = "процедура"
S = "суммы налога не меняет"
RULES = {
 ("170", "1"): (P, "состав акта налоговой проверки (12 реквизитов) и приложения", S),
 ("170", "2"): ("код", f"{B} act_copies_min; {T}", ""),
 ("170", "3"): ("код", f"{B} audit_end_date; срок проверки: nk/admin/audit_terms.py (ст. 163); {T}", ""),
 ("170", "4"): ("код", f"{B} audit_end_date (inspection_act_date); {T}", ""),
 ("170", "5"): ("код", f"{B} audit_end_date (refusal_act_date); {T}", ""),
 ("170", "6"): ("код", f"{B} liquidation_obligations_in_act_appendix; {T}", ""),
 ("171", "1"): ("код", f"{B} notification_required; {T}", ""),
 ("171", "2"): (P, "уведомление и акт регистрируются под одним номером", S),
 ("171", "3"): (P, "содержание уведомления о результатах проверки: информация по ст. 49 п. 4, номер, суммы налогов и пеней, уменьшенные убытки, неподтверждённое превышение, реквизиты, сроки и место обжалования", "суммы определяются расчётами других глав"),
 ("171", "4"): ("код", f"{B} notification_served_date; {T}", ""),
 ("171", "5"): ("код", f"{B} notification_served_date (returned_mail_inspection, returned_mail_date); {T}", ""),
 ("171", "6"): ("код", f"{B} deferral_installments, deferral_penalty; пени: nk/admin/obligation.py penalty_amount; {T}", ""),
 ("171", "7"): ("код", f"{B} liquidation_obligations_in_act_appendix; {T}", ""),
 ("171", "8"): ("код", f"{B} administrative_proceedings_barred; {T}", ""),
}
