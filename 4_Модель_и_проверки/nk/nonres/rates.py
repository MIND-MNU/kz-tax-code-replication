"""Ставки подоходного налога у источника выплаты нерезидентам (НК ст. 682)."""
from typing import Optional

MRP_2026 = 4325
ASTANA_HUB_UNTIL = 2029     # ст. 682 п. 3 часть 1: действует до 01.01.2029 (НК ст. 848 п. 2 пп. 3))
CATEGORIES = ('other', 'insurance', 'reinsurance', 'carriage', 'gain_dividend_interest_royalty', 'royalty_interest', 'dividend_25', 'loan_or_debt_interest',
              'art693_p3', 'gambling')


def _tiered(income: float, limit_mrp: int, low: float, high: float, mrp: int, persons: int = 1, ytd_before: float = 0.0) -> float:
    """Шкала ст. 682 п. 1 пп. 6), 8): до limit_mrp МРП ставка low, сверх: налог с порога + high с превышения.
    persons: число иностранцев, на которых поровну распределяется доход (ст. 693 п. 3 ч. 2: 80% выплаты «распределяется равными долями на всех иностранных граждан»):
    шкала применяется к доле каждого, налог = persons x налог(доля); по умолчанию 1 (прежнее поведение).
    ytd_before: облагаемый доход того же получателя, ранее выплаченный в том же финансовом году: налог с текущей выплаты = налог(ytd_before + income) - налог(ytd_before)
    (порог считается нарастающим итогом за год, МРП «на 1 января соответствующего финансового года», sources/nk/st_0682.txt строка 18); по умолчанию 0 (каждая выплата отдельно)."""
    if persons < 1:
        raise ValueError(f'persons: не меньше 1, получено {persons!r}')
    cap = limit_mrp * mrp

    def _t(x: float) -> float:
        if x <= cap:
            return x * low
        return cap * low + (x - cap) * high
    if persons > 1:
        return persons * (_t(ytd_before / persons + income / persons) - _t(ytd_before / persons))
    return _t(ytd_before + income) - _t(ytd_before)


