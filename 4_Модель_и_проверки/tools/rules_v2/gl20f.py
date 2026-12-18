J, T = "nk/admin/joint.py", "tests/test_joint.py"
RULES = {
 ("214", "1"): ("код", f"{J} joint_allocation (совместная деятельность по ст. 215), jip_responsible; режим КФХ: nk/regimes; {T}", ""),
 ("214", "2"): ("код", f"{J} jip_responsible; {T}", ""),
 ("214", "3"): ("код", f"{J} jip_debt_split, jip_notice_deadline; {T}", ""),
 ("215", "1"): ("код", f"{J} joint_allocation (налоги у каждого участника со своей доли); {T}", ""),
 ("215", "2"): ("код", f"{J} joint_allocation; {T}", ""),
 ("215", "3"): ("код", f"{J} joint_policy_required; {T}", ""),
 ("215", "4"): ("процедура", "договором может быть определён уполномоченный представитель, ответственный за налоговый учёт по совместной деятельности", "суммы не меняет"),
 ("215", "5"): ("процедура", "уполномоченный представитель ведёт совместный учёт отдельно от иной деятельности (раздельный учёт: nk/admin/tax_accounting.py separate_accounting_duty)", "суммы не меняет"),
 ("215", "6"): ("код", f"{J} joint_allocation; {T}", "оформление результатов распределения: письменно, подписи и печати"),
 ("216", "1"): ("код", f"{J} consortium_taxpayer; {T}", ""),
 ("216", "2"): ("код", f"{J} consortium_representative; сводный учёт: nk/subsoil/accounting.py; {T}", "подтверждение полномочий: ст. 38-41 (глава 3, nk/admin/documents.py)"),
 ("216", "3"): ("код", f"{J} consortium_forms_filed_by; nk/subsoil/general.py consortium_share; {T}", ""),
 ("217", "1"): ("код", f"{J} advocate_shares; {T}", ""),
 ("217", "2"): ("код", f"{J} advocate_shares; {T}", ""),
 ("217", "3"): ("код", f"{J} advocate_shares (доли по партнёрскому договору); {T}", "оформление результатов: письменно, подписи всех адвокатов"),
}
