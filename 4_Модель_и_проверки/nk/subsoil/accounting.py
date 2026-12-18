"""Раздельный налоговый учёт недропользователей (НК ст. 757, 758)."""
from datetime import date
from typing import Optional
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

METHODS = {1: 'direct_income', 2: 'production_volume', 3: 'direct_expense', 4: 'one_expense_item', 5: 'headcount', 6: 'reserves', 7: 'other'}   # ст. 757 п. 12
SEPARATE_ACCOUNT_TAXES = ('kpn', 'subscription_bonus', 'historic_costs', 'ndpi', 'excess_profit', 'ant', 'other_contract_regime')   # п. 4
EXEMPT_CONTRACT_KINDS = ('common_minerals', 'nonmetal_solid_row13', 'groundwater', 'therapeutic_mud', 'underground_structures')   # п. 2 часть первая
PROTECTED_MARKUP = 0.20     # п. 13 часть четвёртая
CONFIDENTIALITY_YEARS = 5   # п. 6 часть вторая


CONTRACT_KINDS = ('hydrocarbons', 'solid_minerals', 'other_special') + EXEMPT_CONTRACT_KINDS
# налоги вне перечня п. 4: исчисляются в целом по всей деятельности (п. 5 пп. 2)), раздельного учёта по контракту нет
OTHER_TAXES = ('vat', 'excise', 'rent_export', 'property', 'land', 'transport', 'social', 'ipn', 'other')


def separate_accounting_required(contract_kind: str, low_profit_or_special_field: bool = False, differing_regime: bool = False, tax: str = 'kpn',
                                 field_group_one_contract: bool = True, part_of_main_contract: bool = False) -> bool:
    """НК ст. 757 п. 1, 2: раздельный учёт по каждому контракту; а также по низкорентабельному, высоковязкому, обводнённому, малодебитному или выработанному
    месторождению (части), если налоги по нему считаются иначе. п. 2: не распространяется на контракты по общераспространённым ПИ, нерудным твёрдым ПИ (строка 13
    таблицы пп. 1) п. 1 ст. 781), подземным водам, лечебным грязям, подземным сооружениям, кроме требований по учёту НДПИ по этим контрактам (tax='ndpi').
    п. 4: раздельный учёт только по налогам перечня (SEPARATE_ACCOUNT_TAXES); налог из OTHER_TAXES (НДС и др.): False (п. 5 пп. 2)); иное значение tax или
    contract_kind (вне CONTRACT_KINDS): ValueError.
    п. 1: группа месторождений или часть месторождения ('other_special') выделяется только при деятельности по ней в рамках одного контракта
    (field_group_one_contract, по умолчанию True). Оценка «низкорентабельное, высоковязкое, обводнённое, малодебитное, выработанное» это факт
    low_profit_or_special_field: критериев в кодексе нет, низкорентабельные определяет Правительство (ст. 753 п. 4; акта в sources нет, Н3.5-52).
    п. 2 ч. 2: операции по контракту из ч. 1 п. 2, являющиеся частью деятельности по контракту на УВ или ТПИ (part_of_main_contract=True), отражаются в
    раздельном учёте того контракта: True."""
    if tax not in SEPARATE_ACCOUNT_TAXES and tax not in OTHER_TAXES:
        raise ValueError(f'tax: допустимо {SEPARATE_ACCOUNT_TAXES + OTHER_TAXES}, получено {tax!r}')
    if contract_kind not in CONTRACT_KINDS:
        raise ValueError(f'contract_kind: допустимо {CONTRACT_KINDS}, получено {contract_kind!r}')
    if tax not in SEPARATE_ACCOUNT_TAXES:          # НК ст. 757 п. 4, п. 5 пп. 2)
        return False
    if contract_kind in EXEMPT_CONTRACT_KINDS:
        return part_of_main_contract or tax == 'ndpi'   # п. 2 ч. 2; ч. 1: кроме НДПИ
    if contract_kind != 'other_special':
        return True
    return bool(low_profit_or_special_field and differing_regime and field_group_one_contract)


def share_percent(part: float, whole: float) -> float:
    """НК ст. 757 п. 12 последняя часть: удельный вес определяется в процентах до одной сотой доли (0,01%): округление математическое. Пример: 1/3 -> 33,33."""
    if whole <= 0:
        return 0.0
    return round(100.0 * part / whole + 1e-12, 2)


