"""Раздел 22: заключительные и переходные положения (НК ст. 828-848), действующие в 2026 году и меняющие расчёт."""
from datetime import date
from typing import Optional

from nk.core.tri import UNKNOWN
from nk.core.calendar import shift_64   # I10: перенос срока с нерабочего дня (НК ст. 64 п. 2, закон «О правовых актах» ст. 14 п. 3)

CODE_START = date(2026, 1, 1)
SUSPENSION_END = date(2028, 1, 1)     # ст. 841-843: приостановка до 1 января 2028 года


MODES = ('calendar', 'days')


def _check_mode(mode: str) -> None:
    if mode not in MODES:
        raise ValueError(f'mode: {mode!r}, допустимо {MODES}')


def _years(a: date, b: date, mode: str = 'calendar') -> int:
    """Полные годы от a до b. Закон о правовых актах ст. 14 п. 2 (sources/v4/o_pravovyh_aktah_rus.txt:199): срок, исчисляемый годами,
    «истекает в соответствующие месяц и число последнего года срока. Если окончание срока приходится на месяц, в котором нет
    соответствующего числа, то срок истекает в последний день (последние сутки) этого месяца»: годовщина 29 февраля в невисокосном
    году это 28 февраля (29.02.2024 - 28.02.2025: один год).
    Развилка Р-3 (docs/razvilki.md): mode='calendar' (А, по умолчанию) годовщины по закону о правовых актах; mode='days' (Б) полных
    365-дневных периодов (как nk/ipn/property.py::held_at_least)."""
    _check_mode(mode)
    if mode == 'days':
        return (b - a).days // 365
    full = b.year - a.year
    try:
        anniv = a.replace(year=b.year)
    except ValueError:            # 29 февраля, в году b его нет: последний день февраля (ст. 14 п. 2 ч. 1 предл. 2)
        anniv = date(b.year, 2, 28)
    return full - (b < anniv)


def held_at_least(start: date, end: date, years: int, mode: str = 'calendar') -> bool:
    """Срок владения «N лет и более»: годовщина по закону о правовых актах ст. 14 п. 2 (при 29 февраля 28 февраля), mode как у _years
    (развилка Р-3). Счёт совпадает с nk/ipn/property.py::held_at_least."""
    return _years(start, end, mode) >= years


def _before_start(d: date, boundary: str = 'A') -> bool:
    """Р2-4-20: переходная редакция ст. 841 различает даты «до 1 января 2026 года» и «после 1 января 2026 года»; сама дата 01.01.2026 не названа ни там, ни там (пробел).
    Вариант А (по умолчанию): 01.01.2026 как «после» (длинный срок); вариант Б ('B'): как «до» (короткий срок).
    Значение boundary вне ('A', 'B') (опечатка, кириллическая «В», «Б»): ValueError, а не молча вариант А."""
    if boundary not in ('A', 'B'):
        raise ValueError(f"boundary: {boundary!r}, допустимо ('A', 'B')")
    return d < CODE_START or (d == CODE_START and boundary == 'B')


def suspended(sale: date) -> bool:
    """НК ст. 841-843: переходные редакции действуют до 1 января 2028 года (приостановка); с 2028 года действуют основные нормы ст. 382, 383, 391.
    НК ст. 848 п. 1 (sources/nk/st_0848.txt:2): Кодекс вводится в действие с 1 января 2026 года; до этой даты ни приостановки, ни
    основных норм нет (действовал прежний кодекс): дата до 01.01.2026 даёт ValueError, а не True."""
    if sale < CODE_START:
        raise ValueError(f'дата {sale} до введения Кодекса в действие ({CODE_START}, НК ст. 848 п. 1)')
    return sale < SUSPENSION_END


def housing_exempt(reg: date, sale: date, boundary: str = 'A', mode: str = 'calendar', in_kz: bool = True) -> bool:
    """НК ст. 841 пп. 1) (приостановка ст. 382 п. 5 пп. 1)): жильё, дачные строения, парковочные места, кладовки, гаражи, ЛПХ: доход не образуется, если право собственности
    зарегистрировано до 1.1.2026 и находится у лица один год и более; после 1.1.2026 - два года и более. С 2028 года (основная норма): два года и более при любой дате регистрации.
    Н2-4-36: 31.12.2025 и 02.01.2026 дают разный срок; сама дата 01.01.2026 в норме не названа (пробел, Р2-4-20, параметр boundary).
    mode: счёт срока, развилка Р-3 ('calendar' | 'days', см. _years). in_kz: объект на территории РК; ст. 841 пп. 1)
    (sources/nk/st_0841.txt:4) и ст. 382 п. 5 пп. 1) освобождают только «расположенных на территории Республики Казахстан»
    объекты; за рубежом освобождения нет (доход по ст. 383 п. 1 пп. 4) независимо от срока)."""
    _check_mode(mode)
    if not in_kz:
        return False
    if not suspended(sale):
        return held_at_least(reg, sale, 2, mode)
    return held_at_least(reg, sale, 1 if _before_start(reg, boundary) else 2, mode)


