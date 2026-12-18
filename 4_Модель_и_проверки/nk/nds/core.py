"""НДС: регистрация по порогу (НК ст. 99 п. 4, ст. 101 п. 1), ставки (ст. 503), расчёт (ст. 502), пропорциональный метод зачёта (ст. 488).
Обороты и суммы налога подаются агрегатами. МРП 4325 (закон о бюджете, ст. 7)."""
from dataclasses import dataclass
from nk.ipn.params import Params
from nk.admin.registration import VAT_NOT_REGISTERED_SUBJECTS

P = Params()
REG_THRESHOLD_MRP = 10000          # НК ст. 99 п. 4 пп. 2)
RATE_STD = 0.16                    # ст. 503 п. 1
RATE_REDUCED = {2026: 0.05, 2027: 0.10}   # ст. 503 п. 2 (лекарства, медизделия, медуслуги)
RATE_PRESS = 0.10                  # ст. 503 п. 3


def reg_threshold(p: Params = P) -> float:
    return REG_THRESHOLD_MRP * p.mrp


REGISTER_SUBJECTS = ('taxpayer',) + VAT_NOT_REGISTERED_SUBJECTS   # 'taxpayer': иной налогоплательщик; остальные ст. 99 п. 3 пп. 1)-5)


def must_register(cum_turnover: float, p: Params = P, subject: str = 'taxpayer', turnover_outside_count: float = 0.0,
                  deal_over_threshold: float = 0.0) -> bool:
    """НК ст. 101 п. 1: оборот превышает предельный порог (строго больше).
    cum_turnover: оборот нарастающим итогом (ст. 99 п. 4 пп. 1)); turnover_outside_count: часть cum_turnover вне периода счёта ст. 101 п. 2
    (до даты регистрации юрлица или постановки на учёт ИП, пп. 1), 2); на спецрежиме до перехода, пп. 3); в прошлых календарных годах, пп. 4)
    «с 1 января текущего календарного года»): в оборот не входит. Дату начала счёта даёт nk/admin/registration.py::vat_turnover_start.
    subject (ст. 99 п. 3): 'state_institution', 'structural_unit_resident', 'private_practice', 'special_regime', 'individual' постановке не
    подлежат (False при любом обороте); 'taxpayer' (по умолчанию) иной налогоплательщик; иное значение: ValueError.
    deal_over_threshold: сумма сделки, которую лицо совершает (ст. 101 п. 4): сделка сверх порога обязывает подать заявление до оборота по ней.
    Срок заявления (ст. 101 п. 3, пять рабочих дней со дня превышения) функция не возвращает: nk/admin/registration.py::vat_registration_deadline."""
    if subject not in REGISTER_SUBJECTS:
        raise ValueError(f'subject={subject!r}: допустимо {REGISTER_SUBJECTS}')
    if subject in VAT_NOT_REGISTERED_SUBJECTS:
        return False                                            # ст. 99 п. 3: «не подлежат»
    if deal_over_threshold > reg_threshold(p):
        return True                                             # ст. 101 п. 4
    return cum_turnover - turnover_outside_count > reg_threshold(p)


VAT_RATE_FIRST_YEAR = 2026          # НК ст. 848 п. 1: кодекс вводится в действие с 1 января 2026 года; ставки ст. 503 п. 2 «с 1 января 2026 года»
READINGS_474_28 = ('A', 'B')       # развилка Р4.2в-1 (docs/v4/razvilki.md): к чему относится условие лицензии в ст. 474 пп. 28)


