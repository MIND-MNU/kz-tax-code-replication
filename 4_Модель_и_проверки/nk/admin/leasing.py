"""Финансовый лизинг для налогового учёта (НК ст. 212, 213, глава 20)."""
from typing import Optional

TERM_YEARS = 3
SERVICE_LIFE_SHARE = 0.75
PV_SHARE = 0.90
FIRST_YEAR_PAYMENTS_SHARE = 0.50


def is_financial_leasing(lease_law_contract: bool, secondary_or_sublease: bool = False) -> bool:
    """НК ст. 212 п. 1: финансовый лизинг - передача имущества по договору лизинга по законодательству о финансовом лизинге, а также предоставление предмета во вторичный лизинг или сублизинг."""
    return bool(lease_law_contract or secondary_or_sublease)


def lease_term_with_extension(contract_months: float, extension_right: bool, extended_months: float = 0.0) -> float:
    """НК ст. 212 п. 2: если договор даёт лизингополучателю право продления, срок финансового лизинга считается с учётом срока, на который продление фактически осуществлено."""
    return contract_months + (extended_months if extension_right else 0.0)


def subject_value(contract_value: Optional[float], payments_sum_without_vat: float) -> float:
    """НК ст. 212 п. 3: стоимость, по которой передан (получен) предмет лизинга: по договору; если не выделена - сумма всех лизинговых платежей за период лизинга без НДС. Лизингополучатель для налогового
    учёта - покупатель."""
    return contract_value if contract_value else payments_sum_without_vat


def non_lease_rental_as_services(lease_contract_ok: bool, rent_payments_without_vat: float) -> dict:
    """НК ст. 212 п. 3 последняя часть: передача по договору аренды, не соответствующему договору лизинга, рассматривается как оказание услуг, арендные платежи без НДС - плата за услуги."""
    return {'as_services': not lease_contract_ok, 'fee_for_services': rent_payments_without_vat if not lease_contract_ok else 0.0}


def meets_art213_p2(term_years: float, ownership_transfer_or_fixed_price_option: bool, term_over_75pct_of_useful_life: bool = False,
                    pv_payments_over_90pct: bool = False) -> bool:
    """НК ст. 213 п. 1, 2: для целей пп. 1) п. 2 ст. 337 и ст. 478: финансовый лизинг - договор на срок три года или более (term_years >= 3) и одно из условий: пп. 1) передача в собственность или право
    выкупа по фиксированной цене; пп. 2) срок лизинга превышает три года и более 75% срока полезной службы; пп. 3) дисконтированная стоимость платежей за срок превышает 90% стоимости имущества."""
    return term_years >= TERM_YEARS and bool(ownership_transfer_or_fixed_price_option or (term_years > TERM_YEARS and term_over_75pct_of_useful_life) or pv_payments_over_90pct)


def term_over_75pct(term_years: float, useful_life_years: float) -> bool:
    """НК ст. 213 п. 2 пп. 2): срок лизинга с даты передачи превышает три года и превышает 75% срока полезной службы предмета лизинга."""
    return term_years > TERM_YEARS and term_years > SERVICE_LIFE_SHARE * useful_life_years


def pv_over_90pct(pv_of_payments: float, asset_value: float) -> bool:
    """НК ст. 213 п. 2 пп. 3): текущая (дисконтированная) стоимость платежей за весь срок превышает 90% стоимости имущества."""
    return pv_of_payments > PV_SHARE * asset_value


def secondary_leasing_ok(same_tax_period: bool, terms_preserved: bool, quantity_ok: bool, value_ok: bool, rate_ok: bool, term_years: float) -> bool:
    """НК ст. 213 п. 2 часть вторая: вторичный лизинг: одновременно: расторжение первичного договора и заключение вторичного в одном налоговом периоде (ст. 504); сохранены условия первичного
    (кроме количества, платежей и срока); количество не больше первичного; стоимость не выше стоимости по первичному за вычетом оплаченных платежей без вознаграждения, ставка вознаграждения не выше;
    срок не менее трёх лет."""
    return bool(same_tax_period and terms_preserved and quantity_ok and value_ok and rate_ok and term_years >= TERM_YEARS)


def value_for_secondary(primary_value: float, paid_without_reward: float) -> float:
    """НК ст. 213 п. 2 часть вторая пп. 4): стоимость предмета во вторичном лизинге не больше стоимости по первичному договору за вычетом оплаченных на дату расторжения платежей без вознаграждения."""
    return max(primary_value - paid_without_reward, 0.0)


def excluded_from_financial_leasing(terminated_before_3_years: bool = False, termination_exception: bool = False, secondary_leasing: bool = False, first_year_payments_share: float = 0.0,
                                    lessee_changed_before_3_years: bool = False, lessee_reorganized: bool = False, lessor_changed: bool = False, lessor_reorganized_by_conversion: bool = False,
                                    sublease: bool = False) -> bool:
    """НК ст. 213 п. 3: не финансовый лизинг (для пп. 1) п. 2 ст. 337 и ст. 478): пп. 1) расторжение до истечения трёх лет, кроме банкротства лизингополучателя, признания физлица безвестно отсутствующим, умершим,
    недееспособным, ограниченно дееспособным, установления инвалидности I-II групп, смерти; возврата исполнительного документа лизингодателю; отказа суда во взыскании; вторичного лизинга; порчи или утраты
    в ЧС (termination_exception объединяет эти исключения); пп. 2) платежи без вознаграждения за первый год более 50% стоимости; пп. 3) смена лизингополучателя до трёх лет, кроме реорганизации;
    пп. 4) смена лизингодателя, кроме реорганизации путём преобразования; пп. 5) сублизинг сублизингодателем сублизингополучателю."""
    if terminated_before_3_years and not (termination_exception or secondary_leasing):
        return True
    if first_year_payments_share > FIRST_YEAR_PAYMENTS_SHARE:
        return True
    if lessee_changed_before_3_years and not lessee_reorganized:
        return True
    if lessor_changed and not lessor_reorganized_by_conversion:
        return True
    return bool(sublease)


def qualifies(term_years: float, ownership_option: bool, pv_over_90: bool = False, over_75: bool = False, **excl) -> bool:
    """НК ст. 213 п. 2, 3: сделка является финансовым лизингом для целей ст. 337 п. 2 пп. 1) и ст. 478, если соответствует п. 2 и не исключена п. 3."""
    return meets_art213_p2(term_years, ownership_option, over_75, pv_over_90) and not excluded_from_financial_leasing(**excl)