def housing_ddu_exempt(reg: Optional[date], contract_or_assignment: Optional[date], sale: date, boundary: str = 'A',
                       mode: str = 'calendar', in_kz: bool = True, kind: str = 'housing') -> bool:
    """НК ст. 841 пп. 1) (ст. 382 п. 5 пп. 2) в переходной редакции): жильё по ДДУ или уступке права: собственность с регистрации один год и более (регистрация до 1.1.2026) или
    два года и более (после); либо от даты заключения договора (приобретения права) до даты реализации: два года и более (договор до 1.1.2026) или три года и более (после).
    Основная норма с 2028 года: два года с регистрации или три года с договора.
    mode: развилка Р-3 (см. _years). in_kz: ст. 841 пп. 1) в редакции пп. 2) (sources/nk/st_0841.txt:7) и ст. 382 п. 5 пп. 2): только
    объекты «расположенных на территории Республики Казахстан»; за рубежом освобождения нет.
    kind: вид объекта. 'housing' (по умолчанию): объект перечня пп. 2) (жилище, парковочное место, кладовка, гараж, в переходной
    редакции и объект ЛПХ); 'other': иное помещение по ДДУ (например, нежилое коммерческое), в перечень пп. 2) не входит, освобождения
    по этому подпункту нет (False). Иное значение: ValueError."""
    _check_mode(mode)
    if kind not in ('housing', 'other'):
        raise ValueError(f"kind: {kind!r}, допустимо ('housing', 'other')")
    if not in_kz or kind == 'other':
        return False
    ok = False
    if reg is not None:
        need = 2 if (not suspended(sale)) else (1 if _before_start(reg, boundary) else 2)
        ok = held_at_least(reg, sale, need, mode)
    if not ok and contract_or_assignment is not None:
        need = 3 if (not suspended(sale)) else (2 if _before_start(contract_or_assignment, boundary) else 3)
        ok = held_at_least(contract_or_assignment, sale, need, mode)
    return ok


def land_exempt(owned_since: date, sale: date, purpose_ok: bool = True, boundary: str = 'A', mode: str = 'calendar',
                in_kz: bool = True) -> bool:
    """НК ст. 841 пп. 1) (ст. 382 п. 5 пп. 4)): земельные участки и доли целевого назначения ИЖС, дача, ЛПХ, садоводство, под гараж: один год и более (право возникло до
    1.1.2026) или два года и более (после); с 2028 года два года. Целевое назначение должно сохраняться с возникновения права до реализации (purpose_ok).
    mode: развилка Р-3 (см. _years). in_kz: ст. 841 пп. 1) в редакции пп. 4) (sources/nk/st_0841.txt:16, 18) и ст. 382 п. 5 пп. 4): только
    участки и доли, «расположенных на территории Республики Казахстан»; за рубежом освобождения нет."""
    _check_mode(mode)
    if not purpose_ok or not in_kz:
        return False
    if not suspended(sale):
        return held_at_least(owned_since, sale, 2, mode)
    return held_at_least(owned_since, sale, 1 if _before_start(owned_since, boundary) else 2, mode)


def ddu_assignment_exempt(contract_date: date, assignment: date, acquired_by_assignment: bool = False, boundary: str = 'A') -> bool:
    """НК ст. 841 пп. 2) (ст. 382 п. 6 в переходной редакции): уступка права требования по ДДУ без дохода: от даты заключения договора (пп. 1)) или приобретения права уступкой
    (пп. 2)) до уступки: два года и более (дата до 1.1.2026) или три года и более (после). С 2028 года три года.
    К-3.8: contract_date это дата начала срока: дата заключения договора, а если право ранее приобретено уступкой или получено безвозмездно, дата такого приобретения
    (получения). Признак acquired_by_assignment на расчёт не влияет: он только называет, что именно передано в contract_date; отдельной даты договора функция не принимает."""
    if not suspended(assignment):
        return held_at_least(contract_date, assignment, 3)
    return held_at_least(contract_date, assignment, 2 if _before_start(contract_date, boundary) else 3)


