V, T = "nk/eaeu/vat_docs.py", "tests/test_eaeu_vat_docs.py"
RULES = {
 ("531", "1"): ("код", f"{V} export_notice_confirmation_deadline; {T}", ""),
 ("531", "2"): ("код", f"{V} export_vat_due_without_notice; {T}", "ставка: nk/nds/payment.py RATE_STD (ст. 503 п. 1), срок ст. 506"),
 ("531", "3"): ("отсылка", "способы обеспечения и принудительное взыскание: nk/admin/appeal.py, nk/admin/measures.py", ""),
 ("531", "4"): ("код", f"{V} export_vat_refund_after_late_notice; nk/admin/vat_refund.py; {T}", ""),
 ("532", "1"): ("код", f"{V} withdraw_by_self; {T}", ""),
 ("532", "2"): ("код", f"{V} withdraw_by_self; {T}", ""),
 ("532", "3"): ("код", f"{V} withdrawal_method; {T}", ""),
 ("532", "4"): ("код", f"{V} withdrawal_method (удаление, замена, изменение); {T}", ""),
 ("532", "5"): ("код", f"{V} amendment_allowed; {T}", ""),
 ("532", "6"): ("процедура", "порядок отзыва заявления определяется уполномоченным органом", "суммы не меняет"),
 ("533", "1"): ("код", f"{V} return_of_goods_treatment; {T}", ""),
 ("533", "2"): ("код", f"{V} return_of_goods_treatment; {T}", ""),
 ("533", "3"): ("код", f"{V} return_of_goods_treatment (ссылка на ст. 532 неточна: Н2-4-45); {T}", ""),
 ("533", "4"): ("процедура", "документы о возврате: претензия, акты приёма-передачи, транспортные документы, акты уничтожения; копии с документами пп. 1)-7) п. 2 ст. 530", "суммы не меняет"),
 ("533", "5"): ("код", f"{V} import_vat_not_charged; {T}", ""),
}
