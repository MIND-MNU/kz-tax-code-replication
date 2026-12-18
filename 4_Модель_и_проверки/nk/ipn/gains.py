"""Доход от прироста стоимости (НК ст. 382-386): первоначальная стоимость и доход по видам имущества.

Общая схема для недвижимости, транспорта, золота, доли участия: доход = max(цена - первоначальная стоимость, 0)
при реализации; при вкладе в уставный капитал цена = min(стоимость вклада, сумма, в счёт которой передано)."""
from dataclasses import dataclass
from datetime import date
from typing import Optional
from .property import held_at_least
from nk.core.tri import UNKNOWN, or3


def gain_on_sale(price: float, cost: float) -> float:
    """НК ст. 383 п. 2 пп. 1), ст. 384 п. 2 пп. 1), ст. 385 п. 2 пп. 1), ст. 386 п. 2 пп. 1)."""
    return max(price - cost, 0.0)


def gain_on_contribution(contribution_value: float, paid_for: float, cost: float) -> float:
    """НК ст. 383 п. 2 пп. 2), ст. 384 п. 2 пп. 2), ст. 385 п. 2 пп. 2), ст. 386 п. 2 пп. 2):
    стоимость вклада, но не более суммы, в счёт оплаты которой передано имущество, минус первоначальная стоимость."""
    return max(min(contribution_value, paid_for) - cost, 0.0)


def gift_cost(kind: str, previously_taxed: Optional[float] = None, market_inherited: Optional[float] = None,
              assessed: Optional[float] = None, cadastre: Optional[float] = None) -> float:
    """Первоначальная стоимость имущества, полученного безвозмездно, последовательно по подпунктам:
    недвижимость, НК ст. 383 п. 5: 1) включённая ранее в доход; 2) рыночная (наследство, благотворительность);
    3) оценочная (объект налога на имущество); 4) кадастровая (земельный участок); 5) ноль.
    Транспорт (ст. 384 п. 5) и золото (ст. 385 п. 5): 1), 2), затем ноль. kind: 'real_estate', 'land', 'vehicle', 'gold'.
    Производные инструменты (НК ст. 388 п. 4 пп. 4), 5), п. 6) и цифровые активы (ст. 389 п. 4 пп. 4), 5), п. 6): те же 1), 2), затем ноль.
    Ст. 388, 389 п. 4 пп. 1)-3) решает вызывающий: передаёт cost в derivative_gain / gain_on_sale.
    Ст. 388 п. 5 (ПФИ, права на которые или сделки по которому зарегистрированы в компетентном органе государства с льготным налогообложением)
    и ст. 389 п. 5 (цифровые активы, полученные из источников в таком государстве) - два разных условия, в derivative_gain и digital_asset_gain."""
    if previously_taxed is not None:
        return previously_taxed
    if market_inherited is not None:
        return market_inherited
    if kind == 'real_estate' and assessed is not None:
        return assessed
    if kind == 'land' and cadastre is not None:
        return cadastre
    return 0.0


