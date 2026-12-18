"""КПН: избранные вычеты в упрощённом виде. Представительские расходы (НК ст. 262 п. 3), амортизация по группам
(ст. 280 п. 2, предельные нормы 10/25/40/15%), благотворительность как уменьшение дохода (ст. 337, лимит 3% налогооблагаемого дохода,
см. docs/scope.md). Стоимостный баланс считается упрощённо: на конец периода = остаток на начало + поступления - выбытия до амортизации."""
from dataclasses import dataclass
from typing import Dict

DEPR_NORMS = {'I': 0.10, 'II': 0.25, 'III': 0.40, 'IV': 0.15}     # ст. 280 п. 2, предельные нормы
REPRESENTATION_LIMIT = 0.01                                     # ст. 262 п. 3
CHARITY_LIMIT = 0.04                                            # ст. 337 п. 1 пп. 2): 4% налогооблагаемого дохода (3% для находившихся на мониторинге, пп. 1))
CHARITY_LIMIT_MONITORED = 0.03


def representation_deduction(actual: float, wage_expenses: float) -> float:
    """НК ст. 262 п. 3: вычет представительских расходов не больше 1% расходов работодателя по доходам работников (база этого 1% названа в ст. 426 пп. 1)) за период."""
    return max(min(actual, REPRESENTATION_LIMIT * wage_expenses), 0.0)


@dataclass
class DeprResult:
    depreciation: float
    closing_balance: float


def depreciation_group(group: str, opening: float, additions: float, disposals: float,
                       norm: float = None) -> DeprResult:
    """Амортизация группы: норма x стоимостный баланс на конец периода (ст. 280 п. 2). Норма не выше предельной."""
    cap = DEPR_NORMS[group]
    n = cap if norm is None else min(norm, cap)
    bal = max(opening + additions - disposals, 0.0)
    d = bal * n
    return DeprResult(d, bal - d)


def depreciation_total(groups: Dict[str, tuple]) -> float:
    """groups: {'II': (opening, additions, disposals)}."""
    return sum(depreciation_group(g, *v).depreciation for g, v in groups.items())


def charity_reduction(actual: float, taxable_income: float, monitored: bool = False, horizontal_monitoring: bool = False) -> float:
    """Уменьшение налогооблагаемого дохода на благотворительность и безвозмездно переданное НКО и социальной сфере имущество: не более 4% налогооблагаемого дохода
    (ст. 337 п. 1 пп. 2)), для состоявших на мониторинге крупных налогоплательщиков 3% (пп. 1))."""
    lim = CHARITY_LIMIT_MONITORED if (monitored and not horizontal_monitoring) else CHARITY_LIMIT
    return max(min(actual, lim * max(taxable_income, 0.0)), 0.0)


SUPPLIER_REGIMES = ('SIMPL', 'GEN', 'SE', 'OTHER')
CASH_VARIANTS = ('A', 'B')      # развилка Р-12