def tax_at_source(category: str, income: float, mrp: int = MRP_2026, haven: bool = False, astana_hub_art17: bool = False, has_pe: bool = False,
                  year: int = 2026, treaty_rate: Optional[float] = None, haven_priority: bool = True, pe_exclusion_whole_article: bool = False,
                  astana_shares_or_dividends: bool = True, ytd_before: float = 0.0, treaty_reading: str = 'A') -> float:
    """НК ст. 682: налог у источника по доходам нерезидента из источников в РК.
    п. 1: пп. 1) 20% прочие доходы ст. 679 (кроме пп. 2-9); пп. 2) страховые премии по страхованию 15%; пп. 3) перестрахование 5%; пп. 4) международная перевозка 5%;
    пп. 5) прирост стоимости, дивиденды, вознаграждения, роялти 15% (кроме пп. 6, 7); пп. 6) дивиденды лицу, прямо или косвенно владеющему не менее 25% капитала
    резидента: до 230 000 МРП включительно 5%, свыше: налог с 230 000 МРП + 15% с превышения; пп. 7) вознаграждения по кредитам (займам) и долговым ценным бумагам 10%;
    пп. 8) доходы по п. 3 ст. 693 (иностранцы, направленные нерезидентом): до 8 500 МРП включительно 10%, свыше: налог с 8 500 МРП + 15% с превышения; пп. 9) выигрыши
    в азартной игре и пари 10%. МРП на 1 января финансового года (для пп. 6, 8). Право применить ставку международного договора: treaty_rate.
    п. 2: доходы лица льготного государства 20%. п. 3 ч. 1: 5% с прироста стоимости акций и долей юрлиц ст. 17 («Астана Хаб») и дивидендов от них (до 01.01.2029).
    п. 3 ч. 2: положение статьи не распространяется на нерезидента с постоянным учреждением: налог у источника не удерживается (0.0): развилка Р2-3-2:
    pe_exclusion_whole_article False: исключается только п. 3; True: вся статья. Развилка Р2-3-1: haven_priority True: п. 2 (20%) выше п. 3.
    astana_shares_or_dividends (п. 3 ч. 1, sources/nk/st_0682.txt строка 35): 5% только приросту стоимости акций и долей участия юрлиц ст. 17 и дивидендам от них;
    False: доход категории иной (роялти, вознаграждение, прирост иного имущества) от того же лица, ставка п. 1 (15%); по умолчанию True (прежнее поведение).
    treaty_rate (п. 1 последняя часть, строка 31, «вправе применить ставки, установленные международным договором»; ст. 22 п. 5): право налогоплательщика, поэтому
    применяется меньшая из ставки договора и ставки Кодекса (с учётом п. 2 и п. 3): договор 0% к дивидендам участника ст. 17: 0; договор 10% к перевозке (5%): 5%.
    ytd_before: для шкал пп. 6), 8) облагаемый доход того же получателя, ранее выплаченный в том же году (нарастающий итог, _tiered); по умолчанию 0.
    Развилка Р3.9-К682 (I11b, переключатель варианта Б): treaty_reading 'A' (по умолчанию) меньшая из ставок договора и Кодекса («вправе применить»,
    ст. 682 п. 1, sources/nk/st_0682.txt:31); 'B' ставка договора всегда, в том числе выше ставки Кодекса (приоритет договора, ст. 22 п. 5,
    sources/nk/st_0022.txt:6). Пример: перевозка 1 000 000, договор 10 %: А 50 000, Б 100 000. Иное значение ValueError."""
    if category not in CATEGORIES:
        raise ValueError(category)
    if treaty_reading not in ('A', 'B'):
        raise ValueError(f"treaty_reading={treaty_reading!r}: допустимо 'A' или 'B' (развилка Р3.9-К682)")
    income = max(income, 0.0)
    if has_pe and pe_exclusion_whole_article:
        return 0.0
    code = _code_tax(category, income, mrp, haven, astana_hub_art17, has_pe, year, haven_priority, astana_shares_or_dividends, ytd_before)
    if treaty_rate is not None:
        if treaty_reading == 'B':           # Р3.9-К682 вариант Б: договор применяется всегда (ст. 22 п. 5)
            return income * treaty_rate
        return min(code, income * treaty_rate)
    return code


def _code_tax(category: str, income: float, mrp: int, haven: bool, astana_hub_art17: bool, has_pe: bool, year: int, haven_priority: bool,
              astana_shares_or_dividends: bool, ytd_before: float) -> float:
    """Налог по ставкам Кодекса (ст. 682 п. 1-3) без международного договора."""
    astana_applies = (astana_hub_art17 and astana_shares_or_dividends and year < ASTANA_HUB_UNTIL and not has_pe
                      and category in ('gain_dividend_interest_royalty', 'dividend_25'))
    if astana_applies and not (haven and haven_priority):
        return income * 0.05
    if haven:
        return income * 0.20
    if category == 'other':
        return income * 0.20
    if category == 'insurance':
        return income * 0.15
    if category == 'reinsurance':
        return income * 0.05
    if category == 'carriage':
        return income * 0.05
    if category in ('gain_dividend_interest_royalty', 'royalty_interest'):
        return income * 0.15
    if category == 'dividend_25':
        return _tiered(income, 230_000, 0.05, 0.15, mrp, ytd_before=ytd_before)
    if category == 'loan_or_debt_interest':
        return income * 0.10
    if category == 'art693_p3':
        return _tiered(income, 8_500, 0.10, 0.15, mrp, ytd_before=ytd_before)
    return income * 0.10    # gambling