def real_estate_gain_taxable(reg: date, sale: date, kind: str = 'housing', boundary: str = 'A',
                              contract_or_assignment: Optional[date] = None, reading_185: str = 'A',
                              contribution: bool = False, reading_188: str = 'A', mode: str = 'calendar', in_kz: bool = True,
                              purpose_ok: bool = True, parking_land: bool = False, parking_land_variant: str = 'A',
                              spouses_joint_reg: Optional[date] = None) -> bool:
    """НК ст. 842 (приостановка ст. 383 п. 1 пп. 1), 2)): доход от прироста по жилью, дачным строениям, гаражам, парковкам, кладовкам, ЛПХ и земле (ИЖС, дача, ЛПХ, под гараж, парковки)
    возникает при нахождении в собственности менее одного года (регистрация до 1.1.2026) или менее двух лет (после). Зеркало ст. 841: taxable = не exempt."""
    # Р3.9-185: квартира по ДДУ, договор более двух лет до 1.1.2026, регистрация после 1.1.2026. А (по умолчанию): ст. 841 (ст. 382 п. 5) имеет
    # приоритет по ст. 382 п. 3, освобождение по сроку от договора действует; Б: ст. 842 буквально, считается только срок с регистрации.
    # Р3.9-188 (Е4-14, строка B 188): земля, вклад в уставный капитал (contribution=True; sale тогда дата передачи вклада). А (по умолчанию, прежнее поведение):
    # назначение и срок считаются до даты вклада, как при реализации; Б: пп. 2) меряет назначение «до даты реализации», при вкладе её нет, участок идёт по
    # ст. 383 п. 1 пп. 3) независимо от срока владения.
    # kind: 'housing' (ст. 842 пп. 1)) или 'land' (пп. 2)); прочее недвижимое имущество (ст. 383 п. 1 пп. 3)) функция не считает:
    # значение вне перечня ValueError, а не молча «земля». Так же переключатели reading_185, reading_188, parking_land_variant, mode.
    # mode: развилка Р-3 (см. _years). in_kz=False: имущество за пределами РК, ст. 383 п. 1 пп. 4) (sources/nk/st_0383.txt:6):
    # доход «независимо от срока нахождения его на праве собственности». purpose_ok=False: целевое назначение участка не сохранялось
    # с возникновения права до реализации (ст. 842 пп. 2), ст. 841 пп. 1) в редакции пп. 4)): участок не подпадает под пп. 2) и идёт по
    # ст. 383 п. 1 пп. 3) независимо от срока. parking_land: участок под парковочные места, развилка Р-9 (docs/razvilki.md, как
    # nk/ipn/property.py::real_estate_gain): 'A' срок как у пп. 2) ст. 842; 'B' освобождения ст. 382 п. 5 пп. 4) (и ст. 841 пп. 1))
    # для парковочных мест нет, доход при любом сроке. spouses_joint_reg: ст. 383 п. 1 ч. 3 (sources/nk/st_0383.txt:8-10): имущество
    # пп. 1), 2) в общей совместной собственности супругов, перешедшее при дарении при расторжении брака или наследовании прав одним
    # из супругов: срок с даты регистрации права общей совместной собственности (она заменяет reg, в том числе для границы 01.01.2026).
    if kind not in ('housing', 'land'):
        raise ValueError(f"kind: {kind!r}, допустимо ('housing', 'land')")
    if reading_185 not in ('A', 'B'):
        raise ValueError(f"reading_185: {reading_185!r}, допустимо ('A', 'B')")
    if reading_188 not in ('A', 'B'):
        raise ValueError(reading_188)
    if parking_land_variant not in ('A', 'B'):
        raise ValueError(f"parking_land_variant: {parking_land_variant!r}, допустимо ('A', 'B')")
    if parking_land and kind != 'land':
        raise ValueError('parking_land относится только к kind=\'land\'')
    _check_mode(mode)
    _before_start(CODE_START, boundary)    # проверка значения boundary и при продаже с 2028 года
    if spouses_joint_reg is not None:
        reg = spouses_joint_reg
    if not in_kz:
        return True
    if kind != 'housing' and contribution and reading_188 == 'B':
        return True
    if parking_land and parking_land_variant == 'B':
        return True
    if kind == 'housing' and reading_185 == 'A' and contract_or_assignment is not None and housing_ddu_exempt(None, contract_or_assignment, sale, boundary, mode):
        return False
    return not (housing_exempt(reg, sale, boundary, mode) if kind == 'housing' else land_exempt(reg, sale, purpose_ok, boundary, mode))


def ddu_gain_taxable(contract_date: date, assignment: date, acquired_by_assignment: bool = False, gratuitous: bool = False, boundary: str = 'A') -> bool:
    """НК ст. 843 (приостановка ст. 391 п. 2, 3): доход от уступки права требования доли в многоквартирном доме по ДДУ: положительная разница при сроке от договора до уступки менее двух лет
    (договор до 1.1.2026) или менее трёх лет (после); п. 3: право ранее приобретено уступкой или безвозмездно: то же по дате приобретения. Зеркало ст. 841 пп. 2).
    К-3.8: при праве, приобретённом уступкой или полученном безвозмездно (п. 3), в contract_date передаётся дата приобретения (получения) права; признаки
    acquired_by_assignment и gratuitous на расчёт не влияют, срок всегда идёт от contract_date."""
    return not ddu_assignment_exempt(contract_date, assignment, acquired_by_assignment, boundary)


