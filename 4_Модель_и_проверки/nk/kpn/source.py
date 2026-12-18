"""КПН, удерживаемый у источника выплаты (НК ст. 351-356). Для резидентов у источника облагаются выигрыши и вознаграждение по ставке 15%; перечень освобождений ст. 351 п. 3."""
from datetime import date, timedelta
from nk.kpn.rates import RATE_AT_SOURCE
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

TAXED_KINDS = ('winnings', 'remuneration')      # ст. 351 п. 1 (резиденты)
NONRESIDENT_KINDS = ('winnings', 'remuneration', 'income_679', 'dividends')   # п. 2 (нерезиденты, ставки по ст. 682 вне волны)
SOURCE_EXEMPT = {i: f'ст. 351 п. 3 пп. {i})' for i in range(1, 20)}


RECIPIENTS = ('resident', 'nonresident_pe', 'nonresident')   # ст. 351 п. 1; п. 2 пп. 1); п. 2 пп. 2)
INSTRUMENTS = ('debt_security', 'loan', 'deposit', 'microcredit', 'lease', 'repo', 'other')
# ст. 351 п. 3 (sources/nk/st_0351.txt, строки 18-38): по какому инструменту подпункт освобождает вознаграждение
EXEMPT_INSTRUMENTS = {9: ('debt_security',), 10: ('loan',), 11: ('loan', 'deposit'), 12: ('lease',), 13: ('repo',), 14: ('microcredit',),
                      15: ('debt_security',), 16: ('deposit',), 17: ('loan', 'microcredit'), 19: ('deposit',)}


def source_tax(kind: str, amount: float, exemption: int = 0, rate: float = RATE_AT_SOURCE, year: int = 2026, hub_participant: bool = False,
               payer_eligible: bool = True, recipient: str = 'resident', nonres_category: str | None = None, instrument: str | None = None,
               npo_excluded_form: bool = False, listed_on_accrual_date: bool = True, recipient_resident_bank: bool = True,
               recipient_pawnshop: bool = False) -> float:
    """НК ст. 351 п. 1, 3, ст. 352 п. 1: КПН у источника = ставка 15% x выплата вида winnings или remuneration; не облагаются виды из перечня п. 3 (exemption = номер подпункта; пп. 19) до 01.01.2027, ст. 848 п. 2 пп. 1): с 2027 года (year) облагается).
    пп. 16): абзац второй (некоммерческие организации) без срока, абзац третий (участники "Астана Хаб", hub_participant=True) до 01.01.2029 (ст. 848 п. 2 пп. 3)).
    Пример: вознаграждение по депозиту участнику "Астана Хаб" 10 000 000 тг в 2028: 0; в 2029: 1 500 000. Пример: вознаграждение по вкладу организации устойчивости 1 000 000 000 тг в 2026: 0; в 2027: 150 000 000.
    Условия по тексту (sources/nk/st_0351.txt):
    - п. 1 (строка 2): выплата «юридическим лицом – резидентом ..., юридическим лицом – нерезидентом, осуществляющим деятельность ... через постоянное учреждение»
      (payer_eligible=False: платит физлицо, ИП или нерезидент без ПУ: 0);
    - recipient: 'resident' (п. 1), 'nonresident_pe' (п. 2 пп. 1), как резидент), 'nonresident' (п. 2 пп. 2), без ПУ: налог по ставкам ст. 682
      (ст. 357 п. 1 пп. 3)) через nk.nonres.rates.tax_at_source, категория nonres_category обязательна, например 'loan_or_debt_interest' 10 %);
      освобождения п. 3 к нему не применяются (I11b, возврат аудитора; было допущение «применяются»): оговорка «если иное не предусмотрено пунктом 3»
      стоит в п. 1 и п. 2 пп. 1) (строки 2, 6), в п. 2 пп. 2) (строка 7) её нет; освобождения доходов нерезидента даёт ст. 681 (свой перечень,
      повторяющий часть п. 3: государственные эмиссионные бумаги ст. 681 пп. 14), бумаги в официальном списке биржи пп. 7));
    - п. 3 освобождает только вознаграждение (все пп. 1)-19)): выигрыш облагается при любом exemption;
    - instrument (None: инструмент соответствует подпункту, как раньше): пп. 9), 15) долговые ценные бумаги, пп. 16), 19) депозит (вклад), пп. 11) кредит
      (заём) или депозит, пп. 10) кредит, пп. 12) лизинг, пп. 13) репо, пп. 14) микрокредит, пп. 17) кредит или микрокредит; иной инструмент: облагается;
    - пп. 9) listed_on_accrual_date (бумага в официальном списке биржи РК на дату начисления); пп. 11) recipient_resident_bank (получатель банк-резидент);
      пп. 14) recipient_pawnshop (ломбард: освобождения нет); пп. 16) абзац второй npo_excluded_form (НКО в форме АО, учреждения или потребительского
      кооператива, кроме ОСИ и КСК: освобождения нет).
    Недопустимые recipient, instrument: ValueError."""
    if recipient not in RECIPIENTS:
        raise ValueError(f'recipient={recipient!r}: допустимо {RECIPIENTS}')
    if instrument is not None and instrument not in INSTRUMENTS:
        raise ValueError(f'instrument={instrument!r}: допустимо {INSTRUMENTS} или None')
    if kind not in (NONRESIDENT_KINDS if recipient == 'nonresident' else TAXED_KINDS):
        raise ValueError(kind)
    if not payer_eligible:          # ст. 351 п. 1, п. 2 пп. 1), 2): плательщик не из перечня, у источника не облагается
        return 0.0
    if exemption and exemption not in SOURCE_EXEMPT:
        raise KeyError(exemption)
    if exemption and recipient != 'nonresident':          # ст. 351 п. 2 пп. 2): оговорки о п. 3 нет (I11b)
        from nk.core.sunset import sunset_active
        key = '351/3/16/абз3' if (exemption == 16 and hub_participant) else f'351/3/{exemption}'
        ok = kind == 'remuneration'                                       # п. 3: только вознаграждение
        ok = ok and (instrument is None or instrument in EXEMPT_INSTRUMENTS.get(exemption, INSTRUMENTS))
        ok = ok and not (exemption == 9 and not listed_on_accrual_date)
        ok = ok and not (exemption == 11 and not recipient_resident_bank)
        ok = ok and not (exemption == 14 and recipient_pawnshop)
        ok = ok and not (exemption == 16 and not hub_participant and npo_excluded_form)
        if ok and sunset_active(key, year):
            return 0.0
    if recipient == 'nonresident':  # ст. 351 п. 2 пп. 2), ст. 357 п. 1 пп. 3): ставки ст. 682
        if nonres_category is None:
            raise ValueError('recipient=nonresident: укажите nonres_category (категория ставки ст. 682, nk.nonres.rates.CATEGORIES)')
        from nk.nonres.rates import tax_at_source
        return tax_at_source(nonres_category, amount, year=year)
    return max(amount, 0.0) * rate