def real_estate_cost(documented: Optional[float] = None, fallback: Optional[float] = None,
                     preferential_jurisdiction: bool = False, in_kz: bool = True,
                     area_share: float = 1.0, special_case: Optional[int] = None,
                     builder_is_ip: bool = False, legalization_fee_paid: bool = True, debt_from_income: bool = False,
                     appraisal_timely: bool = True, late_appraisal: str = 'keep') -> float:
    """НК ст. 383: п. 3 документально подтверждённая цена приобретения; п. 4 особые случаи (fallback: оценочная или
    кадастровая стоимость, цена ДДУ, рыночная стоимость построенного дома и т. п.); п. 6 льготная юрисдикция: ноль;
    п. 7 ничего не применимо: ноль; п. 8 часть объекта пропорционально площади.
    Ст. 383 п. 3 «если иное не установлено пунктами 4-6»: случаи п. 4 (special_case = номер подпункта 1)-10), значение в fallback) имеют приоритет над документальной
    ценой; исключение пп. 4) (оценочная, кадастровая стоимость): только при отсутствии документов. Пример: ИЖС, рыночная стоимость на дату права 35 000 000, документы на
    затраты 20 000 000, продажа через год за 40 000 000: special_case=2: стоимость 35 000 000, доход 5 000 000 (ИПН 500 000).
    Условия подпунктов п. 4 (sources/nk/st_0383.txt, строки 18-27): пп. 1) только «физическим лицом, не являющимся индивидуальным предпринимателем»
    (builder_is_ip=True: не применяется); пп. 2) «на территории Республики Казахстан», пп. 4)-6) «в Республике Казахстан» (in_kz=False: не применяется);
    пп. 3) только если «отсутствует цена (стоимость) приобретения и исполнено обязательство по уплате сбора за легализацию» (documented задан или
    legalization_fee_paid=False: не применяется); пп. 10) только по задолженности, «возникшей не в связи с получением дохода» (debt_from_income=True:
    не применяется). Неприменимый случай: стоимость по п. 3 (documented), нет её: п. 7 ноль. П. 7 только для имущества «расположенного в Республике
    Казахстан» (строка 36): для имущества за рубежом без документов и без применимого случая правила в ст. 383 нет: ValueError.
    Ст. 383 п. 9 пп. 1) ч. 3 (строка 41): рыночная стоимость (пп. 2)) определяется «не позднее срока, установленного для представления декларации о доходах
    и имуществе»; последствие опоздания (appraisal_timely=False) норма не называет: late_appraisal='keep' (по умолчанию: стоимость берётся) или
    'not_applicable' (пп. 2) не применяется, стоимость по п. 3).
    special_case вне 1-10: ValueError."""
    if special_case is not None and special_case not in range(1, 11):
        raise ValueError(f'special_case: подпункт ст. 383 п. 4 от 1 до 10 или None, получено {special_case!r}')
    if late_appraisal not in ('keep', 'not_applicable'):
        raise ValueError(f"late_appraisal: 'keep' или 'not_applicable', получено {late_appraisal!r}")
    if preferential_jurisdiction:
        return 0.0
    case_given = special_case is not None and fallback is not None
    applicable = case_given
    if case_given:
        if special_case == 1 and builder_is_ip:
            applicable = False
        if special_case in (2, 4, 5, 6) and not in_kz:
            applicable = False
        if special_case == 2 and not appraisal_timely and late_appraisal == 'not_applicable':
            applicable = False
        if special_case in (3, 4) and documented is not None:
            applicable = False
        if special_case == 3 and not legalization_fee_paid:
            applicable = False
        if special_case == 10 and debt_from_income:
            applicable = False
    if applicable:
        return fallback * area_share
    # случай п. 4 назван, но не применим: его стоимость не первоначальная, берётся п. 3, затем п. 7
    base = documented if (case_given or documented is not None) else fallback
    if base is None:
        if not in_kz:
            raise ValueError('ст. 383 п. 7: нулевая стоимость только для имущества в РК; для имущества за рубежом без документов правила нет')
        base = 0.0
    return base * area_share


def vehicle_import_cost(purchase: float, vat_excise: float = 0.0, customs: float = 0.0,
                        from_eaeu: bool = True) -> float:
    """НК ст. 384 п. 6: цена приобретения + НДС и акциз при ввозе + (если не из ЕАЭС) таможенные и утилизационные платежи."""
    return purchase + vat_excise + (0.0 if from_eaeu else customs)


def vehicle_gain_taxable(price: float, cost: float, kind: str, reg: Optional[date], sale: date,
                         mode: str = 'calendar') -> float:
    """НК ст. 384 п. 1: kind 'kz' (регистрация в РК: доход, если срок менее 1 года), 'foreign' (иностранная
    регистрация: всегда), 'vessel' (суда, космические объекты, трубопроводы: всегда)."""
    g = gain_on_sale(price, cost)
    if kind == 'kz' and reg is not None and held_at_least(reg, sale, 1, mode):
        return 0.0
    return g


def share_cost(parts: list, fraction_sold: float = 1.0) -> float:
    """НК ст. 386 п. 3: первоначальная стоимость доли участия = сумма применимых частей (пп. 1)-8), «и (или)»),
    пропорционально выбывающей доле. Нет применимых частей: ноль (п. 5). Элемент parts: число или пара (стоимость имущества или денег, сумма в счёт оплаты доли):
    по пп. 2), 3) часть берётся «но не более суммы, в счет оплаты которой передано имущество (переданы деньги)».
    Пример: земля по акту 10 000 000 в оплату доли 6 000 000: часть 6 000 000."""
    total = 0.0
    for x in parts:
        total += min(x[0], x[1]) if isinstance(x, tuple) else x
    return total * fraction_sold