def vat_credit_car(received_or_invoice: date, year: int = 2026, reading_178: str = 'B') -> bool:
    """НК ст. 832: если дата получения легкового автомобиля (основного средства) или дата выписки счёта-фактуры приходится на период с 1 января 2026 года, НДС по нему относится в зачёт
    в 2026 году при соблюдении условий главы 49 (nk/nds/credit.py). Развилка Р3.9-178 (период без верхней границы): 'B' (по умолчанию, прежнее
    поведение функции, буквальный текст) любая дата с 01.01.2026, зачёт «в 2026 году»; 'A' норма охватывает только даты 2026 года, после 2026 года
    действуют общие правила главы 49 (здесь False). Умолчание не менялось: верхней границы периода в тексте нет, и выбор варианта А не исправление
    ошибки, а толкование. Пример: автомобиль получен 15.03.2027: Б True, А False при year=2026."""
    if reading_178 == 'A':
        return CODE_START <= received_or_invoice < date(2027, 1, 1) and year == 2026
    if reading_178 != 'B':
        raise ValueError(reading_178)
    return received_or_invoice >= CODE_START and year == 2026


def n3_registration_fee_applies(category_n3: bool, age_years: float, has_international_haul_permit: bool, on: date) -> bool:
    """НК ст. 830: до 1.1.2028 ставки сбора за первичную регистрацию (ст. 615 п. 3, строка 4 таблицы) не применяются к транспортным средствам категории N3 (седельные тягачи) возрастом до 7 лет включительно,
    регистрируемым плательщиками с допуском к международным перевозкам. Возвращает: применяется ли сбор. Сама ставка: nk/transport (исполнитель 2)."""
    exempt = category_n3 and age_years <= 7 and has_international_haul_permit and on < date(2028, 1, 1)
    return not exempt


def radio_spectrum_reduction(row: str, on: date, obligations_taken: bool, funds_spent_ok: bool) -> float:
    """НК ст. 831: годовые ставки платы за радиочастотный спектр уменьшаются на 90%: строка 7 таблицы п. 2 ст. 645 - до 1.1.2031 для операторов связи, принявших обязательства и направивших средства не менее
    высвобожденных на проекты широкополосного доступа (города и сёла); строки 9, 9.1, 10 - с 1.1.2023 до 1.1.2028 для операторов, направивших средства на проекты в сельских населённых пунктах
    со спутниковыми технологиями. Возвращает коэффициент к ставке (0,1 при льготе, иначе 1)."""
    if not (obligations_taken and funds_spent_ok):
        return 1.0
    if row == '7' and on < date(2031, 1, 1):
        return 0.1
    if row in ('9', '9.1', '10') and date(2023, 1, 1) <= on < date(2028, 1, 1):
        return 0.1
    return 1.0


def ecommerce_vat_due(over_norm_paid_as_customs_payment: bool, protocol_in_force: bool = False) -> bool:
    """НК ст. 834: до вступления в силу протокола об изменении Договора о Таможенном кодексе ЕАЭС НДС при электронной торговле товарами и услугами физлицам не исчисляется и не
    уплачивается в части превышения стоимостной и (или) весовой нормы, по которой таможенные пошлины и налоги уплачены в РК совокупным таможенным платежом. Возвращает: возникает ли НДС."""
    return protocol_in_force or not over_norm_paid_as_customs_payment


def private_practice_vat_deregistered(on: date) -> bool:
    """НК ст. 829: лицо, занимающееся частной практикой, состоящее на учёте по НДС, снимается с учёта по НДС без уведомления с даты введения Кодекса (1.1.2026) в течение 10 рабочих дней;
    ликвидационная отчётность по НДС представляется в течение 10 рабочих дней; свидетельство о постановке по НДС недействительно с 1.1.2026."""
    return on >= CODE_START


def strategic_preferences_survive(contract_before_2018: bool, on: date, term_end_by_old_law: date) -> bool:
    """НК ст. 836: инвестиционный стратегический проект, заключённый до 1.1.2018: преференции сохраняются до истечения срока по законодательству до 1.1.2018."""
    return bool(contract_before_2018 and on <= term_end_by_old_law)


