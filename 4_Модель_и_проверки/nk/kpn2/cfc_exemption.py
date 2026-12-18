"""КПН: контролируемые иностранные компании, общие положения и освобождение (НК ст. 333, 334)."""
from typing import Optional

ELIMINATION_METHODS = ('exemption_art334', 'adjustment_art335_p3', 'reduction_art335_p5', 'credit_art346_p4')
EFFECTIVE_RATE_THRESHOLD = 0.20      # ст. 334 п. 1 пп. 3), 4)
PASSIVE_SHARE_THRESHOLD = 0.20       # ст. 334 п. 1 пп. 5)
CONDITIONS = ('indirect_via_resident', 'indirect_via_non_controlled_person', 'pe_taxed_at_20_in_cfc_state', 'taxed_at_20_in_controlled_person_state', 'passive_income_share_below_20',
              'aifc_investment_resident')


def double_taxation_methods() -> tuple:
    """НК ст. 333: двойное налогообложение финансовой прибыли КИК или ПУ КИК устраняется: 1) освобождением по ст. 334; 2) корректировкой прибыли до налогообложения КИК при условиях п. 3 ст. 335; 3) уменьшением
    прибыли по п. 5 ст. 335; 4) зачётом налога по п. 4 ст. 346 (в КПН: nk/kpn/payment.py::cfc_credit_kpn)."""
    return ELIMINATION_METHODS


def exemption_condition_met(condition: str, effective_rate: Optional[float] = None, passive_share: Optional[float] = None, haven_registered: bool = False,
                            holds: bool = True) -> bool:
    """НК ст. 334 п. 1: освобождается от налогообложения в РК финансовая прибыль КИК или ПУ КИК при выполнении любого из условий: 1) косвенное участие или контроль резидента через другого резидента
    ('indirect_via_resident'); 2) косвенное участие или контроль через лицо, не являющееся контролируемым лицом ('indirect_via_non_controlled_person'); 3) прибыль ПУ КИК облагалась налогом на прибыль в государстве
    регистрации КИК, создавшей ПУ, по эффективной ставке 20% и более ('pe_taxed_at_20_in_cfc_state': effective_rate >= 0,20); 4) прибыль облагалась в государстве регистрации контролируемого лица, через которое
    резидент косвенно владеет, по эффективной ставке 20% и более ('taxed_at_20_in_controlled_person_state'); 5) доля пассивных доходов КИК или ПУ КИК (кроме зарегистрированных в государствах с льготным
    налогообложением) менее 20% ('passive_income_share_below_20': passive_share < 0,20 и не haven_registered); 6) прямое и (или) косвенное владение или контроль инвестиционным резидентом МФЦА
    ('aifc_investment_resident')."""
    if condition not in CONDITIONS:
        raise ValueError(condition)
    if condition in ('indirect_via_resident', 'indirect_via_non_controlled_person', 'aifc_investment_resident'):
        return holds
    if condition in ('pe_taxed_at_20_in_cfc_state', 'taxed_at_20_in_controlled_person_state'):
        return effective_rate is not None and effective_rate >= EFFECTIVE_RATE_THRESHOLD
    return passive_share is not None and passive_share < PASSIVE_SHARE_THRESHOLD and not haven_registered


def exemption_applies(conditions_met: list, documents_present: bool, translated_to_kk_or_ru: bool = True) -> bool:
    """НК ст. 334 п. 1-2: освобождение применяется при выполнении одного из условий п. 1 и наличии у резидента документов п. 2 (с обязательным переводом на казахский или русский язык) по применяемому
    подпункту."""
    return any(conditions_met) and documents_present and translated_to_kk_or_ru


def required_documents(condition: str, withholding_tax_included_in_effective_rate: bool = False) -> list:
    """НК ст. 334 п. 2: документы по применяемому подпункту п. 1. пп. 1)-2): копии документов о косвенном участии или контроле либо документ за подписью первого руководителя с организационной структурой
    консолидированной группы; пп. 3): утверждённая отдельная отчётность КИК, создавшей ПУ; отчётность ПУ; документ или пояснительная записка аудитора о включении прибыли ПУ; копии документов об уплате налога
    на прибыль; пп. 4): консолидированная отчётность контролируемого лица, отдельная отчётность КИК или ПУ, документ или записка аудитора о включении в консолидированную прибыль, документы об уплате налога;
    пп. 5): отдельная отчётность КИК или ПУ, документ или записка аудитора с разбивкой по видам пассивного дохода. При включении налога у источника в эффективную ставку (пп. 3), 4)): документы об
    удержании и перечислении налога у источника и документ или записка аудитора о включении этих доходов в прибыль до налогообложения."""
    base = {'indirect_via_resident': ['документы о косвенном участии или контроле либо организационная структура консолидированной группы'],
            'indirect_via_non_controlled_person': ['документы о косвенном участии или контроле либо организационная структура консолидированной группы'],
            'pe_taxed_at_20_in_cfc_state': ['отдельная отчётность КИК', 'отчётность ПУ', 'документ о включении прибыли ПУ в прибыль КИК', 'документы об уплате налога на прибыль'],
            'taxed_at_20_in_controlled_person_state': ['консолидированная отчётность контролируемого лица', 'отдельная отчётность КИК или ПУ', 'документ о включении в консолидированную прибыль',
                                                       'документы об уплате налога на прибыль'],
            'passive_income_share_below_20': ['отдельная отчётность КИК или ПУ', 'документ или записка аудитора с разбивкой по видам пассивного дохода'],
            'aifc_investment_resident': []}[condition]
    docs = list(base)
    if withholding_tax_included_in_effective_rate and condition in ('pe_taxed_at_20_in_cfc_state', 'taxed_at_20_in_controlled_person_state'):
        docs += ['документы об удержании и перечислении налога у источника выплаты', 'документ или записка аудитора о включении доходов с налогом у источника в прибыль до налогообложения']
    return docs
