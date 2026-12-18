"""НДС иностранной компании при электронной торговле и услугах в электронной форме физическим лицам (НК ст. 826, 827)."""
from datetime import date
from typing import Optional
from nk.nds.core import vat_rate
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

PAYMENT_DAY = 25


# --- ст. 826 ---
def payer_status(registered_under_art102: bool, registered_under_art100_101: bool) -> bool:
    """НК ст. 826 п. 1: плательщиком НДС признаётся иностранная компания, зарегистрированная по ст. 102; к иностранной компании не относится лицо, поставленное на учёт по НДС по ст. 100 и 101."""
    return registered_under_art102 and not registered_under_art100_101


def kz_buyer(residence_kz: bool = False, bank_or_emoney_operator_in_kz: bool = False, ip_address_kz: bool = False, phone_country_code_kz: bool = False,
             goods: bool = False, reading: str = 'A', buyer_individual: bool = True, electronic_form: bool = True, payer: bool = True) -> bool:
    """НК ст. 826 п. 2: НДС исчисляется при выполнении одного из условий: местом жительства физлица-покупателя является РК; банк (или оператор электронных денег), через который оплата, находится в РК; сетевой адрес
    покупателя при приобретении зарегистрирован в РК; международный код страны телефонного номера (в т. ч. мобильного), использованного для приобретения или оплаты, присвоен РК.
    Развилка Р3.9-175 (В4-58): условия 2-4 названы только для «услуг» (st_0826 строки 6-8), вводная часть охватывает и товары. reading='A' (по умолчанию, прежнее поведение):
    условия 2-4 действуют и для товаров; reading='B': для электронной торговли товарами (goods=True) действует только условие 1 (место жительства). Для услуг ветки совпадают.
    Вводная часть п. 2 (sources/nk/st_0826.txt:4) называет ещё три условия, факты передаёт вызывающий (по умолчанию выполнены, прежнее поведение):
    buyer_individual: покупатель физическое лицо («физическим лицам»); electronic_form: электронная торговля товарами или услуга в электронной форме;
    payer: продавец плательщик НДС по п. 1 (иностранная компания, учёт по ст. 102, не по ст. 100, 101: см. payer_status). Любое из них не выполнено: False."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if not (buyer_individual and electronic_form and payer):
        return False
    if goods and reading == 'B':
        return bool(residence_kz)
    return bool(residence_kz or bank_or_emoney_operator_in_kz or ip_address_kz or phone_country_code_kz)


def invoice_required() -> bool:
    """НК ст. 826 п. 3: выписка счетов-фактур по реализованным товарам, оказанным услугам физлицам в электронной форме не требуется."""
    return False


def vat_excluded(sale_value: float, over_norm_part_paid_as_customs: float = 0.0, included_in_taxable_import_and_vat_paid: bool = False,
                 customs_paid_in_kz: bool = True, customs_as_cumulative_payment: bool = True, customs_refundable: bool = False,
                 import_vat_refundable: bool = False, taxable_import_article: str = '509', art509_payer_and_goods: bool = True,
                 offset_counts_as_paid: bool = True, pp2_reading: str = 'B') -> float:
    """НК ст. 826 п. 4: НДС не исчисляется и не уплачивается: 1) в части превышения стоимостной и (или) весовой нормы по таможенному законодательству ЕАЭС и РК, по которой пошлины и налоги уплачены в РК в виде
    совокупного таможенного платежа и не подлежат возврату; 2) если стоимость включена в облагаемый импорт по ст. 509, по которому НДС на ввозимые товары из государств ЕАЭС уплачен в бюджет РК и не подлежит
    возврату (глава 51). Возвращает базу, облагаемую в порядке раздела 21.
    Пп. 1) (sources/nk/st_0826.txt:11): часть сверх нормы исключается, только если пошлины, налоги уплачены в РК (customs_paid_in_kz), в виде совокупного
    таможенного платежа (customs_as_cumulative_payment) и не подлежат возврату (customs_refundable=False); иначе облагается вся стоимость.
    Пп. 2) (sources/nk/st_0826.txt:12): included_in_taxable_import_and_vat_paid: стоимость включена в облагаемый импорт и НДС уплачен; import_vat_refundable=True:
    налог подлежит возврату, исключение не применяется. taxable_import_article: по какой статье определён облагаемый импорт: '509' (метод зачёта, буква пп. 2))
    или '518' (общий порядок главы 52, обычный ввоз иностранной компании). Находка Н3.2-31: пп. 2) отсылает к ст. 509 и главе 51 вместо ст. 518 и главы 52;
    pp2_reading='B' (по умолчанию, по смыслу, как модель считала прежде): исключение и при '518'; 'A' (по букве): только при '509'.
    При '509': art509_payer_and_goods: ввоз подпадает под ст. 509 п. 1 (плательщик ст. 447 п. 1 пп. 1) и товар из перечня Правительства, акта в sources нет;
    иностранная компания по ст. 102 таким плательщиком не является); offset_counts_as_paid: ввоз методом зачёта идёт «без фактической уплаты» (ст. 509 п. 4,
    sources/nk/st_0509.txt:22): True (по умолчанию) считает налог уплаченным в смысле пп. 2), False: не уплачен, исключение не наступает.
    Значения taxable_import_article и pp2_reading вне перечня: ValueError."""
    if taxable_import_article not in ('509', '518'):
        raise ValueError(f"taxable_import_article={taxable_import_article!r}: допустимо '509' | '518'")
    if pp2_reading not in ('A', 'B'):
        raise ValueError(f"pp2_reading={pp2_reading!r}: допустимо 'A' | 'B'")
    if included_in_taxable_import_and_vat_paid and not import_vat_refundable:
        if taxable_import_article == '509':
            pp2 = art509_payer_and_goods and offset_counts_as_paid
        else:
            pp2 = pp2_reading == 'B'
        if pp2:
            return 0.0
    if not (customs_paid_in_kz and customs_as_cumulative_payment and not customs_refundable):
        return max(sale_value, 0.0)
    return max(sale_value - max(over_norm_part_paid_as_customs, 0.0), 0.0)


# --- ст. 827 ---
def vat_amount(taxable_base_tenge: float, year: int = 2026) -> float:
    """НК ст. 827 п. 1: НДС = ставка п. 1 ст. 503 (2026: 16%, nk/nds/core.py::vat_rate) × стоимость реализованных в электронной форме товаров, услуг. Пример: 10 000 000 тг: 1 600 000."""
    return max(taxable_base_tenge, 0.0) * vat_rate('std', year)


def to_tenge(amount_fc: float, rate_on_last_day_before_payment_date: float) -> float:
    """НК ст. 827 п. 1 часть вторая: стоимость в иностранной валюте пересчитывается по официальному курсу на последний календарный день, предшествующий дате уплаты налога (не на дату платежа покупателя: см. Н2.3-24)."""
    return amount_fc * rate_on_last_day_before_payment_date


def fx_reference_date(tax_payment_date: date) -> date:
    """НК ст. 827 п. 1 часть вторая: курс берётся на последний календарный день, предшествующий дате уплаты налога. Пример: уплата 15 сентября: курс на 14 сентября."""
    from datetime import timedelta
    return tax_payment_date - timedelta(days=1)


def payment_deadline(quarter: int, year: int, reading_64: str = 'B') -> date:
    """НК ст. 827 п. 1 часть третья: иностранная компания уплачивает НДС за каждый квартал не позднее 25 числа второго месяца, следующего за кварталом реализации (I: 25 мая, II: 25 августа, III: 25 ноября, IV: 25 февраля).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(date(year + 1, 2, PAYMENT_DAY) if quarter == 4 else date(year, quarter * 3 + 2, PAYMENT_DAY), reading_64)


def turnover_date(buyer_payment_date: date) -> date:
    """НК ст. 827 п. 2: датой совершения оборота по электронной торговле и услугам в электронной форме физлицам является дата платежа покупателя."""
    return buyer_payment_date


def refundable(paid_vat: float) -> float:
    """НК ст. 827 п. 3: уплаченные суммы НДС возврату не подлежат."""
    return 0.0