def investment_contract_terms_survive(signed: date, on: date, contract_end: date, priority_project: bool = False, vat_import_only: bool = False, instrument: str | None = None,
                                      strategic_project: bool = False, obligations_guarantee_end: Optional[date] = None) -> dict:
    """НК ст. 837-839: сохраняются до истечения срока действия: 837 п. 1: инвестиционный приоритетный проект: гарантия стабильности (договор до 1.1.2018) либо преференции и гарантия
    стабильности (договор с 1.1.2018 до 1.1.2026); 837 п. 2: гарантия стабильности по соглашениям об инвестиционных обязательствах до 1.1.2026; 838: условия налогообложения и стабильность
    по соглашениям об инвестициях до 1.1.2026; 839: освобождение от НДС импорта сырья по инвестиционному контракту до 1.1.2026 (кроме приоритетного и стратегического проектов).
    instrument (вид инструмента) различает объём сохраняемых условий: 'priority_contract' (ст. 837 п. 1: контракт на приоритетный проект: до 2018 стабильность, с 2018 преференции и стабильность);
    'obligations_agreement' (ст. 837 п. 2: соглашение об инвестиционных обязательствах: только стабильность, преференций нет); 'investment_agreement' (ст. 838: соглашение об инвестициях:
    условия налогообложения и стабильность); 'investment_contract_vat' (ст. 839: инвестиционный контракт, кроме приоритетного и стратегического проектов: только освобождение от НДС импорта сырья,
    стабильность и преференции не сохраняются). Без instrument: прежняя логика по priority_project и vat_import_only.
    Ст. 839 (sources/nk/st_0839.txt:2): освобождение «в рамках инвестиционного контракта (за исключением инвестиционного приоритетного
    проекта и инвестиционного стратегического проекта)»: при priority_project=True или strategic_project=True освобождения нет.
    Ст. 837 п. 2 (sources/nk/st_0837.txt:5), в отличие от п. 1, ст. 838 и 839, не содержит слов «до истечения срока действия»: гарантия
    стабильности по соглашению об инвестиционных обязательствах по тексту НК не ограничена contract_end. Если срок гарантии задаёт
    Предпринимательский кодекс (его нет в sources/), его передаёт вызывающий: obligations_guarantee_end (по умолчанию None: без срока).
    Без instrument при vat_import_only=True и не приоритетном проекте договор это инвестиционный контракт ст. 839: сохраняется только
    освобождение от НДС импорта, стабильность и преференции нет (как в ветке 'investment_contract_vat')."""
    alive = on <= contract_end and signed < CODE_START
    vat_ok = alive and not priority_project and not strategic_project
    if instrument is not None:
        if instrument == 'priority_contract':
            return {'stability': alive, 'preferences': alive and signed >= date(2018, 1, 1), 'vat_import_exemption': False}
        if instrument == 'obligations_agreement':
            stab = signed < CODE_START and (obligations_guarantee_end is None or on <= obligations_guarantee_end)
            return {'stability': stab, 'preferences': False, 'vat_import_exemption': False}
        if instrument == 'investment_agreement':
            return {'stability': alive, 'preferences': alive, 'vat_import_exemption': False}
        if instrument == 'investment_contract_vat':
            return {'stability': False, 'preferences': False, 'vat_import_exemption': vat_ok}
        raise ValueError(instrument)
    if vat_import_only and not priority_project:
        return {'stability': False, 'preferences': False, 'vat_import_exemption': vat_ok}
    return {'stability': alive, 'preferences': alive and (signed >= date(2018, 1, 1) or not priority_project), 'vat_import_exemption': False}


def snr_transition(applied_before_2026: str, notified_by_1_march: bool, was_patent_mobile: bool = False, farm: bool = False,
                   art723_conditions_met: bool = True, notice_both_regimes: bool = False, with_dates: bool = False,
                   no_telecom: bool = False, first_check: Optional[date] = None, first_payment_doc_month: Optional[date] = None):
    """НК ст. 840: налогоплательщики, применявшие до 1.1.2026 спецрежимы, до 1 марта 2026 года подают уведомление о режиме на основе упрощённой декларации. Применявшие патент и
    специальное мобильное приложение и не подавшие уведомление автоматически снимаются с учёта в качестве ИП 1 марта 2026 года (переходят на самозанятых). Не подавшие уведомление
    (кроме КФХ и перечисленных): общеустановленный порядок. Возвращает режим с 1.1.2026: 'simplified', 'self_employed', 'general', 'farm'.
    П. 2 (уведомление) распространяется и на КФХ: КФХ, подавшее уведомление до 1 марта, переходит на упрощённую декларацию; исключение КФХ (сохраняют свой режим) только в п. 3: не подавшие уведомление."""
    # п. 2: уведомление подаётся «с учетом условий применения, установленных статьей 723»: art723_conditions_met = результат
    # nk.regimes.rules.simplified_conditions; при невыполнении условий режим не применяется, как при неподанном уведомлении (п. 3).
    # П. 1 (sources/nk/st_0840.txt:2) снимает с учёта ИП только «не представивших» уведомление: подавший уведомление без условий
    # ст. 723 под п. 1 не подпадает и по п. 3 признаётся применяющим общеустановленный порядок ('general'), КФХ сохраняет свой режим.
    # notice_both_regimes: КФХ указало в уведомлении два режима (ст. 716 п. 3, sources/nk/st_0716.txt): 'farm+simplified'; только для farm.
    # with_dates=True: ответ словарём {'regime', 'start', 'ip_deregistered'}:
    #   упрощённая декларация: start = 01.01.2026 (п. 2 ч. 2: дата прекращения прежних режимов и начала режима - дата введения Кодекса);
    #   самозанятый: ip_deregistered = 01.01.2026 (п. 1 ч. 2); start (п. 1 ч. 3): первое число месяца из первого платёжного документа
    #   по ст. 720 п. 3 при no_telecom=True (места без сети телекоммуникаций), иначе дата первого чека в мобильном приложении; нет
    #   ни чека, ни документа: regime None (снят с учёта ИП, самозанятым ещё не является), start None;
    #   'general' и 'farm': start None (ст. 840 дату не называет, КФХ продолжает прежний режим).
    if notice_both_regimes and not farm:
        raise ValueError('notice_both_regimes только для КФХ (farm=True), ст. 716 п. 3')
    ip_dereg = None
    if notified_by_1_march and art723_conditions_met:
        regime = 'farm+simplified' if notice_both_regimes else 'simplified'
    elif farm:
        regime = 'farm'
    elif was_patent_mobile and not notified_by_1_march:
        regime = 'self_employed'
        ip_dereg = CODE_START
    else:
        regime = 'general'
    if not with_dates:
        return regime
    start = None
    if regime in ('simplified', 'farm+simplified'):
        start = CODE_START
    elif regime == 'self_employed':
        start = first_payment_doc_month.replace(day=1) if (no_telecom and first_payment_doc_month is not None) else (None if no_telecom else first_check)
        if start is None:
            regime = None
    return {'regime': regime, 'start': start, 'ip_deregistered': ip_dereg}


