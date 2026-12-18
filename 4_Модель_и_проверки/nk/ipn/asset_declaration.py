"""Декларация об активах и обязательствах физических лиц (НК ст. 422-424, глава 42). Денежных налоговых последствий в главе нет: пороги и сроки определяют обязанность представления.
МРП берётся на 31 декабря отчётного налогового периода, предшествующего году представления (примечание к ст. 422): для декларации 2027 года МРП 2026 = 4 325 (sources/budget2026_rus.txt, ст. 7 пп. 4))."""
from datetime import date
from typing import Optional

MRP_2026 = 4325.0
FOREIGN_BANK_LIMIT_MRP = 1000     # ст. 422 п. 2 пп. 2) абзац 3; ст. 423 п. 1 пп. 1)
CASH_CAP_MRP = 10_000             # ст. 423 п. 1 пп. 2)
OTHER_PROPERTY_MIN_MRP = 1000     # ст. 423 п. 3


def mrp_for(declaration_year: int) -> float:
    """Примечание к ст. 422: МРП, действующий на 31 декабря года, предшествующего году представления. Для 2027 года: МРП 2026 (4 325). Для 2026 года нужен МРП 2025: в sources его нет
    (NEED_SOURCES.md), поэтому ValueError."""
    if declaration_year == 2027:
        return MRP_2026
    raise ValueError('МРП на 31.12 предшествующего года вне sources: передайте mrp входом')


def exempt_foreign_staff(foreign_or_stateless: bool, diplomatic_or_international_staff: bool, family_living_together: bool = False) -> bool:
    """НК ст. 422 п. 4: не распространяется на иностранных граждан и лиц без гражданства - сотрудников аккредитованных дипломатических, консульских, международных
    представительств и членов их семей, проживающих вместе."""
    return bool(foreign_or_stateless and (diplomatic_or_international_staff or family_living_together))


def must_declare(adult_resident_citizen: bool, registered_foreign_property: bool = False, foreign_bank_cash: float = 0.0, investment_gold: bool = False,
                 foreign_company_share: bool = False, housing_construction_share: bool = False, foreign_securities_or_derivatives: bool = False,
                 foreign_broker_cash: float = 0.0, foreign_intellectual_property: bool = False, qualifying_foreign_receivable_or_payable: bool = False,
                 other_property_declared: bool = False, special_law_duty: bool = False, mrp: float = MRP_2026, exempt: bool = False) -> bool:
    """НК ст. 422 п. 1, 2, 4: декларацию представляют: пп. 1) лица, обязанные по конституционному закону о выборах и законам о противодействии коррупции, о банках, о страховой
    деятельности, о рынке ценных бумаг (special_law_duty); пп. 2) совершеннолетние граждане - резиденты при наличии за границей: имущества, регистрируемого за границей; денег на
    счетах в иностранных банках, совокупно по всем вкладам свыше 1000 МРП; инвестиционного золота; доли в уставном капитале иностранного юрлица; доли в жилищном строительстве;
    ценных бумаг и ПФИ иностранных эмитентов; денег на иностранных брокерских счетах (порога нет); объектов интеллектуальной собственности; задолженности по п. 2 ст. 423; прочего имущества
    п. 3 ст. 423. Исключение: сотрудники иностранных представительств (п. 4)."""
    if exempt:
        return False
    if special_law_duty:
        return True
    if not adult_resident_citizen:
        return False
    return bool(registered_foreign_property or foreign_bank_cash > FOREIGN_BANK_LIMIT_MRP * mrp or investment_gold or foreign_company_share or housing_construction_share
                or foreign_securities_or_derivatives or foreign_broker_cash > 0 or foreign_intellectual_property or qualifying_foreign_receivable_or_payable
                or other_property_declared)


def cash_to_report(cash: float, mrp: float = MRP_2026, cap_reading: str = 'min') -> float:
    """НК ст. 423 п. 1 пп. 2): наличные деньги указываются «в сумме, не превышающей предел 10 000-кратного МРП». Р2-4-14: вариант А (min, по умолчанию): отражается меньшее из суммы
    и предела (избыток над пределом не отражается); вариант Б (all): отражается вся сумма, предел ограничивает только обязанность."""
    cap = CASH_CAP_MRP * mrp
    return min(cash, cap) if cap_reading == 'min' else cash


