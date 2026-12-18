"""В3-12 (запуск 7 исполнителя 7, 08.12.2026): свойства развилок из docs/v3/perekljuchateli.csv, которых не было в тестах:
срок перечисления налога с дивидендов по ДР (dr_remit_deadline, reading A/B), оборот до постановки на учёт по НДС
(turnover_before_registration, reading A/B), сумма налога по нескольким ставкам при уменьшении на оплату труда
(simplified_multi_rate, variant A/B), срок владения для вычета по ДДУ и жилью (ddu_assignment_exempt,
housing_exempt_ddu, mode calendar/days), единый платёж работодателя-агента (worker_form_ep, варианты A/B/C), начало платежа
по добыче (start_of_payment, Р2-4-10), добровольный платёж резидента (_voluntary_event, Р2-3-9). Проверяются свойства на
сетках: каждое прочтение согласовано с остальными, цифры нормы не подтверждаются здесь (развилки открыты, docs/razvilki.md)."""
import datetime as dt

import pytest

from nk.core.calendar import is_workday
from nk.ipn.agent_source import dr_remit_deadline
from nk.ipn.gains import ddu_assignment_exempt, housing_exempt_ddu
from nk.nds.registration_window import turnover_before_registration, VAT_RATE, FINE_RATE
from nk.regimes.simplified_multirate import simplified_multi_rate

D = dt.date


# --- срок перечисления налога с ДР: reading 'A' (день выплаты) и 'B' (25 дней после окончания месяца, ст. 684 п. 1 пп. 1))

def _pay_dates():
    d = D(2026, 1, 1)
    out = []
    while d < D(2027, 1, 1):
        out.append(d)
        d += dt.timedelta(days=7)
    return out


@pytest.mark.parametrize('reading', ['A', 'B'])
def test_срок_др_результат_рабочий_день_не_раньше_выплаты(reading):
    """НК ст. 354 п. 3 ч. 2, Р3.5-14: при обоих прочтениях срок — рабочий день и не раньше даты выплаты
    (при 'A' срок совпадает с выплатой, если она пришлась на рабочий день)."""
    for pay in _pay_dates():
        due = dr_remit_deadline(pay, reading)
        assert is_workday(due)
        assert due >= pay


def test_срок_др_вариант_A_совпадает_с_днём_выплаты_на_рабочий():
    """Прочтение 'A' (буква пп. 1) п. 1 ст. 683): срок равен дню выплаты, если тот рабочий."""
    pay = D(2026, 3, 10)  # вторник, рабочий
    assert is_workday(pay)
    assert dr_remit_deadline(pay, 'A') == pay


def test_срок_др_вариант_B_не_раньше_25_числа_следующего_месяца():
    """Прочтение 'B' (ст. 684 п. 1 пп. 1)): не позднее 25 календарных дней после окончания месяца выплаты.
    Срок с учётом переноса с нерабочего дня (ст. 64 п. 2 ч. 2) — не раньше 25-го числа следующего месяца."""
    for pay in _pay_dates():
        due = dr_remit_deadline(pay, 'B')
        nxt_month_25 = D(pay.year + (pay.month == 12), pay.month % 12 + 1, 25)
        assert due >= nxt_month_25
        assert (due - nxt_month_25).days <= 4


def test_срок_др_неизвестное_прочтение_не_A_считается_как_B():
    """Было: любое значение, отличное от 'A', молча считалось как 'B' (поведение кода, pin). По норме (ст. 354 п. 3, Р3.5-14)
    вариантов два, опечатка в переключателе не должна менять срок без сообщения: значение вне ('A', 'B') даёт ValueError."""
    pay = D(2026, 3, 10)
    with pytest.raises(ValueError):
        dr_remit_deadline(pay, 'X')


# --- оборот до постановки на учёт по НДС: 'A' (штраф 15%, НДС нет) и 'B' (НДС 16% при подаче в срок, штрафа нет)

@pytest.mark.parametrize('turnover', [0.0, 1.0, 1_000_000.0, 123_456_789.0])
def test_оборот_до_постановки_просрочка_одинакова_в_обоих_прочтениях(turnover):
    """Развилка Р3.5-12 (ст. 101 п. 3, ст. 99 п. 5, КоАП ст. 275 ч. 5): при подаче с опозданием оба прочтения дают
    штраф 15% и НДС ноль, так что прочтение не влияет на исход."""
    a = turnover_before_registration(turnover, filed_in_time=False, reading='A')
    b = turnover_before_registration(turnover, filed_in_time=False, reading='B')
    assert a == b == {'vat': 0.0, 'fine': FINE_RATE * turnover}


@pytest.mark.parametrize('turnover', [0.0, 1.0, 1_000_000.0, 123_456_789.0])
def test_оборот_до_постановки_в_срок_вариант_B_даёт_НДС_без_штрафа(turnover):
    """Вариант 'B' при подаче в срок: НДС 16% от оборота, штрафа нет; вариант 'A': штраф 15%, НДС нет.
    Сами ставки из кода: VAT_RATE и FINE_RATE (ставка НДС 16% — НК ст. 422, штраф 15% — КоАП ст. 275 ч. 5)."""
    a = turnover_before_registration(turnover, filed_in_time=True, reading='A')
    b = turnover_before_registration(turnover, filed_in_time=True, reading='B')
    assert a == {'vat': 0.0, 'fine': FINE_RATE * turnover}
    assert b == {'vat': VAT_RATE * turnover, 'fine': 0.0}


