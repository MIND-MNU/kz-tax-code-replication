"""НК ст. 136-142: камеральный контроль и контроль выписки электронных счетов-фактур (ЭСФ)."""


def vat_balance(vat_in_received_esf: float, vat_paid_on_import: float = 0.0, vat_paid_nonresident_services: float = 0.0, vat_credit_before_registration: float = 0.0,
                vat_in_issued_esf: float = 0.0, vat_on_remaining_goods_at_deregistration: float = 0.0) -> float:
    """НК ст. 140 п. 1: балансовая сумма налога Б = НДС1 + НДС2 + НДС3 + НДС4 - НДС5 - НДС6: НДС1 по полученным ЭСФ; НДС2 уплаченный при импорте; НДС3 уплаченный при приобретении работ,
    услуг у нерезидента; НДС4 зачёт по товарам, приобретённым до постановки на учёт; НДС5 по выписанным ЭСФ; НДС6 начисленный при снятии с учёта по остатку товаров."""
    return (vat_in_received_esf + vat_paid_on_import + vat_paid_nonresident_services + vat_credit_before_registration
            - vat_in_issued_esf - vat_on_remaining_goods_at_deregistration)


def esf_gets_registration_number(vat_in_esf: float, balance: float, top_up: float = 0.0) -> bool:
    """НК ст. 140 п. 2: если сумма налога в ЭСФ не превышает балансовую сумму налога, ЭСФ присваивается регистрационный номер; иначе ЭСФ считается не выписанным.
    Плательщик вправе пополнить налоговый счёт (top_up) для увеличения балансовой суммы."""
    return vat_in_esf <= balance + max(top_up, 0.0)


def unused_funds_to_return(top_up: float, used_for_esf: float) -> float:
    """НК ст. 140 п. 3, 4: неиспользованные деньги возвращаются по заявлению в течение одного рабочего дня (не заявленные остаются обеспечением следующего периода); использованные
    по итогам периода засчитываются в уплату налога. Возвращает неиспользованную часть."""
    return max(top_up - max(used_for_esf, 0.0), 0.0)


EXPLANATION_BANNED_GROUNDS = ('invoice_court_act', 'invalid_transaction', 'no_actual_performance', 'invalid_registration')   # п. 6 ч. 1 пп. 1)-4)


def explanation_allowed(ground: str | None = None, court_established_actual_acquisition: bool = False) -> bool:
    """НК ст. 137 п. 6: пояснение на уведомление запрещается при отнесении расходов на вычеты (КПН) и в зачёт НДС: 1) на основании счёта-фактуры, действие по выписке которого признано судом
    (или постановлением о прекращении расследования по нереабилитирующим основаниям) совершённым субъектом с нарушением; 2) по сделкам, признанным недействительными судом; 3) по операциям без
    фактического исполнения с налогоплательщиком, к регистрации которого руководитель не причастен (суд); 4) по сделкам с лицами, регистрация которых признана недействительной судом.
    Ч. 2 п. 6: не распространяется на сделки, по которым судом установлено фактическое приобретение (court_established_actual_acquisition)."""
    if ground in EXPLANATION_BANNED_GROUNDS and not court_established_actual_acquisition:
        return False
    return True


def camerals_notice_executed(agree: bool, filed_report_by_notice: bool = False, paid_refunded_vat_with_penalties: bool = False, explanation_filed: bool = False,
                             self_employed_reflected_or_paid: bool = False, regime_transition_actions: bool = False, partial_eliminated: bool = False,
                             partial_explanation_for_rest: bool = False, ground: str | None = None, court_established_actual_acquisition: bool = False) -> bool:
    """НК ст. 137 п. 4: уведомление о расхождениях исполнено: 1) при согласии устранением нарушений: отчётность по уведомлению; уплата ранее возвращённого НДС с пенями; для самозанятых отражение
    данных в специальном мобильном приложении и (или) уплата налога и социальных платежей (self_employed_reflected_or_paid); действия для перехода на режим по ст. 716 (regime_transition_actions);
    2) при несогласии пояснением о причинах, не влекущих нарушения (форма и документы п. 5), кроме случаев п. 6 (explanation_allowed). Ч. 2 п. 4: при согласии в части исполнением признаётся
    устранение в части и пояснение в оставшейся части (partial_eliminated и partial_explanation_for_rest)."""
    ok_explanation = explanation_allowed(ground, court_established_actual_acquisition)
    eliminated = filed_report_by_notice or paid_refunded_vat_with_penalties or self_employed_reflected_or_paid or regime_transition_actions
    if agree and eliminated:
        return True
    if partial_eliminated and partial_explanation_for_rest and ok_explanation:
        return True
    return (not agree) and explanation_filed and ok_explanation