def ddu_assignment_exempt(contract_date: date, assignment: date, reg_acquired_via_assignment: Optional[date] = None,
                          mode: str = 'calendar', transition_841: bool = False, boundary: str = 'A') -> bool:
    """НК ст. 382 п. 6: дохода нет при уступке права требования по ДДУ, если от заключения договора (пп. 1)) или от
    приобретения права уступкой (пп. 2)) до уступки прошло три года и более.
    transition_841, boundary (по умолчанию False, 'A': прежний результат): передаются в property.held_at_least: НК ст. 841 пп. 2) (sources/nk/st_0841.txt
    строки 20-26): договор (приобретение права уступкой) до 1 января 2026 года и уступка до 1 января 2028 года: «два года и более»."""
    start = reg_acquired_via_assignment or contract_date
    return held_at_least(start, assignment, 3, mode, transition_841, boundary)


def housing_exempt_ddu(reg: Optional[date], contract: Optional[date], sale: date, mode: str = 'calendar', transition_841: bool = False,
                       boundary: str = 'A') -> bool:
    """НК ст. 382 п. 5 пп. 2): жильё по ДДУ: собственность два года и более с регистрации ИЛИ три года и более
    с даты договора (или приобретения права уступкой).
    transition_841, boundary (по умолчанию False, 'A': прежний результат): передаются в property.held_at_least: НК ст. 841 пп. 1) (sources/nk/st_0841.txt
    строки 7-14, редакция пп. 2) п. 5 ст. 382): регистрация до 1 января 2026 года: один год; договор или уступка до 1 января 2026 года: два года
    (реализация до 1 января 2028 года)."""
    if reg is not None and held_at_least(reg, sale, 2, mode, transition_841, boundary):
        return True
    return contract is not None and held_at_least(contract, sale, 3, mode, transition_841, boundary)


def securities_gain(results: list[float], privileged_results: list[float] = ()) -> tuple[float, float]:
    """НК ст. 387 п. 2-4: результат каждой операции выбытия может быть отрицательным; суммы по обычным и по
    льготируемым бумагам считаются раздельно за налоговый период; положительная сумма доход, иначе ноль.
    Убыток в следующий период не переносится (в норме переноса нет). Возвращает (обычные, льготируемые).
    Льготируемые (privileged_results): прирост стоимости бумаг в официальных списках фондовой биржи и акций или долей участников
    Центра, освобождение до 1 января 2066 года (Конст. закон «О МФЦА» ст. 6 п. 7 пп. 1), 2); sources/v4/mfca_konst_zakon_rus.txt);
    признак передаёт вызывающий."""
    return max(sum(results), 0.0), max(sum(privileged_results), 0.0)


def fifo_cost(lots: list[tuple[float, float]], units_sold: float) -> float:
    """НК ст. 387 п. 5-6: списание в хронологическом порядке поступления (ФИФО). lots: (штук, первоначальная
    стоимость лота) в порядке поступления; возвращает первоначальную стоимость проданных штук."""
    cost, left = 0.0, units_sold
    for qty, lot_cost in lots:
        if left <= 0:
            break
        take = min(qty, left)
        cost += lot_cost * take / qty
        left -= take
    return cost


def sme_asset_gain(price: float, cost: float) -> float:
    """НК ст. 390 п. 2: ИП на упрощёнке и КФХ: прирост по каждому активу, положительная разница (без зачёта между активами).
    Первоначальная стоимость: затраты на приобретение и т. п. (п. 3), безвозмездно полученный (п. 4), наследство (п. 5);
    ноль в случаях п. 6 (параметр cost=0)."""
    return max(price - cost, 0.0)