ART692_P3_PP = (23, 25, 26, 27, 29, 30)    # ст. 679 п. 1 пп. 23), 25)-27), 29), 30): доходы, перечисленные в ст. 692 п. 3 (sources/nk/st_0692.txt строки 4-10)
ART693_PP = (23, 26, 27, 28)               # ст. 693 п. 1 (sources/nk/st_0693.txt строки 2-6): трудовой и гражданско-правовой договор, материальная выгода, надбавки
_CATEGORY_KEYS = ('share_25', 'loan', 'gambling', 'pif_dividend', 'immigrant_reading', 'directed_art693')


def category_of_679(pp: int, **f) -> str:
    """НК ст. 682 п. 1: к какой строке ставок относится доход по подпункту ст. 679 п. 1 (пп. 1)-39); иной номер: ValueError). Дивиденды (12) 15% (при доле от 25%: пп. 6));
    вознаграждения (13) 15%, но по кредитам (займам) 10% (пп. 7)); вознаграждения по долговым ценным бумагам (14) 10%; роялти (15) 15%; прирост стоимости (7) 15%; страховые
    премии (18) 15%, перестрахование (19) 5%; международная перевозка (20) 5%; выигрыш (32) 9: 10%; доходы ст. 692 п. 3 (23, 25, 26, 27, 29, 30): ставка пп. 8)
    ('art693_p3'); остальные 20%. Пункты 8)-10) (уступка права требования) относятся к прочим доходам (20%), прирост стоимости по пп. 7) их не охватывает: см. Н2.3-2.
    Условия f (иной ключ: ValueError): share_25, loan, gambling (как раньше);
    pif_dividend=True: дивиденды паевого инвестиционного фонда (ст. 679 п. 1 пп. 12)): пп. 6) ст. 682 требует долю в «капитале юридического лица – резидента, выплачивающего
    дивиденды», поэтому 15% (пп. 5)) и при share_25;
    immigrant_reading для пп. 24) (трудовой иммигрант), развилка Р2-3-4 (docs/v2/razvilki.md строка 92): 'A' (по умолчанию) 20% ('other'); 'B' ставка пп. 8) ('art693_p3');
    directed_art693=True: иностранец, направленный нерезидентом, не зарегистрированным налогоплательщиком (ст. 693 п. 1): доходы пп. 23), 26), 27), 28) по ставке пп. 8)
    (ст. 693 п. 3, sources/nk/st_0693.txt строка 13); без признака пп. 28) (материальная выгода от не-работодателя) 20%."""
    unknown = set(f) - set(_CATEGORY_KEYS)
    if unknown:
        raise ValueError(f'неизвестные условия {sorted(unknown)}; допустимо {_CATEGORY_KEYS}')
    if not isinstance(pp, int) or not 1 <= pp <= 39:
        raise ValueError(f'pp: подпункт ст. 679 п. 1 от 1 до 39, получено {pp!r}')
    immigrant_reading = f.get('immigrant_reading', 'A')
    if immigrant_reading not in ('A', 'B'):
        raise ValueError(f"immigrant_reading: 'A' или 'B', получено {immigrant_reading!r}")
    if pp in ART692_P3_PP or (pp in ART693_PP and f.get('directed_art693', False)):
        return 'art693_p3'
    if pp == 24:
        return 'art693_p3' if immigrant_reading == 'B' else 'other'
    if pp == 7:
        return 'gain_dividend_interest_royalty'
    if pp == 12:
        return 'dividend_25' if f.get('share_25', False) and not f.get('pif_dividend', False) else 'gain_dividend_interest_royalty'
    if pp == 13:
        return 'loan_or_debt_interest' if f.get('loan', False) else 'royalty_interest'
    if pp == 14:
        return 'loan_or_debt_interest'
    if pp == 15:
        return 'royalty_interest'
    if pp == 18:
        return 'insurance'
    if pp == 19:
        return 'reinsurance'
    if pp == 20:
        return 'carriage'
    if pp == 32:
        return 'gambling' if f.get('gambling', True) else 'other'
    return 'other'