def must_withhold(payment_date_known: bool = True) -> bool:
    """НК ст. 352 п. 2: агент обязан удержать налог при выплате доходов, указанных в ст. 351 п. 1 и 2 (в день выплаты)."""
    return payment_date_known


def transfer_deadline(payment_month_end: date, reading_64: str = 'B') -> date:
    """НК ст. 355 п. 1: перечисление не позднее 25 календарных дней после окончания месяца выплаты.
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    return shift_64(payment_month_end + timedelta(days=25), reading_64)


def return_deadline(quarter_end: date, reading_64: str = 'B') -> date:
    """НК ст. 356: расчёт по КПН у источника не позднее 15 числа второго месяца, следующего за отчётным периодом (кварталом).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt:7): срок исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    y, m = quarter_end.year, quarter_end.month + 2
    if m > 12:
        y, m = y + 1, m - 12
    return shift_64(date(y, m, 15), reading_64)


def depository_receipts_refund(withheld: float, resident_docs: bool, within_limitation: bool = True) -> float:
    """НК ст. 354 п. 3-4: излишне удержанный налог по дивидендам на акции, являющиеся базовым активом депозитарных расписок, возвращается резиденту при документах
    (право собственности, резидентство, получение дохода) в пределах исковой давности."""
    return withheld if (resident_docs and within_limitation) else 0.0


# --- М-1 часть 29: варианты с «неизвестно» (nk/core/tri.py) ---
def source_tax_3vl(kind: str, amount, exemption=None, rate: float = RATE_AT_SOURCE, year: int = 2026, hub_participant=None):
    """Вариант source_tax с «неизвестно»: НК ст. 351 п. 1, 3, ст. 352 п. 1. exemption: номер подпункта п. 3 ст. 351, 0 (установлено, что выплата в перечень
    не входит) или None/UNKNOWN (не установлено; в основной функции по умолчанию 0, то есть налог удерживается). hub_participant (пп. 16) абзац третий,
    срок до 01.01.2029) нужен только при exemption=16. Не установлено, входит ли выплата в перечень: UNKNOWN, кроме неположительной выплаты (налог 0 при
    любом ответе). Сумма выплаты не задана: UNKNOWN."""
    from nk.core.tri import UNKNOWN, by_cases3
    if kind not in TAXED_KINDS:
        raise ValueError(kind)
    if amount is None or amount is UNKNOWN:
        return UNKNOWN
    if exemption is None or exemption is UNKNOWN:
        return 0.0 if max(amount, 0.0) * rate == 0.0 else UNKNOWN
    return by_cases3(source_tax, {'hub_participant': (True, False)}, kind=kind, amount=amount, exemption=exemption, rate=rate, year=year,
                     hub_participant=hub_participant)


def depository_receipts_refund_3vl(withheld, resident_docs=None, within_limitation=None):
    """Вариант depository_receipts_refund с «неизвестно»: НК ст. 354 п. 3-4. Документы резидента и соблюдение срока исковой давности (в основной функции
    срок по умолчанию «соблюдён») не подставляются: установленное отсутствие любого условия даёт 0; оба установлены: сумма удержанного; иначе UNKNOWN.
    Удержано 0: возврат 0 при любом ответе. Сумма не задана: UNKNOWN."""
    from nk.core.tri import UNKNOWN, by_cases3
    if withheld is None or withheld is UNKNOWN:
        return UNKNOWN
    return by_cases3(depository_receipts_refund, {'resident_docs': (True, False), 'within_limitation': (True, False)}, withheld=withheld,
                     resident_docs=resident_docs, within_limitation=within_limitation)
