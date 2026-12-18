A, T, S = "nk/admin/tax_accounting.py", "tests/test_tax_accounting.py", "nk/subsoil/accounting.py"
RULES = {
 ("210", "1"): ("код", f"{A} separate_accounting_duty, SEPARATE_CATEGORIES; {T}", ""),
 ("210", "2"): ("код", f"{A} separate_accounting_duty; {T}", ""),
 ("210", "3"): ("код", f"{A} simplified_regime_split; {T}", ""),
 ("210", "4"): ("процедура", "порядок раздельного учёта, перечень общих доходов и расходов и методы распределения устанавливаются налоговой учётной политикой", "методы: nk/admin/tax_accounting.py default_allocation_method; распределение: nk/subsoil/accounting.py allocate"),
 ("210", "5"): ("отсылка", f"ст. 757 (nk/subsoil/accounting.py separate_accounting_required, kpn_taxable_total)", ""),
 ("210", "6"): ("код", f"{A} derivative_ops_are_subsoil; {T}", ""),
 ("210", "7"): ("процедура", "раздельный учёт ведётся по данным учётной документации и налоговой учётной политике", "суммы не меняет"),
 ("210", "8"): ("код", f"{A} declarations_required; {T}", "отчётность: состав деклараций, суммы не меняет"),
 ("211", "1"): ("определение", f"{S} classify_and_allocate (общие, косвенные, прямые доходы и расходы, общие и косвенные активы)", ""),
 ("211", "2"): ("код", f"{S} classify_and_allocate; tests/test_subsoil_accounting.py", ""),
 ("211", "3"): ("код", f"{S} allocate (расходы по активам, вычет по вознаграждениям ст. 263, сальдо курсовой разницы, налоги без распределения объектов); tests/test_subsoil_accounting.py", ""),
 ("211", "4"): ("код", f"{S} METHODS, share_percent, allocate; {A} default_allocation_method; tests/test_subsoil_accounting.py, {T}", "округление до 0,01%: Н2-4-10"),
 ("211", "5"): ("код", f"{S} kpn_taxable_total; tests/test_subsoil_accounting.py", "срок переноса убытка категории: ст. 307 (глава 29)"),
}