def allocate(amount: float, parts: dict) -> dict:
    """НК ст. 757 п. 10, 12: распределение общего или косвенного дохода (расхода) между контрактами (и внеконтрактной деятельностью для общих) по удельному весу
    метода п. 12 (пп. 1)-6): доля каждого в сумме показателей, округлённая до 0,01%. Метод и показатели вход. Остаток от округления не распределяется
    (сумма долей может отличаться от 100%): Н2-4-10."""
    total = sum(parts.values())
    return {k: amount * share_percent(v, total) / 100.0 for k, v in parts.items()}


def classify_and_allocate(direct: dict, indirect_total: float, indirect_parts: dict, general_total: float, general_parts: dict) -> dict:
    """НК ст. 757 п. 10: прямые доходы и расходы относятся в полном объёме только к своей деятельности (direct: деятельность -> сумма); косвенные распределяются только
    между контрактами (indirect_parts без внеконтрактной); общие между контрактной и внеконтрактной (general_parts с ключом 'non_contract')."""
    if 'non_contract' in indirect_parts and indirect_parts['non_contract']:
        raise ValueError('косвенные доходы и расходы между внеконтрактной деятельностью не распределяются (ст. 757 п. 10)')
    out = dict(direct)
    for k, v in allocate(indirect_total, indirect_parts).items():
        out[k] = out.get(k, 0.0) + v
    for k, v in allocate(general_total, general_parts).items():
        out[k] = out.get(k, 0.0) + v
    return out


def kpn_taxable_total(contract_results: dict, non_contract_result: float = 0.0) -> dict:
    """НК ст. 757 п. 5 пп. 2), 4), п. 6: КПН считается в целом по деятельности недропользователя, но убытки по конкретному контракту в целом не учитываются
    (компенсируются только за счёт доходов по этому же контракту позже, ст. 339); результат внеконтрактной деятельности включается как есть.
    contract_results: контракт -> налогооблагаемый результат за период. Пример: контракт А +100, контракт Б -60, внеконтрактный +20: итог 120 (а не 60);
    убыток Б 60 переносится по Б. Возвращает итог и переносимые убытки по контрактам."""
    carry = {k: -v for k, v in contract_results.items() if v < 0}
    total = sum(v for v in contract_results.values() if v > 0) + non_contract_result
    return {'taxable_total': total, 'loss_carry': carry}


def geology_loss_window(transfer_year: int) -> tuple:
    """НК ст. 757 п. 6 часть вторая: убытки по лицензии на геологическое изучение недр покрываются доходами от реализации геологической информации в течение
    пяти последовательных лет со дня её передачи в уполномоченный орган (срок конфиденциальности). Возвращает (первый, последний год)."""
    return transfer_year, transfer_year + CONFIDENTIALITY_YEARS


def production_cost_excludes(storage_transport_sale: float, unrelated_costs: float, general_admin_not_in_inventory: float, borrowing: float,
                             total_costs: float) -> float:
    """НК ст. 757 п. 9 пп. 5): производственная себестоимость добычи, первичной переработки, подготовки углеводородов: затраты по МСФО непосредственно связанные,
    без хранения, транспортировки, реализации; прочих несвязанных; общеадминистративных, не входящих в себестоимость запасов; затрат по займам."""
    return max(total_costs - storage_transport_sale - unrelated_costs - general_admin_not_in_inventory - borrowing, 0.0)


def contract_income_from_sale(price: float, cost: float, world_price_below_cost_export: bool = False, state_preemptive_gas: bool = False,
                              art239_income: Optional[float] = None) -> float:
    """НК ст. 757 п. 13: для КПН доход от реализации добытых углеводородов и минерального сырья после первичной переработки по контракту определяется по цене
    реализации с учётом трансфертного ценообразования, но не ниже производственной себестоимости. Если сырой газ приобретается национальным оператором по
    преимущественному праву государства, или экспорт нефти идёт при мировой цене ниже себестоимости, доход определяется по ст. 239 (art239_income вход)."""
    if state_preemptive_gas or world_price_below_cost_export:
        if art239_income is None:
            raise ValueError('нужен доход по ст. 239')
        return art239_income
    return max(price, cost)


