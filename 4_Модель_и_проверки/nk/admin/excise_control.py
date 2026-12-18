"""НК ст. 175: контроль за подакцизными товарами: обязательная маркировка алкоголя и табака."""
from datetime import date
from nk.admin.closure import add_workdays

MARK_ALCOHOL = 'control_stamps'            # учетно-контрольные марки
MARK_TOBACCO = 'identification_means'      # средства идентификации
INDIVIDUAL_ALCOHOL_LITERS = 3              # ст. 175 п. 6 пп. 5)
INDIVIDUAL_MIN_AGE = 21
TOBACCO_MIN_AGE = 18                       # ст. 175 п. 6 пп. 5): табак от 18 лет
TOBACCO_LIMITS = {'cigarettes': 200, 'cigars': 50, 'cigarillos': 50, 'tobacco_grams': 250, 'assortment_grams': 250}   # штук, штук, штук («сигар (сигарилл)»), граммов, граммов в ассортименте


def marking_required(good: str, bulk_wine_or_beer: bool = False, exported: bool = False, duty_free_import: bool = False, temporary_import_export: bool = False,
                     transit: bool = False, individual_age: int | None = None, individual_liters: float = 0.0, tobacco_kind: str | None = None,
                     tobacco_qty: float = 0.0, for_duty_free_procedure: bool = True) -> str | None:
    """НК ст. 175 п. 3, 6: обязательной маркировке подлежат алкогольная продукция (good 'alcohol'; кроме вина наливом, виноматериала, пива и пивного напитка) учётно-контрольными марками,
    табачные изделия ('tobacco') средствами идентификации. Не подлежат: вывозимые за пределы РК, ввозимые владельцами магазинов беспошлинной торговли, во временном ввозе и вывозе, транзитом,
    ввозимые (пересылаемые) физлицом от 21 года до 3 литров алкоголя, а табак и табачные изделия физлицом от 18 лет в пределах не более 200 сигарет, или 50 сигар (сигарилл), или 250 г табака
    либо указанных изделий в ассортименте общим весом не более 250 г (пп. 5), параметры tobacco_kind, tobacco_qty). Возвращает способ маркировки или None.
    П. 6 пп. 2) (sources/nk/st_0175.txt строка 16): ввоз владельцем магазина беспошлинной торговли освобождён, только если товар «предназначен для помещения под
    таможенную процедуру беспошлинной торговли»: for_duty_free_procedure=False (владелец ввозит для обычной розницы) - маркировка нужна; по умолчанию True (прежнее).
    П. 6 пп. 5) (строка 19): «пятидесяти сигар (сигарилл)»: tobacco_kind 'cigarillos' с тем же пределом 50; tobacco_kind вне TOBACCO_LIMITS: ValueError."""
    if tobacco_kind is not None and tobacco_kind not in TOBACCO_LIMITS:
        raise ValueError(f'tobacco_kind: {tobacco_kind!r}, допустимо {tuple(TOBACCO_LIMITS)} (НК ст. 175 п. 6 пп. 5))')
    if exported or (duty_free_import and for_duty_free_procedure) or temporary_import_export or transit:
        return None
    if good == 'alcohol':
        if bulk_wine_or_beer:
            return None
        if individual_age is not None and individual_age >= INDIVIDUAL_MIN_AGE and individual_liters <= INDIVIDUAL_ALCOHOL_LITERS:
            return None
        return MARK_ALCOHOL
    if good == 'tobacco':
        if individual_age is not None and individual_age >= TOBACCO_MIN_AGE and tobacco_kind in TOBACCO_LIMITS and tobacco_qty <= TOBACCO_LIMITS[tobacco_kind]:
            return None
        return MARK_TOBACCO
    return None


def collateral_to_budget_date(obligation_failed_on: date, is_workday, emergency: bool = False) -> date | None:
    """НК ст. 175 п. 13: при неисполнении обязательства об уплате акциза (о целевом использовании марок), обеспеченного деньгами, деньги перечисляются со счёта временного размещения
    в доход бюджета по истечении пяти рабочих дней; не применяется к случаям, возникшим в результате чрезвычайных ситуаций и (или) в период чрезвычайного положения (None)."""
    if emergency:
        return None
    return add_workdays(obligation_failed_on, 5, is_workday)


def collateral_return_deadline(report_submitted: date, is_workday) -> date:
    """НК ст. 175 п. 14: возврат (зачёт) денег со счёта временного размещения в течение десяти рабочих дней после представления отчёта об исполнении обязательств."""
    return add_workdays(report_submitted, 10, is_workday)