def vat_rate(kind: str = 'std', year: int = 2026, gobmp: bool = False, seller_licensed: bool = True, medical_service: bool = False,
             is_import: bool = False, reading_474_28: str = 'A', domestic_press: bool = True, zero_confirmed: bool = True) -> float:
    """НК ст. 503: 'std' 16% (п. 1); 'reduced' 5% с 2026, 10% с 2027 (п. 2); 'press' 10% (п. 3); 'zero' 0 (п. 4).
    Год раньше 2026: ValueError (ставок прежнего кодекса в sources нет; ст. 503 п. 2 «с 1 января 2026 года», ст. 503 п. 5 пп. 2) ставка на дату
    приобретения основного средства до 2026 года здесь не считается).
    'reduced' (ст. 503 п. 2, sources/nk/st_0503.txt:3-9):
    gobmp: лекарство или медуслуга в рамках ГОБМП и ОСМС, для орфанных и социально значимых заболеваний (ст. 474 пп. 28), ст. 479 п. 1 пп. 17));
    medical_service: медицинская услуга (пп. 2)), иначе лекарство, медизделие (пп. 1)); seller_licensed: продавец субъект здравоохранения с лицензией
    на медицинскую деятельность; is_import: импорт (ст. 479 п. 1 пп. 17): освобождение лекарств ГОБМП без условия лицензии).
    Освобождённый оборот (ст. 474 пп. 28), ст. 479 п. 1 пп. 17)) налога не даёт: возвращается 0.0. Медуслуга без лицензии: не пп. 2), ставка п. 1, 16%.
    Лекарство ГОБМП у продавца без лицензии: развилка Р4.2в-1, reading_474_28: 'A' (по умолчанию) лицензия нужна и для лекарств: освобождения нет,
    5% тоже нет (исключение «за исключением товаров, предусмотренных подпунктом 28) статьи 474»): 16%; 'B' лицензия только для услуг: освобождено, 0.0.
    'press' (ст. 503 п. 3): только отечественные периодические печатные издания (domestic_press), иностранные по п. 1, 16%.
    'zero' (ст. 503 п. 4 ч. 2): нулевой оборот не подтверждён по главе 47 (zero_confirmed=False): ставка п. 1, 16%."""
    if reading_474_28 not in READINGS_474_28:
        raise ValueError(f'reading_474_28={reading_474_28!r}: допустимо {READINGS_474_28}')
    if year < VAT_RATE_FIRST_YEAR:
        raise ValueError(f'year={year}: ставки ст. 503 действуют с 1 января 2026 года (ст. 848 п. 1), прежнего кодекса в sources нет')
    if kind == 'std':
        return RATE_STD
    if kind == 'reduced':
        if gobmp:
            if is_import and not medical_service:
                return 0.0                                     # ст. 479 п. 1 пп. 17): импорт лекарств ГОБМП освобождён
            if seller_licensed or (reading_474_28 == 'B' and not medical_service):
                return 0.0                                     # ст. 474 пп. 28): освобождено
            return RATE_STD                                    # Р4.2в-1 вариант А, медуслуга ГОБМП без лицензии: ст. 503 п. 2 не применяется
        if medical_service and not seller_licensed:
            return RATE_STD                                    # ст. 503 п. 2 пп. 2): только субъект здравоохранения с лицензией
        return RATE_REDUCED[min(year, 2027)]                   # 10% с 2027 бессрочно (ст. 503 п. 2)
    if kind == 'press':
        return RATE_PRESS if domestic_press else RATE_STD      # ст. 503 п. 3: «отечественных»
    if kind == 'zero':
        return 0.0 if zero_confirmed else RATE_STD             # ст. 503 п. 4 ч. 2
    raise ValueError(kind)


def credit_allowed(credit: float, taxable_turnover: float, exempt_turnover: float, separate_taxable_turnover: float = 0.0,
                   separate_exempt_turnover: float = 0.0) -> float:
    """Пропорциональный метод (ст. 488 п. 1): НДСрз = НДСзач x Облагаемый / Общий. Нулевая ставка входит в облагаемый оборот.
    Нет оборота по реализации: весь зачёт.
    НК ст. 488 п. 1 ч. 3 (sources/nk/st_0488.txt:8): лица ст. 487 п. 2 (банки, МФО, лизингодатели и др.) не учитывают в Ообл и Ооб обороты, по которым
    ведут раздельный учёт по ст. 489: separate_taxable_turnover и separate_exempt_turnover (части taxable_turnover и exempt_turnover на раздельном учёте)
    вычитаются; расчёт nk/nds/credit_methods.py::proportional_credit. Пример: НДС 100 000, облагаемый 600 000, необлагаемый 400 000, из него 200 000 по
    залоговому имуществу банка: 100 000 x 600 000 / 800 000 = 75 000 (без исключения 60 000)."""
    from nk.nds.credit_methods import proportional_credit
    total = taxable_turnover + exempt_turnover
    if total == 0:
        return credit
    if separate_taxable_turnover or separate_exempt_turnover:
        return proportional_credit(credit, taxable_turnover, total, separate_taxable_turnover,
                                   separate_taxable_turnover + separate_exempt_turnover)[0]
    return credit * (taxable_turnover / total)


@dataclass
class VatResult:
    accrued: float
    credit_allowed: float
    payable: float          # > 0 к уплате, < 0 превышение зачёта
    credit_not_allowed: float
    additional_credit: float = 0.0   # ст. 490 п. 4: дополнительный зачёт (НДСдз), уже вычтен в payable


CREDIT_METHODS = ('proportional', 'separate')       # ст. 487 п. 1: пропорциональный метод (ст. 488) или раздельный учёт (ст. 489)