def insurer_2026_adjustments(ifrs17_retained_earnings_increase: float = 0.0, ifrs17_retained_earnings_decrease: float = 0.0, neg_profit_diff: float = 0.0, pos_profit_diff: float = 0.0,
                             year: int = 2026, diffs_by_year: Optional[dict] = None, diff_reading: str = 'A', payer: str = 'insurer',
                             deduction_claimed: bool = True, trade_neg_profit_diff: Optional[float] = None,
                             trade_pos_profit_diff: Optional[float] = None) -> dict:
    """НК ст. 844 п. 1, 2: за 2026 год страховые и перестраховочные организации (и Экспортно-кредитное агентство, п. 3) признают доходом: увеличение нераспределённой прибыли прошлых лет по
    аудированной отчётности 2023 года (переход на МСФО 17) и отрицательную разницу между чистой прибылью по отчётности Нацбанка и аудированной за 2023-2025; вправе вычесть: уменьшение
    нераспределённой прибыли по МСФО 17 и положительную разницу чистой прибыли. Возвращает доход, вычет и итог.
    payer: круг лиц ст. 844 (sources/nk/st_0844.txt:2, 5, 8): 'insurer' (страховая), 'reinsurer' (перестраховочная), 'eca' (Экспортно-
    кредитное агентство, п. 3); 'other' (иная организация): доходов и вычетов по ст. 844 нет (нули). Иное значение: ValueError.
    deduction_claimed: п. 2 «вправе отнести на вычеты»: False, если право не использовано (вычет 0).
    trade_neg_profit_diff, trade_pos_profit_diff: п. 3 ч. 2: для ЭКА в целях пп. 2) п. 1 и пп. 2) п. 2 учитывается отчётность,
    установленная уполномоченным органом в области регулирования торговой деятельности: разница по ней заменяет neg_profit_diff,
    pos_profit_diff (только payer='eca', иначе ValueError). Без них для ЭКА переданные разницы считаются уже взятыми по этой отчётности."""
    if payer not in ('insurer', 'reinsurer', 'eca', 'other'):
        raise ValueError(f"payer: {payer!r}, допустимо ('insurer', 'reinsurer', 'eca', 'other')")
    if diff_reading not in ('A', 'B'):
        raise ValueError(f"diff_reading: {diff_reading!r}, допустимо ('A', 'B')")
    if (trade_neg_profit_diff is not None or trade_pos_profit_diff is not None):
        if payer != 'eca':
            raise ValueError('разница по отчётности органа торговой деятельности только для ЭКА (ст. 844 п. 3)')
        if diffs_by_year is not None:
            raise ValueError('разница задаётся либо по годам (diffs_by_year), либо итогом')
        neg_profit_diff = trade_neg_profit_diff or 0.0
        pos_profit_diff = trade_pos_profit_diff or 0.0
    if year != 2026 or payer == 'other':
        return {'income': 0.0, 'deduction': 0.0, 'net': 0.0}
    if diffs_by_year is not None:
        # Р3.9-191 (В4-58): разница чистой прибыли (отчётность Нацбанка минус аудированная) по годам 2023, 2024, 2025 (ст. 844 п. 1 пп. 2), п. 2 пп. 2)).
        # diff_reading='A': одна разница суммарно за три года; 'B': по каждому году отдельно (доход по годам с отрицательной, вычет по годам с положительной).
        if neg_profit_diff or pos_profit_diff:
            raise ValueError('разница задаётся либо по годам (diffs_by_year), либо итогом (neg_profit_diff, pos_profit_diff)')
        if diff_reading == 'A':
            tot = sum(diffs_by_year.values())
            neg_profit_diff, pos_profit_diff = max(-tot, 0.0), max(tot, 0.0)
        elif diff_reading == 'B':
            neg_profit_diff = sum(-d for d in diffs_by_year.values() if d < 0)
            pos_profit_diff = sum(d for d in diffs_by_year.values() if d > 0)
        else:
            raise ValueError(diff_reading)
    inc = ifrs17_retained_earnings_increase + neg_profit_diff
    ded = (ifrs17_retained_earnings_decrease + pos_profit_diff) if deduction_claimed else 0.0
    return {'income': inc, 'deduction': ded, 'net': inc - ded}