def debt_reportable(between_individuals_notarised: bool = False, with_entity_has_act_and_contract: bool = False, to_bank_or_mfo: bool = False,
                    court_decision_in_force: bool = False, crowdfunding_mfca: bool = False) -> bool:
    """НК ст. 423 п. 2: дебиторская и кредиторская задолженность отражается: пп. 1) между физическими лицами - при нотариально удостоверенном договоре (удостоверение не позднее срока
    представления); пп. 2) между физическим лицом и юрлицом или ИП (в том числе нерезидентом) - при акте сверки и договоре (кроме задолженности банкам и МФО); пп. 3) при вступившем в силу
    решении суда. Не подтверждённая документами задолженность считается равной нулю. Договор через заёмную краудфандинговую платформу МФЦА не отражается."""
    if crowdfunding_mfca:
        return False
    return bool(between_individuals_notarised or (with_entity_has_act_and_contract and not to_bank_or_mfo) or court_decision_in_force)


def debt_value(amount: float, documented: bool) -> float:
    """НК ст. 423 п. 2 часть последняя: не подтверждённая приложенными документами задолженность равна нулю."""
    return amount if documented else 0.0


def other_property_allowed(unit_value: float, appraisal_report: bool, registrable: bool, mrp: float = MRP_2026) -> bool:
    """НК ст. 423 п. 3: физическое лицо вправе указать другое имущество стоимостью за единицу свыше 1000 МРП при отчёте об оценке (оценщик по договору); оценка определена не позднее срока
    представления. Не применяется к имуществу, подлежащему государственной или иной регистрации."""
    return bool(unit_value > OTHER_PROPERTY_MIN_MRP * mrp and appraisal_report and not registrable)


def reporting_date(year_of_filing: int) -> date:
    """НК ст. 422 п. 1: состояние на 31 декабря года, предшествующего году представления."""
    return date(year_of_filing - 1, 12, 31)


def debt_reportable_3vl(between_individuals_notarised=False, with_entity_has_act_and_contract=False, to_bank_or_mfo=False,
                        court_decision_in_force=False, crowdfunding_mfca=False):
    """НК ст. 423 п. 2 (М-1): те же правила, что в debt_reportable, но любой факт может быть None или UNKNOWN. Возвращает True, False или UNKNOWN.
    Установленный договор через краудфандинговую платформу МФЦА (часть пятая п. 2) исключает отражение при любых прочих фактах; иначе задолженность отражается, если установлено
    любое из оснований пп. 1)-3); основание пп. 2) не действует при задолженности банкам и МФО; ни одно основание не установлено, а какое-то не известно: UNKNOWN."""
    from nk.core.tri import UNKNOWN, and3, or3
    def neg(x):
        return UNKNOWN if x is None or x is UNKNOWN else (not x)
    by_entity = and3(with_entity_has_act_and_contract, neg(to_bank_or_mfo))
    grounds = or3(between_individuals_notarised, by_entity, court_decision_in_force)
    return and3(neg(crowdfunding_mfca), grounds)


def deadline(year_of_obligation: int, special_filer: bool = False, reading: str = 'A') -> Optional[date]:
    """НК ст. 424: по месту жительства (пребывания) до 15 сентября текущего года, в котором возникло обязательство; не распространяется на кандидатов на выборные и государственные должности
    и их супругов, лиц, желающих стать крупными участниками банка, страховой организации, управляющим инвестиционным портфелем (срок по специальным законам: None).
    Развилка Р3.9-95 (Е4-12): «в срок до 15 сентября» (st_0424 строка 2; каз. «15 қыркүйегіне дейінгі мерзімде») против «не позднее 15 сентября» ст. 418 п. 1; ст. 64 п. 2 говорит о
    «последнем дне установленного срока», но не какой день последний при «до». reading='A' (по умолчанию, прежнее поведение): 15 сентября входит в срок; 'B': последний день 14 сентября.
    НК ст. 64 п. 2 ч. 2 (sources/nk/st_0064.txt строка 7): «если последний день срока приходится на нерабочий день, то днем окончания установленного
    срока исполнения налогового обязательства считается ближайший следующий за таким днем рабочий день»; представление декларации тоже исполнение
    налогового обязательства (ст. 64 п. 4): последний день срока переносится в обоих прочтениях (nk/core/calendar.py::next_workday).
    Пример: 15.09.2029 суббота: срок 17.09.2029 (А)."""
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if special_filer:
        return None
    from nk.core.calendar import next_workday
    return next_workday(date(year_of_obligation, 9, 15 if reading == 'A' else 14))