def derivative_gain(price: float, cost: float, settled_by_underlying: bool = False,
                    underlying_gain: Optional[float] = None, registered_in_preferential: bool = False,
                    purpose_underlying: Optional[bool] = None, purpose_rule: str = 'p1',
                    contribution_paid_for: Optional[float] = None) -> float:
    """НК ст. 388 п. 1-2: доход по производному финансовому инструменту, исполнение которого не через базовый актив:
    max(цена - первоначальная стоимость, 0). Если ПФИ применяется для приобретения или реализации базового актива
    (settled_by_underlying), он учитывается по нормам для базового актива (п. 1 ч. 2): доход берётся из расчёта по правилам
    этого актива (underlying_gain, считает вызывающий: ст. 383-387, 389).
    НК ст. 388 п. 5: у ПФИ (кроме исполняемых поставкой базового актива), права на которые или сделки по которому зарегистрированы
    в компетентном органе государства с льготным налогообложением (registered_in_preferential), первоначальная стоимость равна нулю.
    Два признака ст. 388 п. 1 (sources/nk/st_0388.txt, строки 2-3): ч. 1 исключает ПФИ, «исполнение которых происходит путем приобретения
    или реализации базового актива» (settled_by_underlying); ч. 2 отсылает к нормам базового актива ПФИ, который «применяется в целях
    приобретения или реализации базового актива» (purpose_underlying; None: как settled_by_underlying). ПФИ в целях базового актива, исполненный
    расчётом без поставки: ч. 1 его не исключает, ч. 2 отсылает к активу; переключатель purpose_rule: 'p1' (по умолчанию: доход по ст. 388,
    цена - стоимость) или 'p2' (доход по нормам базового актива, underlying_gain).
    НК ст. 388 п. 2 пп. 2) (строка 6): передача в качестве вклада в уставный капитал (contribution_paid_for: сумма, в счёт оплаты которой передан ПФИ;
    price: стоимость вклада по акту): доход = max(min(стоимость вклада, сумма оплаты) - первоначальная стоимость, 0)."""
    if purpose_rule not in ('p1', 'p2'):
        raise ValueError(f"purpose_rule: 'p1' или 'p2', получено {purpose_rule!r}")
    if registered_in_preferential and not settled_by_underlying:
        cost = 0.0
    if settled_by_underlying or (purpose_underlying and purpose_rule == 'p2'):
        if underlying_gain is None:
            raise ValueError('для поставочного ПФИ нужен расчёт по правилам базового актива (underlying_gain)')
        return underlying_gain
    if contribution_paid_for is not None:
        return gain_on_contribution(price, contribution_paid_for, cost)
    return gain_on_sale(price, cost)


def derivative_gain_3vl(price: float, cost: float, settled_by_underlying=UNKNOWN, underlying_gain=None, registered_in_preferential=UNKNOWN):
    """НК ст. 388 п. 1-2, 5 с «неизвестно» (М-1): поставочность (settled_by_underlying) и регистрация в льготном государстве могут быть не заданы
    (None или UNKNOWN). Неизвестная поставочность: если доход при расчёте без базового актива равен underlying_gain (заданному), он и возвращается,
    иначе UNKNOWN. Неизвестная льготная регистрация: оба варианта первоначальной стоимости (cost и 0), результат один: возвращается, иначе UNKNOWN."""
    def unk(x):
        return x is None or x is UNKNOWN
    if settled_by_underlying is True:
        return derivative_gain(price, cost, True, underlying_gain, registered_in_preferential is True)
    if unk(settled_by_underlying):
        if underlying_gain is None or underlying_gain is UNKNOWN:
            return UNKNOWN  # поставочный ПФИ учитывается по базовому активу (ст. 388 п. 1 ч. 2), без underlying_gain доход неизвестен
        if unk(registered_in_preferential):
            r = {gain_on_sale(price, cost), gain_on_sale(price, 0.0)}
        else:
            r = {derivative_gain(price, cost, False, None, registered_in_preferential)}
        r.add(underlying_gain)
        return r.pop() if len(r) == 1 else UNKNOWN
    if unk(registered_in_preferential):
        a, b = gain_on_sale(price, cost), gain_on_sale(price, 0.0)
        return a if a == b else UNKNOWN
    return derivative_gain(price, cost, False, None, registered_in_preferential)