def must_file_2025_return(filed_prior_deduction_statement: bool) -> bool:
    """НК ст. 846: физические лица, подавшие налоговому агенту заявление о применении вычетов в виде предварительной суммы прочих вычетов за 2025 год, обязаны подать декларацию за 2025 год."""
    return bool(filed_prior_deduction_statement)


def ipn_refund_deadline(declaration_filed: date, bank_account_given: bool = True, additional: bool = False,
                        additional_with_account_filed: Optional[date] = None, reading: str = 'A') -> Optional[date]:
    """НК ст. 847 п. 17: зачёт и возврат превышения ИПН по декларации за 2025 год - не позднее 15 сентября года, следующего за годом представления (часть первая). Часть вторая: декларация
    с требованием, но без реквизитов банковского счёта (bank_account_given=False): срок по части третьей. Часть третья: декларация представлена позже 15.09.2026, а также дополнительная
    декларация в части указания требования по зачёту и (или) возврату и указания реквизитов счёта (additional=True): не позднее двенадцати месяцев с даты представления при любой дате
    (дополнительная 01.06.2026: 01.06.2027). Выходной день: срок в конце следующего рабочего дня (п. 18, не моделируется).
    Развилка Р3.9-A143 (В4-58 п. 10): декларация с требованием без реквизитов счёта, часть вторая отсылает к части третьей. reading='A' (по умолчанию, прежнее
    поведение): двенадцать месяцев с даты самой декларации. reading='B': двенадцать месяцев с даты дополнительной декларации с реквизитами
    (additional_with_account_filed); пока её нет, срока нет (None). reading='C' (вариант В записи): часть третья буквально не применима, остаётся срок части первой
    (15 сентября года, следующего за годом представления). Ветки расходятся только при bank_account_given=False, additional=False и декларации не позже 15.09.2026."""
    if reading not in ('A', 'B', 'C'):
        raise ValueError(reading)
    if reading != 'A' and not bank_account_given and not additional and declaration_filed <= date(2026, 9, 15):
        if reading == 'C':
            return date(declaration_filed.year + 1, 9, 15)
        if additional_with_account_filed is None:
            return None
        return ipn_refund_deadline(additional_with_account_filed, True, True)
    if additional or not bank_account_given or declaration_filed > date(2026, 9, 15):
        try:
            return declaration_filed.replace(year=declaration_filed.year + 1)
        except ValueError:
            return declaration_filed.replace(year=declaration_filed.year + 1, day=28)
    return date(declaration_filed.year + 1, 9, 15)


def ipn_refund_amount(excess: float, confirmed_part: Optional[float], tax_debt: float = 0.0, agent_debt_2025: float = 0.0) -> dict:
    """НК ст. 847 п. 9-13: сумма зачёта/возврата: заключение налогового органа подтверждает превышение полностью, частично или не подтверждает; зачёт и возврат в пределах заявленной суммы; сначала
    погашается налоговая задолженность физического лица (п. 12); возврат на счёт при отсутствии у налогового агента задолженности по ИПН за 2025 год (п. 11 часть вторая)."""
    base = min(excess, confirmed_part if confirmed_part is not None else excess)
    used = min(base, tax_debt)
    left = base - used
    return {'confirmed': base, 'offset_debt': used, 'refund': 0.0 if agent_debt_2025 > 0 else left, 'blocked_by_agent_debt': agent_debt_2025 > 0 and left > 0}


def code_in_force(article: str, on: date) -> bool:
    """НК ст. 848 п. 1: Кодекс действует с 1.1.2026; ст. 189 - с 1.7.2026; ст. 92 и глава 90 - с 1.1.2027."""
    if article == '189':
        return on >= date(2026, 7, 1)
    if article in ('92', 'глава 90'):
        return on >= date(2027, 1, 1)
    return on >= CODE_START


def norm_in_force(key: str, on: date) -> bool:
    """НК ст. 848 п. 2: нормы с ограниченным сроком (таблица nk/core/sunset.py): действуют до 1 января указанного года."""
    from nk.core.sunset import sunset_active
    return sunset_active(key, on.year)


def pension_withholding_waived(calculated_not_remitted_before_2026: bool) -> bool:
    """НК ст. 828 п. 1: ЕНПФ не удерживает и не перечисляет ИПН, ранее исчисленный и не перечисленный в бюджет по единовременным пенсионным выплатам (пп. 2) п. 2 ст. 351-1
    прежнего Кодекса)."""
    return bool(calculated_not_remitted_before_2026)


