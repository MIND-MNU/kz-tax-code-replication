"""НК ст. 110-111: применение контрольно-кассовых машин (ККМ)."""

KKM_EXEMPT_KINDS = ('individual', 'bailiff_advocate_mediator', 'public_transport_with_tickets', 'national_bank', 'second_tier_bank', 'religious_association',
                    'national_post', 'special_mobile_app')     # ст. 110 п. 2 пп. 1)-8)


def cash_register_required(kind: str, cash_settlements: bool = True, national_post_no_telecom_place: bool = False, vending_or_terminal: bool = False) -> bool:
    """НК ст. 110: денежные расчёты производятся с обязательным применением ККМ (п. 1); освобождены (п. 2): физлицо, частный судебный исполнитель, адвокат и профессиональный медиатор,
    общественный городской транспорт с выдачей билетов, Нацбанк, банк второго уровня, религиозное объединение, Национальный оператор почты (кроме расчётов в местах без сети телекоммуникаций:
    national_post_no_telecom_place), лицо, рассчитывающееся через специальное мобильное приложение. Торговые автоматы и терминалы оплаты услуг с наличными (п. 4) подлежат оснащению ККМ."""
    if not cash_settlements:
        return False
    if vending_or_terminal:
        return True
    if kind == 'national_post':
        return national_post_no_telecom_place
    return kind not in KKM_EXEMPT_KINDS


def kkm_function(no_public_telecom_network: bool) -> str:
    """НК ст. 110 п. 1, 3: ККМ с функцией фиксации и (или) передачи данных; налогоплательщик в местах без сети телекоммуникаций общего пользования применяет ККМ без передачи данных."""
    return 'without_data_transfer' if no_public_telecom_network else 'with_data_transfer'