def digital_asset_gain_3vl(price: float, cost: float, from_preferential_source=UNKNOWN):
    """НК ст. 389 п. 5 с «неизвестно» (М-1): источник получения цифровых активов в льготном государстве не задан (None или UNKNOWN): первоначальная
    стоимость cost или 0; результат один (например, cost = 0 или цена не выше cost при нулевой цене): возвращается, иначе UNKNOWN."""
    if from_preferential_source is None or from_preferential_source is UNKNOWN:
        a, b = gain_on_sale(price, cost), gain_on_sale(price, 0.0)
        return a if a == b else UNKNOWN
    return digital_asset_gain(price, cost, from_preferential_source)


def digital_asset_gain(price: float, cost: float, from_preferential_source: bool = False) -> float:
    """НК ст. 389 п. 5: первоначальная стоимость цифровых активов, полученных из источников в государстве с льготным налогообложением
    (from_preferential_source), равна нулю; иначе прирост max(цена - первоначальная стоимость, 0) (п. 2-4 решает вызывающий через cost).
    Условие не то же, что в ст. 388 п. 5 (там регистрация прав или сделки, здесь источник получения)."""
    return gain_on_sale(price, 0.0 if from_preferential_source else cost)


def _known(x) -> bool:
    return x is not None and x is not UNKNOWN


def vehicle_gain_taxable_3vl(price: float, cost: float, kind: str, reg=None, sale=None, mode: str = 'calendar'):
    """НК ст. 384 п. 1 с «неизвестно» (М-1): для регистрации в РК ('kz') срок владения менее 1 года считается от даты регистрации.
    Дата регистрации или продажи не задана (None или UNKNOWN): если доход по расчёту равен нулю, исход 0.0 при любой дате,
    иначе UNKNOWN. Иностранная регистрация и суда: дата не нужна. При заданных датах совпадает с vehicle_gain_taxable."""
    g = gain_on_sale(price, cost)
    if kind != 'kz':
        return g
    if not (_known(reg) and _known(sale)):
        return 0.0 if g == 0 else UNKNOWN
    return vehicle_gain_taxable(price, cost, kind, reg, sale, mode)


def ddu_assignment_exempt_3vl(contract_date=None, assignment=None, reg_acquired_via_assignment=None, mode: str = 'calendar',
                              transition_841: bool = False, boundary: str = 'A'):
    """НК ст. 382 п. 6 с «неизвестно» (М-1): дата отсчёта (пп. 2) приобретение права уступкой, иначе пп. 1) заключение договора)
    или дата уступки не задана: UNKNOWN. Заданные даты: как ddu_assignment_exempt."""
    if reg_acquired_via_assignment is UNKNOWN:
        return UNKNOWN  # уступка была, дата приобретения права неизвестна: подмена датой договора неверна
    start = reg_acquired_via_assignment if _known(reg_acquired_via_assignment) else contract_date
    if not (_known(start) and _known(assignment)):
        return UNKNOWN
    return held_at_least(start, assignment, 3, mode, transition_841, boundary)      # ст. 841 пп. 2) при transition_841


def housing_exempt_ddu_3vl(reg=None, contract=None, sale=None, mode: str = 'calendar', transition_841: bool = False, boundary: str = 'A'):
    """НК ст. 382 п. 5 пп. 2) с «неизвестно» (М-1): два года с регистрации ИЛИ три года с договора. Дата не задана (None или UNKNOWN):
    это основание неизвестно; одно установленное основание даёт True, иначе при неизвестном хотя бы одном UNKNOWN."""
    if not _known(sale):
        return UNKNOWN
    a = held_at_least(reg, sale, 2, mode, transition_841, boundary) if _known(reg) else UNKNOWN      # ст. 841 пп. 1) при transition_841
    b = held_at_least(contract, sale, 3, mode, transition_841, boundary) if _known(contract) else UNKNOWN
    return or3(a, b)