def pension_recalc_window(payment_date: date, on: date, reading: str = 'A', reading_64: str = 'B') -> bool:
    """НК ст. 828 п. 2: физическое лицо вправе подать налоговому агенту заявление на перерасчёт доходов с вычетами по пп. 2), 3) п. 1 ст. 346 прежнего Кодекса в пределах срока исковой давности
    по пп. 2) п. 2 ст. 65 (три года для налогоплательщиков, не названных в пп. 1)); течение срока по ст. 65 п. 3 начинается после окончания налогового периода.
    Для единовременных пенсионных выплат 2021 года срок задан прямо: с 1 января 2021 года по 31 декабря 2025 года (ст. 828 п. 2 ч. 2; в 2026 году истёк).
    Р2-4-15: вариант А (по умолчанию): три года с конца года выплаты (выплата 10.03.2023: до 31.12.2026); вариант Б ('B'): три года со дня удержания налога (до 10.03.2026).
    reading_64 (I10, решение владельца 10.12.2026, развилка Р3.9-К22): 'B' (по умолчанию) последний день срока, пришедшийся на нерабочий день, переносится
    на ближайший рабочий (закон «О правовых актах» ст. 14 п. 3 ч. 2 (sources/v4/o_pravovyh_aktah_rus.txt:205): срок, не являющийся сроком исполнения налогового обязательства; nk/core/calendar.py::shift_64); 'A' без переноса (прежнее поведение); иное: ValueError."""
    if reading_64 not in ('A', 'B'):
        raise ValueError(f"reading_64 {reading_64!r}: допустимы ('A', 'B')")
    if payment_date.year == 2021:
        return on <= shift_64(date(2025, 12, 31), reading_64)
    if reading == 'B':
        try:
            end = payment_date.replace(year=payment_date.year + 3)
        except ValueError:  # 29 февраля
            end = date(payment_date.year + 3, 2, 28)
        return on <= shift_64(end, reading_64)
    return on <= shift_64(date(payment_date.year + 3, 12, 31), reading_64)


def vat_refund_regime(application_filed: date) -> str:
    """НК ст. 833: заявления и требования о возврате превышения НДС, представленные до 1.1.2026, рассматриваются по прежнему Налоговому кодексу (2017), позже - по действующему."""
    return 'прежний кодекс' if application_filed < CODE_START else 'действующий кодекс'


def old_code_provision_in_force(key: str, on: date) -> bool:
    """НК ст. 848 п. 3: прежний Налоговый кодекс 2017 года утрачивает силу с 1.1.2026, кроме п. 1-1 ст. 68 (до 1.1.2027) и п. 23 ст. 26 (до 1.1.2029); также утрачивает силу закон о его введении."""
    if key == '68/1-1':
        return on < date(2027, 1, 1)
    if key == '26/23':
        return on < date(2029, 1, 1)
    return on < CODE_START


# --- М-1: третье значение «неизвестно» для переходных норм (docs/v4/m1_neizvestno.md) ---
def vat_refund_regime_3vl(application_filed: Optional[date]):
    """НК ст. 833 с третьим значением: дата подачи заявления о возврате превышения НДС не задана: «неизвестно», а не «действующий кодекс»."""
    return UNKNOWN if application_filed is None else vat_refund_regime(application_filed)


def private_practice_vat_deregistered_3vl(on: Optional[date]):
    """НК ст. 829 с третьим значением: дата не задана: «неизвестно»."""
    return UNKNOWN if on is None else private_practice_vat_deregistered(on)


def strategic_preferences_survive_3vl(contract_before_2018: Optional[bool], on: Optional[date], term_end_by_old_law: Optional[date]):
    """НК ст. 836 с третьим значением: срок по прежнему законодательству не известен (A836-term_unknown): «неизвестно», кроме случая, когда
    договор заключён не до 2018 года (преференций нет при любом сроке)."""
    if contract_before_2018 is False:
        return False
    if contract_before_2018 is None or on is None or term_end_by_old_law is None:
        return UNKNOWN
    return strategic_preferences_survive(contract_before_2018, on, term_end_by_old_law)


def investment_contract_terms_survive_3vl(signed: Optional[date], on: Optional[date], contract_end: Optional[date], instrument: str | None = None):
    """НК ст. 837-839 с третьим значением: дата заключения, дата проверки или срок действия договора не заданы: «неизвестно».
    Исключение: договор подписан с 1.1.2026 (signed >= CODE_START): ничего не сохраняется при любом сроке (ст. 837-839: только договоры до 1.1.2026)."""
    if signed is not None and signed >= CODE_START:
        return {'stability': False, 'preferences': False, 'vat_import_exemption': False}
    if signed is None or on is None or contract_end is None:
        return UNKNOWN
    return investment_contract_terms_survive(signed, on, contract_end, instrument=instrument)


def must_file_2025_return_3vl(filed_prior_deduction_statement: Optional[bool]):
    """НК ст. 846 с третьим значением: неизвестно, подано ли заявление о вычетах за 2025 год (A846 unknown): «неизвестно»."""
    return UNKNOWN if filed_prior_deduction_statement is None else must_file_2025_return(filed_prior_deduction_statement)