def purchase_deduction(amount_wo_vat: float, supplier_regime: str, cash: bool = False, vat_payer_buyer: bool = True,
                       vat_payer_seller: bool = True, mrp: int = 4325, cash_variant: str = 'B', vat_rate: float = 0.16,
                       supplier_regime_on_receipt: str | None = None, buyer_legal_entity: bool = False, seller_legal_entity: bool = False,
                       business_purpose: bool = True, actual_supply: bool = True, norm_limit: float | None = None,
                       non_depreciable_asset: bool = False, npo_329_funded: bool = False, art337_p2_pp14: bool = False,
                       national_film_337: bool = False, energy_subsidy_funded: bool = False, year: int = 2026) -> float:
    """Вычет расходов на приобретение у поставщика (НК ст. 286). supplier_regime: 'SIMPL' (упрощёнка), 'GEN', 'SE', 'OTHER'.
    ст. 286 пп. 16): расходы по приобретению у лиц на упрощёнке не вычитаются.
    Пп. 13): оплата наличными «с учетом НДС» между плательщиками НДС «в сумме, превышающей» 1000 МРП (порог сравнивается с оплатой С НДС).
    Развилка Р-12: cash_variant 'A': при превышении не вычитается весь расход по сделке; 'B' (принят): не вычитается только превышение
    (вычет не более 1000 МРП с НДС, то есть 1000 МРП / (1 + ставка НДС) без НДС).
    Условия карточки p17 (sources/nk/st_0286.txt), по умолчанию прежний результат:
    supplier_regime_on_receipt: режим поставщика «на дату получения» товаров (дата фактической передачи), работ и услуг (дата акта) (пп. 16),
      строки 20-22); задан: пп. 16) проверяется по нему, а не по supplier_regime;
    buyer_legal_entity, seller_legal_entity: пп. 13) (строка 15) требует регистрации плательщиком НДС только у индивидуального предпринимателя,
      «юридического лица» называет без этого признака: сторона-юрлицо подпадает под запрет и без регистрации по НДС;
    business_purpose=False (пп. 1)), actual_supply=False (пп. 2)), non_depreciable_asset=True (пп. 10)), npo_329_funded=True (пп. 12):
      расходы НКО за счёт доходов ст. 329 п. 1), art337_p2_pp14=True (пп. 14)), national_film_337=True (пп. 15), до 01.01.2028),
      energy_subsidy_funded=True (пп. 17), до 01.01.2029): вычета нет; сроки пп. 15), 17) по nk.core.sunset (ст. 848 п. 2) и year;
    norm_limit (пп. 4)): предельная сумма вычета по норме отнесения, превышение не вычитается.
    Значения supplier_regime, supplier_regime_on_receipt, cash_variant вне перечня: ValueError."""
    from nk.core.sunset import sunset_active
    if supplier_regime not in SUPPLIER_REGIMES:
        raise ValueError(f'supplier_regime={supplier_regime!r}: допустимо {SUPPLIER_REGIMES} (НК ст. 286 пп. 16))')
    if supplier_regime_on_receipt is not None and supplier_regime_on_receipt not in SUPPLIER_REGIMES:
        raise ValueError(f'supplier_regime_on_receipt={supplier_regime_on_receipt!r}: допустимо {SUPPLIER_REGIMES} (НК ст. 286 пп. 16))')
    if cash_variant not in CASH_VARIANTS:
        raise ValueError(f'cash_variant={cash_variant!r}: допустимо {CASH_VARIANTS} (Р-12)')
    regime = supplier_regime if supplier_regime_on_receipt is None else supplier_regime_on_receipt   # пп. 16) «на дату получения»
    if regime == 'SIMPL':
        return 0.0
    if (not business_purpose or not actual_supply or non_depreciable_asset or npo_329_funded or art337_p2_pp14
            or (national_film_337 and sunset_active('286/15', year)) or (energy_subsidy_funded and sunset_active('286/17', year))):
        return 0.0              # ст. 286 пп. 1), 2), 10), 12), 14), 15), 17)
    amount = amount_wo_vat if norm_limit is None else min(amount_wo_vat, max(norm_limit, 0.0))   # пп. 4)
    buyer_in = vat_payer_buyer or buyer_legal_entity        # пп. 13): ИП-плательщик НДС или юридическое лицо
    seller_in = vat_payer_seller or seller_legal_entity
    if cash and buyer_in and seller_in and amount_wo_vat * (1 + vat_rate) > 1000 * mrp:
        if cash_variant == 'A':
            return 0.0
        return min(amount, 1000 * mrp / (1 + vat_rate))
    return amount


# --- М-1 часть 30 (исполнитель 1): обязательный список аудитора 5, варианты с «неизвестно» через by_cases3 (nk/core/tri.py). ---
# Признак (bool) не задан (None или UNKNOWN): перебираются оба значения. Сумма, предел, год, вид: None значит то же, что в основной функции
# («предела нет», «основания нет», «не проверяется»), неизвестное значение передаётся как UNKNOWN (так стоит по умолчанию) и перебирается по
# крайним значениям. Исход известен, только если он один при всех доопределениях.
from nk.core.tri import UNKNOWN  # noqa: E402

_TF = (True, False)


def charity_reduction_3vl(actual, taxable_income, monitored=None, horizontal_monitoring=None):
    """Вариант charity_reduction с «неизвестно»: НК ст. 337 п. 1 пп. 1), 2). В основной функции лицо по умолчанию не состоит на мониторинге крупных
    налогоплательщиков (предел 4%). Здесь оба признака мониторинга не подставляются: уменьшение известно, только если оно одно при пределах 3% и 4%
    (фактическая сумма не больше 3% дохода, дохода нет, либо установлено: не на мониторинге или участник горизонтального мониторинга)."""
    from nk.core.tri import UNKNOWN, by_cases3
    if any(x is None or x is UNKNOWN for x in (actual, taxable_income)):
        return UNKNOWN
    return by_cases3(charity_reduction, {'monitored': _TF, 'horizontal_monitoring': _TF}, actual=actual, taxable_income=taxable_income,
                     monitored=monitored, horizontal_monitoring=horizontal_monitoring)


def purchase_deduction_3vl(amount_wo_vat, supplier_regime: str, cash=None, vat_payer_buyer=None, vat_payer_seller=None, mrp: int = 4325,
                           cash_variant: str = 'B', vat_rate: float = 0.16):
    """Вариант purchase_deduction с «неизвестно»: НК ст. 286 пп. 13), 16). В основной функции по умолчанию оплата безналичная, покупатель и продавец
    плательщики НДС. Здесь три признака не подставляются: вычет известен, только если он один при всех значениях незаданных (поставщик на упрощёнке: 0;
    оплата с НДС не больше 1000 МРП: вся сумма; установлено «не наличными» или одна из сторон не плательщик НДС: вся сумма)."""
    from nk.core.tri import UNKNOWN, by_cases3
    if amount_wo_vat is None or amount_wo_vat is UNKNOWN:
        return UNKNOWN
    return by_cases3(purchase_deduction, {'cash': _TF, 'vat_payer_buyer': _TF, 'vat_payer_seller': _TF}, amount_wo_vat=amount_wo_vat,
                     supplier_regime=supplier_regime, cash=cash, vat_payer_buyer=vat_payer_buyer, vat_payer_seller=vat_payer_seller, mrp=mrp,
                     cash_variant=cash_variant, vat_rate=vat_rate)