def gift_cost_3vl(kind: str, previously_taxed=UNKNOWN, market_inherited=UNKNOWN, assessed=UNKNOWN, cadastre=UNKNOWN):
    """Вариант gift_cost с «неизвестно» (М-1 часть 60, НК ст. 383 п. 5, ст. 384 п. 5, ст. 385 п. 5): у каждого основания три состояния: число (основание есть,
    стоимость такая), None (установлено, что основания нет) и UNKNOWN (по умолчанию: не установлено, есть ли основание и какова стоимость).
    Подпункты идут «последовательно в порядке расположения»: до первого основания с числом. Если раньше него стоит неустановленное основание, стоимость
    может быть любой: UNKNOWN. Основание, не относящееся к виду имущества (оценочная стоимость не для 'real_estate', кадастровая не для 'land'), не нужно.
    Все применимые основания отсутствуют: 0.0 (нулевая стоимость «во всех остальных случаях»).
    Пример: транспорт получен в дар, включение в доход и наследование не установлены: UNKNOWN (исходная функция дала бы 0 и налог со всей выручки)."""
    seq = [previously_taxed, market_inherited]
    if kind == 'real_estate':
        seq.append(assessed)
    if kind == 'land':
        seq.append(cadastre)
    for v in seq:
        if v is UNKNOWN:
            return UNKNOWN
        if v is not None:
            return v
    return 0.0


def real_estate_cost_3vl(documented=UNKNOWN, fallback=UNKNOWN, preferential_jurisdiction=UNKNOWN, in_kz: bool = True,
                         area_share: float = 1.0, special_case=UNKNOWN):
    """Вариант real_estate_cost с «неизвестно» (М-1 часть 60, НК ст. 383 п. 3-8). Факты: documented (документально подтверждённая цена, п. 3), fallback
    (стоимость особого случая п. 4), special_case (номер подпункта п. 4): число, None (установлено: документов нет, такой стоимости нет, ни один случай п. 4
    не применим) или UNKNOWN (по умолчанию: не установлено); preferential_jurisdiction (п. 6): True, False, None или UNKNOWN.
    Что известно при неизвестном: льготная юрисдикция установлена: 0.0 при любом остальном; доля площади 0 (п. 8): 0.0; неустановленная сумма, которая по
    порядку п. 3-4 была бы взята, может быть любой: UNKNOWN; неизвестен случай п. 4: исход известен, только если порядок «п. 4 раньше документов» и порядок
    «документы раньше» дают одну сумму; неизвестна льготная юрисдикция: исход известен, только если и без неё стоимость 0.
    Пример: документы на 20 000 000, особый случай и юрисдикция не заданы: UNKNOWN (исходная функция дала бы 20 000 000); документов нет, случаев п. 4 нет,
    юрисдикция не задана: 0.0 (п. 6 и п. 7 дают одно и то же)."""
    pref = UNKNOWN if preferential_jurisdiction is None else preferential_jurisdiction
    if pref is True or area_share == 0:
        return 0.0

    def pick(first, second):
        for v in (first, second):
            if v is UNKNOWN:
                return UNKNOWN
            if v is not None:
                return v
        return 0.0
    # special_case None, 3 или 4 (пп. 3), 4): только при отсутствии документов): сначала документы, затем fallback; иной случай п. 4: сначала fallback
    by_docs, by_case = pick(documented, fallback), pick(fallback, documented)
    if special_case is UNKNOWN:
        base = by_docs if (by_docs is not UNKNOWN and by_case is not UNKNOWN and by_docs == by_case) else UNKNOWN
    else:
        base = by_docs if special_case is None or special_case in (3, 4) else by_case   # пп. 3), 4): только без цены приобретения
    if base is UNKNOWN:
        return UNKNOWN
    cost = base * area_share
    if pref is UNKNOWN:
        return 0.0 if cost == 0 else UNKNOWN
    return cost


def vehicle_import_cost_3vl(purchase: float, vat_excise: float = 0.0, customs: float = 0.0, from_eaeu=UNKNOWN):
    """Вариант vehicle_import_cost с «неизвестно» (М-1 часть 60, НК ст. 384 п. 6 пп. 3)): таможенные и утилизационные платежи входят в стоимость только
    «в случае ввоза транспортных средств с территории государства, не являющегося членом ЕАЭС». Откуда ввезено (from_eaeu), не задано (None или UNKNOWN):
    при нулевых платежах стоимость известна, иначе UNKNOWN. Пример: цена 5 000 000, НДС и акциз 800 000, таможенные и утилизационные платежи 600 000,
    страна ввоза не задана: UNKNOWN (5 800 000 или 6 400 000; исходная функция дала бы 5 800 000)."""
    from nk.core.tri import by_cases3
    return by_cases3(vehicle_import_cost, {'from_eaeu': (True, False)}, purchase=purchase, vat_excise=vat_excise, customs=customs, from_eaeu=from_eaeu)