def internal_transfer_income(actual_cost: float) -> float:
    """НК ст. 757 п. 13 часть четвёртая: передача для переработки другому лицу (без перехода права собственности), другому подразделению или на собственные нужды:
    доход равен фактической производственной себестоимости, увеличенной на 20%. Пример: 1000 -> 1200. Иное технологическое подразделение: обогатительная фабрика,
    перерабатывающий, производственный или металлургический цех (завод)."""
    return actual_cost * (1 + PROTECTED_MARKUP)


def non_contract_addition(actual_income_after_processing: float, contract_income_recognised: float) -> float:
    """НК ст. 757 п. 13 последняя часть: в СГД по внеконтрактной деятельности включается разница между фактическим доходом от реализации продуктов
    последующей переработки и доходом, включённым по контрактной деятельности. Пример: 1500 - 1200 = 300."""
    return actual_income_after_processing - contract_income_recognised


def strategic_partner_income_is_contract(income_from_write_off: float) -> float:
    """НК ст. 757 п. 7: доход от списания стратегическим партнёром обязательства национальной компании по недропользованию (или её дочернего лица) по инвестиционному
    финансированию (с вознаграждением) относится к доходу по контрактной деятельности."""
    return income_from_write_off


def techno_mineral_to_non_contract() -> str:
    """НК ст. 757 п. 8: доходы и расходы по переработке техногенных минеральных образований - во внеконтрактную деятельность."""
    return 'non_contract'


def combined_contract_on_reissue(licenses: int) -> int:
    """НК ст. 758 п. 1: при переоформлении контракта на лицензию в налоговом периоде переоформления контракт и лицензия - единая контрактная деятельность;
    при двух и более лицензиях - отдельная единая деятельность по каждой лицензии. Возвращает число единых контрактных деятельностей в этом периоде."""
    return max(licenses, 1)


def reissue_notification_deadline(reissue_year: int, reading_64: str = 'B') -> date:
    """НК ст. 758 п. 3 часть вторая, п. 7: уведомление о методах не позднее 31 марта года, следующего за годом переоформления.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(reissue_year + 1, 3, 31), reading_64)


def reissue_method(notified_method: Optional[int], notified_on: Optional[date], reissue_year: int, for_balances: bool = False) -> int:
    """НК ст. 758 п. 3, 7: метод распределения общих и косвенных доходов, расходов, балансов, ликвидационного фонда и убытков при переоформлении: выбранный и
    уведомленный в срок (методы пп. 1)-5) п. 12 ст. 757 для балансов, фонда, убытков); без уведомления в срок - метод пп. 1) (удельный вес прямых доходов).
    В п. 3 ссылка «сроки, указанные в части первой пункта 7» неточна (срок в части первой п. 7: Н2-4-11)."""
    if notified_method is None or notified_on is None or notified_on > reissue_notification_deadline(reissue_year):
        return 1
    if for_balances and notified_method not in (1, 2, 3, 4, 5):
        return 1
    return notified_method


def reissue_split(value: float, shares: dict) -> dict:
    """НК ст. 758 п. 2, 4, 5, 6: объекты налогообложения, стоимостный баланс (на 1 января года переоформления), накопленный ликвидационный фонд (включается в СГД лицензий
    года переоформления), убытки с прошлых периодов распределяются между лицензиями по выбранному методу; при одной лицензии переходят целиком."""
    return allocate(value, shares) if len(shares) > 1 else {k: value for k in shares}


def reissue_fund_income(fund_balance_jan1: float, shares: dict, reissue_year: int, year: int) -> dict:
    """НК ст. 758 п. 5, 7: средства ликвидационного фонда, накопленные на 1 января года переоформления контракта на лицензионный режим, распределяются на лицензии по п. 12 ст. 757 (метод
    один с п. 7: shares - доли по методу, при одной лицензии весь фонд) и включаются в совокупный годовой доход таких лицензий в году переоформления; в иные годы дохода по этой норме нет.
    Пример: фонд 50 000 000, две лицензии (60% и 40%): 30 000 000 и 20 000 000; одна лицензия: 50 000 000."""
    if year != reissue_year:
        return {k: 0.0 for k in shares}
    return reissue_split(fund_balance_jan1, shares)


def license_gross_income_with_fund(other_gross_income: float, fund_income: float) -> float:
    """НК ст. 758 п. 5: совокупный годовой доход лицензии в году переоформления = прочий доход + доля накопленных средств ликвидационного фонда (подаётся в расчёт КПН по лицензии)."""
    return other_gross_income + max(fund_income, 0.0)