def test_оборот_до_постановки_прочтения_не_смешивают_НДС_и_штраф():
    """В каждом прочтении и при любом сроке подачи не больше одного из двух последствий (НДС или штраф) ненулевой."""
    for turnover in (0.5, 10.0, 9_999_999.0):
        for filed in (True, False):
            for rd in ('A', 'B'):
                r = turnover_before_registration(turnover, filed_in_time=filed, reading=rd)
                assert r['vat'] == 0.0 or r['fine'] == 0.0


# --- сумма налога по нескольким ставкам при уменьшении на оплату труда: variant 'A' (доля дохода) и 'B' (по местам работников)

PARTS = [(60_000_000.0, 0.06), (60_000_000.0, 0.02)]


@pytest.mark.parametrize('reduction', [0.0, 1_000_000.0, 5_000_000.0, 60_000_000.0])
def test_уменьшение_по_видам_вариант_A_и_B_совпадают_при_равных_долях(reduction):
    """Развилка Р3.7-5 (форма 910.01 графы I, J): если доля расходов на оплату труда по местам равна доле дохода,
    варианты 'A' и 'B' дают одинаковый налог."""
    total = sum(i for i, _ in PARTS)
    shares_by_income = [i / total for i, _ in PARTS]
    a = simplified_multi_rate(PARTS, reduction, variant='A')
    b = simplified_multi_rate(PARTS, reduction, variant='B', wage_shares=shares_by_income)
    assert a['tax'] == pytest.approx(b['tax'])


@pytest.mark.parametrize('variant', ['A', 'B'])
def test_уменьшение_по_видам_налог_не_больше_без_уменьшения_и_не_отрицательный(variant):
    """При любом варианте уменьшение не увеличивает налог и не даёт отрицательного налога по месту;
    уменьшение по месту ограничено доходом места (min(…, inc))."""
    shares = [1.0, 0.0]
    for reduction in (0.0, 1_000_000.0, 30_000_000.0, 200_000_000.0):
        kw = {'wage_shares': shares} if variant == 'B' else {}
        r = simplified_multi_rate(PARTS, reduction, variant=variant, **kw)
        assert r['tax'] <= r['untouched'] + 1e-9
        assert all(t >= -1e-9 for t in r['taxes'])


def test_уменьшение_по_видам_вариант_B_относит_всё_к_месту_работников():
    """Пример из docstring simplified_multi_rate: уменьшение 1 000 000 при всём к первому месту (ставка 6%):
    налог 4 740 000; при всём ко второму (2%): 4 780 000; без уменьшения 4 800 000 (это тест вариантов B, не цифры отчёта)."""
    to_first = simplified_multi_rate(PARTS, 1_000_000.0, variant='B', wage_shares=[1.0, 0.0])
    to_second = simplified_multi_rate(PARTS, 1_000_000.0, variant='B', wage_shares=[0.0, 1.0])
    assert to_first['tax'] == pytest.approx(4_740_000.0)
    assert to_second['tax'] == pytest.approx(4_780_000.0)
    assert to_first['untouched'] == pytest.approx(4_800_000.0)


def test_уменьшение_по_видам_вариант_A_пример_из_docstring():
    """Пример из docstring: вариант 'A' даёт 4 760 000 (уменьшение делится пропорционально доходу)."""
    a = simplified_multi_rate(PARTS, 1_000_000.0, variant='A')
    assert a['tax'] == pytest.approx(4_760_000.0)


def test_уменьшение_по_видам_вариант_B_без_долей_ошибка():
    """Вариант 'B' без wage_shares (или с долями, не дающими 1) — ошибка, а не молчаливый перенос на вариант 'A'."""
    with pytest.raises(ValueError):
        simplified_multi_rate(PARTS, 1.0, variant='B')
    with pytest.raises(ValueError):
        simplified_multi_rate(PARTS, 1.0, variant='B', wage_shares=[0.3, 0.3])


# --- срок владения по ДДУ (ст. 382 п. 5, 6): mode 'calendar' (полные годы) и 'days' (365 дней на год)

@pytest.mark.parametrize('mode', ['calendar', 'days'])
def test_дду_уступка_срок_монотонен_по_дате_уступки(mode):
    """Если уступка освобождена при одной дате, освобождена и при любой более поздней (срок только растёт)."""
    contract = D(2020, 6, 15)
    flags = []
    d = D(2022, 1, 1)
    while d <= D(2025, 12, 31):
        flags.append(ddu_assignment_exempt(contract, d, mode=mode))
        d += dt.timedelta(days=10)
    first_true = flags.index(True) if True in flags else len(flags)
    assert all(flags[first_true:])
    assert not any(flags[:first_true])