def vat_period(turnover_std: float = 0.0, turnover_reduced: float = 0.0, turnover_zero: float = 0.0,
               exempt_turnover: float = 0.0, credit: float = 0.0, year: int = 2026, turnover_press: float = 0.0,
               zero_confirmed: bool = True, nonresident_purchase: float = 0.0, credit_method: str = 'proportional',
               credit_taxable_use: float = 0.0, credit_exempt_use: float = 0.0, separate_taxable_turnover: float = 0.0,
               separate_exempt_turnover: float = 0.0, additional_credit_490: bool = False, excess_carried_490: float = 0.0,
               doubtful_reduction: float = 0.0, doubtful_reduction_rate: float = RATE_STD,
               prior_turnover_std: float | None = None) -> VatResult:
    """НК ст. 502 п. 1-2: начислено - разрешённый к зачёту - дополнительный зачёт (ст. 490). Обороты без НДС.
    Ставки ст. 503 (vat_rate): год раньше 2026 ValueError. turnover_press: отечественные периодические издания, 10% (ст. 503 п. 3).
    zero_confirmed=False: нулевой оборот не подтверждён по главе 47, облагается по 16% (ст. 503 п. 4 ч. 2).
    nonresident_purchase: оборот по приобретению работ, услуг у нерезидента (ст. 449 п. 1 пп. 2), ст. 454): НДС за нерезидента 16% (ст. 502 п. 4,
    nk/nds/payment.py::vat_for_nonresident) входит в начисленное и в облагаемый оборот пропорции ст. 488 (Ообл: «сумма облагаемого оборота»).
    credit_method (ст. 487 п. 1): 'proportional' (по умолчанию, ст. 488); 'separate' раздельный учёт (ст. 489 п. 2): credit_taxable_use НДС по товарам для
    облагаемого оборота, credit_exempt_use для необлагаемого, остаток credit общего назначения делится пропорцией (nk/nds/credit_methods.py::separate_accounting_credit);
    иное значение ValueError. separate_taxable_turnover, separate_exempt_turnover: обороты лиц ст. 487 п. 2 на раздельном учёте, вне Ообл и Ооб (ст. 488 п. 1 ч. 3).
    additional_credit_490: лицо ст. 490 п. 1 (право проверяет nk/nds/credit_methods.py::additional_credit_eligible), весь облагаемый оборот периода по
    деятельности п. 1: НДСдз = (НДСобл - НДСрз - НДСпр) x 80% (ст. 490 п. 4), excess_carried_490 это НДСпр.
    doubtful_reduction: уменьшение облагаемого оборота по сомнительному требованию (ст. 465), НДС по ставке на дату оборота doubtful_reduction_rate
    (ст. 465 п. 2, nk/nds/turnover_size.py::doubtful_claim_vat_reduction; для лекарств, проданных в 2026, vat_rate('reduced', 2026)).
    prior_turnover_std: ранее отражённый облагаемый оборот: отрицательная корректировка turnover_std не больше его (ст. 464 п. 6,
    nk/nds/turnover_size.py::adjust_turnover)."""
    from nk.nds.credit_methods import additional_credit, separate_accounting_credit
    from nk.nds.payment import vat_for_nonresident
    from nk.nds.turnover_size import adjust_turnover, doubtful_claim_vat_reduction
    if credit_method not in CREDIT_METHODS:
        raise ValueError(f'credit_method={credit_method!r}: допустимо {CREDIT_METHODS}')
    if prior_turnover_std is not None and turnover_std < 0:
        turnover_std = adjust_turnover(prior_turnover_std, turnover_std, 'other')          # ст. 464 п. 6
    accrued = (turnover_std * vat_rate('std', year) + turnover_reduced * vat_rate('reduced', year)
               + turnover_press * vat_rate('press', year) + turnover_zero * vat_rate('zero', year, zero_confirmed=zero_confirmed)
               + vat_for_nonresident(nonresident_purchase) - doubtful_claim_vat_reduction(doubtful_reduction, doubtful_reduction_rate))
    taxable = turnover_std + turnover_reduced + turnover_zero + turnover_press + nonresident_purchase - doubtful_reduction
    if credit_method == 'separate':
        if separate_taxable_turnover or separate_exempt_turnover:
            raise ValueError('раздельный учёт ст. 489: Ообл лиц ст. 487 п. 2 определяется по ст. 489 п. 2 пп. 3), не по ст. 488 п. 1 ч. 3')
        allowed = separate_accounting_credit(credit_taxable_use, credit_exempt_use, credit - credit_taxable_use - credit_exempt_use,
                                             taxable, taxable + exempt_turnover)[0]
    else:
        allowed = credit_allowed(credit, taxable, exempt_turnover, separate_taxable_turnover, separate_exempt_turnover)
    extra = additional_credit(accrued, allowed, excess_carried_490) if additional_credit_490 else 0.0
    return VatResult(accrued, allowed, accrued - allowed - extra, credit - allowed, extra)
