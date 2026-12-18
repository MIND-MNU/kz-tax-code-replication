"""КПН: плательщики, объекты, формула налогооблагаемого дохода (НК ст. 233-236)."""

KPN_OBJECTS = ('taxable_income', 'income_at_source', 'nonresident_pe_net_income', 'cfc_income')   # НК ст. 235


def is_kpn_payer(kind: str) -> bool:
    """НК ст. 233: плательщики: ЮЛ-резиденты и ЮЛ-нерезиденты через постоянное учреждение; государственные учреждения не плательщики
    (п. 2). Специальные режимы: КПН по доходам режима по разделу 16 (ст. 234), см. nk/regimes/core.py."""
    if kind in ('legal_resident', 'nonresident_pe'):
        return True
    if kind == 'state_institution':
        return False
    raise ValueError(kind)


def nod_or_loss(sgd: float, reduction: float = 0.0, income_adj: float = 0.0, deductions: float = 0.0,
                deductions_adj: float = 0.0) -> tuple[float, float]:
    """НК ст. 236 п. 1-3: НОД/Уб = СГД - Ум +(-) Кд - В +(-) Кв. Положительное значение налогооблагаемый доход (первое число),
    отрицательное убыток от предпринимательской деятельности (второе число, положительной суммой). Перенос убытка ст. 339, 344."""
    v = sgd - reduction + income_adj - deductions + deductions_adj
    return (v, 0.0) if v > 0 else (0.0, -v)