@pytest.mark.parametrize('mode', ['calendar', 'days'])
def test_дду_уступка_далеко_от_порога_одинакова_в_обоих_режимах(mode):
    """Далеко от порога (2 года и 4 года) режимы calendar и days дают один ответ: различие только в днях на границе."""
    contract = D(2020, 6, 15)
    assert ddu_assignment_exempt(contract, D(2022, 6, 1), mode=mode) is False
    assert ddu_assignment_exempt(contract, D(2024, 12, 1), mode=mode) is True


@pytest.mark.parametrize('mode', ['calendar', 'days'])
def test_жильё_по_дду_два_года_регистрации_или_три_года_договора(mode):
    """ст. 382 п. 5 пп. 2): освобождение, если жильё в собственности два года и более с регистрации ИЛИ три года и более
    с даты договора. Оба условия проверяются в каждом режиме."""
    reg = D(2021, 1, 10)
    contract = D(2024, 1, 10)
    sale = D(2023, 6, 1)  # регистрация 2 года 4 месяца назад: да
    assert housing_exempt_ddu(reg, contract, sale, mode=mode) is True
    sale2 = D(2023, 1, 5)  # регистрация меньше двух лет назад, договор позже продажи: нет
    assert housing_exempt_ddu(None, contract, sale2, mode=mode) is False
    assert housing_exempt_ddu(None, D(2019, 1, 1), D(2023, 1, 1), mode=mode) is True


def test_жильё_по_ддУ_режимы_расходятся_только_на_границе():
    """Режимы 'calendar' и 'days' различаются не больше чем на несколько дней вокруг границы срока владения
    (високосный год): вне окна 5 дней от границы ответы совпадают."""
    reg = D(2020, 2, 29)
    for sale_offset in range(-400, 400):
        sale = reg + dt.timedelta(days=3 * 365 + 1 + sale_offset)
        a = housing_exempt_ddu(reg, None, sale, mode='calendar')
        b = housing_exempt_ddu(reg, None, sale, mode='days')
        if abs(sale_offset - 1) > 5:
            assert a == b


# --- единый платёж работодателя-агента (Р-11, nk/compare.worker_form_ep, variant A/B/C): свойства сетки по доходу

from nk.compare import worker_form_ep  # noqa: E402


@pytest.mark.parametrize('variant', ['A', 'B', 'C'])
def test_единый_платёж_налог_не_убывает_с_доходом(variant):
    """Р-11 (ст. 820-823): при любом варианте потолков годовой налог по сетке доходов не убывает с ростом дохода работника
    и не больше дохода; при нулевом доходе налог и чистый доход нулевые."""
    assert worker_form_ep(0.0, variant) == {'tax': 0.0, 'net': 0.0}
    prev = -1.0
    for monthly in (50_000, 150_000, 300_000, 600_000, 1_000_000, 2_000_000):
        r = worker_form_ep(monthly * 12, variant)
        assert r['tax'] >= prev - 1e-6
        assert 0.0 <= r['tax'] <= monthly * 12 + 1e-6
        assert r['net'] >= -1e-6
        prev = r['tax']


# --- начало платежа по добыче (Р2-4-10, nk/subsoil/historic.start_of_payment): вариант А 'и' против Б 'только ранняя дата'

def test_платёж_добыча_вариант_B_не_позже_варианта_A():
    """Р2-4-10 (ст. 769 п. 1): вариант Б (только наиболее ранняя дата) не позже варианта А (с началом добычи):
    при любом наборе дат событий и начале добычи дата Б ≤ даты А."""
    from nk.subsoil.historic import start_of_payment
    events = [None, D(2025, 1, 10), D(2026, 3, 1), D(2027, 6, 30)]
    for disc in events:
        for lic in events:
            for prod_start in (D(2026, 1, 1), D(2027, 1, 1)):
                a = start_of_payment(disc, None, lic, None, prod_start, 'A')
                b = start_of_payment(disc, None, lic, None, prod_start, 'B')
                assert b <= a
                assert a >= prod_start


def test_платёж_добыча_без_событий_начало_добычи_в_обоих_вариантах():
    """Если дат событий нет, оба варианта дают начало добычи."""
    from nk.subsoil.historic import start_of_payment
    start = D(2026, 4, 1)
    assert start_of_payment(None, None, None, None, start, 'A') == start
    assert start_of_payment(None, None, None, None, start, 'B') == start


# --- сведения о добровольном платеже резидента (Р2-3-9, nk/nonres/withholding._voluntary_event)

def test_добровольный_платёж_вариант_Б_требует_дату_резидента():
    """Р2-3-9: вариант Б берёт дату получения сведений резидентом; без неё ошибка, а не тихий перенос на вариант А."""
    from nk.nonres.withholding import _voluntary_event
    with pytest.raises(ValueError):
        _voluntary_event(D(2026, 5, 1), 'B', None)
    assert _voluntary_event(D(2026, 5, 1), 'A', D(2026, 6, 1)) == D(2026, 5, 1)
    assert _voluntary_event(D(2026, 5, 1), 'B', D(2026, 6, 1)) == D(2026, 6, 1)
    with pytest.raises(ValueError):
        _voluntary_event(D(2026, 5, 1), 'C', D(2026, 6, 1))
