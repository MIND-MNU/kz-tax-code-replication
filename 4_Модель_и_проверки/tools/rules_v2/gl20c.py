N, T = "nk/admin/np_invoice.py", "tests/test_np_invoice.py"
P = "процедура"
RULES = {
 ("207", "1"): ("код", f"{N} invoice_required (неплательщики); nk/nds/invoice.py invoice_required (плательщики, глава 50); {T}", ""),
 ("207", "2"): (P, "порядок и форма счёта-фактуры определяются уполномоченным органом", "суммы не меняет"),
 ("208", "1"): ("код", f"{N} invoice_required, CASES_1; {T}", "двенадцать случаев; перечень товаров «Виртуальный склад» утверждает уполномоченный орган"),
 ("208", "2"): ("код", f"{N} invoice_required (payment_kind, buyer_art_131_p1), EXEMPT_PAYMENT_KINDS_2; {T}", ""),
 ("208", "3"): ("код", f"{N} invoice_required (buyer_consumer, buyer_micro); {T}", ""),
 ("208", "4"): ("код", f"{N} buyer_request_in_time; {T}", ""),
 ("208", "5"): ("код", f"{N} buyer_request_in_time (passenger_ticket); {T}", ""),
 ("209", "1"): ("код", f"{N} electronic_form_required, paper_entry_deadline, PAPER_REASONS; {T}", ""),
 ("209", "2"): ("код", f"{N} paper_copies; {T}", ""),
 ("209", "3"): ("код", f"{N} currency_ok; {T}", "Н2-4-40: у плательщиков есть исключения (nk/nds/invoice.py foreign_currency_allowed)"),
 ("209", "4"): (P, "реквизиты структурного подразделения юридического лица в счёте-фактуре", "суммы не меняет"),
 ("209", "5"): ("отсылка", "дата оборота по ст. 460, размер по ст. 461, 462: nk/nds/turnover.py", ""),
 ("209", "6"): ("код", f"{N} authenticated_by, order_copy_due; {T}", ""),
 ("209", "7"): ("отсылка", "сроки выписки по ст. 493: nk/nds/invoice.py invoice_deadline, invoice_on_time", ""),
 ("209", "8"): ("отсылка", "особенности ст. 494-498: nk/nds/invoice.py (экспедитор, комиссионер, совместная деятельность, исправление)", ""),
}