def kind(first_time: bool, due_to_special_law: bool = False, amends_prior: bool = False, by_notice: bool = False) -> str:
    """НК ст. 422 п. 5, 6: виды: первоначальная (впервые); очередная (по специальным законам после первоначальной); дополнительная (изменения в ранее представленную); дополнительная
    по уведомлению (нарушения по итогам камерального контроля). Декларация представляется один раз, кроме лиц по специальным законам и дополнительной отчётности ст. 117."""
    if by_notice:
        return 'дополнительная по уведомлению'
    if amends_prior:
        return 'дополнительная'
    if first_time:
        return 'первоначальная'
    return 'очередная' if due_to_special_law else 'повторно не представляется'


def repeat_allowed(due_to_special_law: bool, art117_additional: bool) -> bool:
    """НК ст. 422 п. 6: повторное представление только по специальным законам и как дополнительная отчётность ст. 117 (в ст. 117 о приостановлении, по смыслу ст. 116; Н3.2-33)."""
    return bool(due_to_special_law or art117_additional)


def who_files(minor_or_incapable: bool) -> str:
    """НК ст. 422 п. 3: налоговое обязательство несовершеннолетнего, недееспособного или ограниченно дееспособного исполняется законным представителем."""
    return 'законный представитель' if minor_or_incapable else 'само лицо'


def authority_fallback_date(year_of_obligation: int) -> date:
    """НК ст. 422 п. 5 часть вторая: при непредставлении первоначальной декларации в срок, установленный ст. 409 (в ст. 409 срока нет, по смыслу ст. 424: до 15 сентября), органы используют сведения об имуществе и обязательствах по
    состоянию на 31 декабря года, предшествующего году возникновения обязательства (права) представления; срок публикации данных в веб-приложении: до 1 июня."""
    return date(year_of_obligation - 1, 12, 31)


def data_published_by(year: int) -> date:
    """НК ст. 422 п. 5 часть третья: уполномоченный орган размещает в веб-приложении физического лица ежегодно до 1 июня сведения об имуществе, остатках денег на счетах на 31 декабря
    и доходах отчётного года."""
    return date(year, 6, 1)


def must_declare_3vl(adult_resident_citizen, registered_foreign_property=False, foreign_bank_cash=0.0, investment_gold=False,
                     foreign_company_share=False, housing_construction_share=False, foreign_securities_or_derivatives=False,
                     foreign_broker_cash=0.0, foreign_intellectual_property=False, qualifying_foreign_receivable_or_payable=False,
                     other_property_declared=False, special_law_duty=False, mrp: float = MRP_2026, exempt=False):
    """НК ст. 422 п. 1, 2, 4 (М-1): те же правила, что в must_declare, но любой факт может быть None или UNKNOWN. Возвращает True, False или UNKNOWN.
    Установленное освобождение (п. 4) даёт False; установленная обязанность по специальному закону (п. 1) или любое установленное основание пп. 2) у совершеннолетнего
    гражданина-резидента даёт True; не гражданин-резидент без обязанности по специальному закону даёт False; иначе, если хоть один факт не задан, UNKNOWN."""
    from nk.core.tri import UNKNOWN, and3, or3
    def unk(x):
        return x is None or x is UNKNOWN
    def over(x, limit):
        return UNKNOWN if unk(x) else x > limit
    grounds = or3(registered_foreign_property, over(foreign_bank_cash, FOREIGN_BANK_LIMIT_MRP * mrp), investment_gold, foreign_company_share,
                  housing_construction_share, foreign_securities_or_derivatives, over(foreign_broker_cash, 0), foreign_intellectual_property,
                  qualifying_foreign_receivable_or_payable, other_property_declared)
    by_p2 = and3(adult_resident_citizen, grounds)
    by_law_or_p2 = or3(special_law_duty, by_p2)
    return and3(by_law_or_p2, (UNKNOWN if unk(exempt) else not exempt))
