"""Прибыль КИК (НК ст. 399) и уменьшение дохода (НК ст. 400)."""

SUBSOIL_MAX_SHARE = 0.50     # НК ст. 400 п. 1 пп. 4), 5): имущество недропользователей не более 50% активов
HOLD_YEARS_MIN = 3           # НК ст. 400 п. 1 пп. 4), 5): владение более трёх лет
CFC_EFFECTIVE_RATE_MIN = 0.10    # НК ст. 399 п. 2 пп. 3), 4)
CFC_PASSIVE_SHARE_MAX = 0.20     # НК ст. 399 п. 2 пп. 5): доля пассивных доходов менее 20%
from typing import Optional

from nk.core.tri import UNKNOWN, and3, or3


def cfc_exempt(indirect_via_resident: bool = False, indirect_via_non_controlled: bool = False,
               pe_effective_rate: float = 0.0, controlled_person_effective_rate: float = 0.0,
               passive_share: float = 1.0, preferential_jurisdiction: bool = False,
               mfc_investor_resident: bool = False, has_documents: bool = True) -> bool:
    """НК ст. 399 п. 2: прибыль КИК освобождается при выполнении одного из условий пп. 1)-6): косвенное участие через
    другого резидента; через лицо, не являющееся контролируемым; эффективная ставка 10% и более у постоянного
    учреждения или у контролируемого лица; доля пассивных доходов менее 20% (кроме льготных юрисдикций); инвестиционный
    резидент МФЦА. Нужны подтверждающие документы (последний абзац)."""
    if not has_documents:
        return False
    return any([
        indirect_via_resident,
        indirect_via_non_controlled,
        pe_effective_rate >= CFC_EFFECTIVE_RATE_MIN,
        controlled_person_effective_rate >= CFC_EFFECTIVE_RATE_MIN,
        passive_share < CFC_PASSIVE_SHARE_MAX and not preferential_jurisdiction,
        mfc_investor_resident,
    ])


def cfc_exempt_3vl(indirect_via_resident=UNKNOWN, indirect_via_non_controlled=UNKNOWN, pe_effective_rate=UNKNOWN,
                   controlled_person_effective_rate=UNKNOWN, passive_share=UNKNOWN, preferential_jurisdiction=UNKNOWN,
                   mfc_investor_resident=UNKNOWN, has_documents=UNKNOWN):
    """М-1: НК ст. 399 п. 2 пп. 1)-6) и последний абзац (документы) с третьим значением. Факт None или UNKNOWN: не задан.
    Возвращает True, False или UNKNOWN. Установленное отсутствие документов исключает освобождение при любых остальных фактах;
    установленное основание при неизвестных документах даёт UNKNOWN."""
    def ge(x, thr):
        return UNKNOWN if x is None or x is UNKNOWN else x >= thr

    def lt(x, thr):
        return UNKNOWN if x is None or x is UNKNOWN else x < thr

    def neg(x):
        return UNKNOWN if x is None or x is UNKNOWN else (not x)
    grounds = or3(indirect_via_resident, indirect_via_non_controlled,
                  ge(pe_effective_rate, CFC_EFFECTIVE_RATE_MIN), ge(controlled_person_effective_rate, CFC_EFFECTIVE_RATE_MIN),
                  and3(lt(passive_share, CFC_PASSIVE_SHARE_MAX), neg(preferential_jurisdiction)), mfc_investor_resident)
    return and3(grounds, has_documents)


def cfc_reduction_ratio(profit: float, d: float, total_income: float) -> float:
    """НК ст. 399 п. 3 пп. 1), 2), 6), 7): У = ФП x (Д / ССД), ФП положительная финансовая прибыль до налогообложения."""
    if total_income <= 0 or profit <= 0:
        return 0.0
    return profit * (d / total_income)


def cfc_taxable_profit(profit: float, ratio_parts: list[tuple[float, float]] = (), direct_amounts: float = 0.0,
                       preferential_jurisdiction: bool = False, exempt: bool = False, share: float = 1.0,
                       prior_losses: float = 0.0, passive_share: Optional[float] = None) -> float:
    """НК ст. 399 п. 1-3 и ст. 335 п. 2 (П = П1 x Д1 + ...): по одной КИК; share Д доля участия или контроля резидента (0-1);
    prior_losses Уб убытки двух предшествующих периодов (П1 = Пдн - У - Уб); passive_share ДПД: вторая формула П1 = Пдн x ДПД
    (уменьшения и убытки не применяются).
     суммарная прибыль КИК включается в доход резидента. Освобождение (п. 2): 0.
    Уменьшения п. 3 (формулы пп. 1), 2), 6), 7) и суммы пп. 3)-5), 8)-10)) не применяются к КИК из льготных юрисдикций."""
    if exempt:
        return 0.0
    if passive_share is not None:
        return max(profit, 0.0) * passive_share * share
    if preferential_jurisdiction:
        return max(profit, 0.0) * share
    red = sum(cfc_reduction_ratio(profit, d, s) for d, s in ratio_parts) + direct_amounts
    return max(profit - red - prior_losses, 0.0) * share


def cfc_ipn(taxable_cfc_profit: float, reading: str = 'A', other_annual_income: float = 0.0, mrp: Optional[int] = None) -> float:
    """ИПН с прибыли КИК у физического лица-резидента (НК ст. 399 п. 1). Развилка Р3.2-7 (Н3.2-27): шкала ст. 363.
    А (по умолчанию): ст. 399 п. 1 «включается в годовой доход физического лица - резидента»: шкала пп. 1) (10% до 8 500 МРП, 15% свыше).
    Б: как в строке 220.01.056 формы 220.00 (ставка «10 процентов ... в соответствии с подпунктом 4) статьи 363»): шкала пп. 4) (10% до 230 000 МРП, 15% свыше), предназначенная
    для облагаемого дохода ИП на общем режиме. Пример: прибыль 100 000 000 тг, МРП 4 325: А 13 161 875, Б 10 000 000.
    В3-32 п. 4: при А шкала пп. 1) общая с прочим годовым доходом пп. 1) (other_annual_income): налог с КИК = налог с суммы минус налог с прочего дохода.
    Пример: зарплата 30 000 000, прибыль КИК 10 000 000: отдельно 1 000 000, в совокупности 1 161 875 (+161 875 тг). При Б параметр не влияет (шкала пп. 4) ИП).
    mrp: МРП на 1 января года, за который определяется прибыль КИК (ст. 363: «8500-кратного месячного расчетного показателя*», сноска о
    МРП, действующем на 1 января соответствующего финансового года); None (по умолчанию): МРП 2026 года 4 325 из nk/ipn/params.py.
    Пример: прибыль 40 000 000, МРП 4 000: порог 34 000 000, налог 3 400 000 + 6 000 000 x 15% = 4 300 000 (при 4 325: 4 161 875)."""
    from nk.ipn.worker import ipn_scale
    from nk.ipn.other import ipn_ip_general
    from nk.ipn.params import Params
    p = Params() if mrp is None else Params(mrp=mrp)
    x = max(taxable_cfc_profit, 0.0)
    if reading not in ('A', 'B'):
        raise ValueError(reading)
    if reading == 'A':
        o = max(other_annual_income, 0.0)
        return ipn_scale(o + x, p) - ipn_scale(o, p)
    return ipn_ip_general(x, p)


SIMPLE_EXEMPT = {1, 2, 3, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24}


def reduction_400(sub: int, amount: float, hold_years: float = 0.0, issuer_is_subsoil: bool = False,
                  subsoil_share: float = 0.0, preferential_resident: bool = False,
                  listed_on_kz_exchange_open_trading: bool = True, moral_damage: float = 0.0, text: str = 'rus',
                  issuer_resident: bool = True, subsoil_groundwater_only: bool = False, buyer: str = 'third',
                  share_sale_reading: str = 'A', kz_exchange: bool = True, open_trading: bool = True,
                  in_official_list: bool = True, conditions_met: bool = True, cap_mrp: Optional[float] = None,
                  excess_share: float = 0.0, mrp: int = 4325) -> float:
    """НК ст. 400 п. 1: часть дохода, на которую уменьшается доход. Безусловные пп. 1)-3), 7)-24).
    пп. 4) акции и доли резидента: владение более 3 лет, эмитент не недропользователь, имущество недропользователей
    не более 50% активов. пп. 5) долговые бумаги резидента: те же условия, кроме лиц из льготных государств (0).
    пп. 6) открытые торги на бирже РК и бумаги в официальных списках: условие listed_on_kz_exchange_open_trading.
    Р3.5-1 (Н3.5-14): граница 50% по русскому тексту «составляет не более 50 процентов» (включена, text='rus', по умолчанию), по казахскому «50 пайыздан аз болады» (не включена, text='kaz').
    text вне ('rus', 'kaz'): ValueError.
    Условия, выраженные отдельными параметрами (по умолчанию прежний результат):
    issuer_resident: пп. 4) «юридическом лице - резиденте или консорциуме, созданном в Республике Казахстан», пп. 5) «эмитентом которых
    является юридическое лицо - резидент»: False даёт 0.
    subsoil_groundwater_only: пп. 4), 5) «недропользователем не признается недропользователь, являющийся таковым исключительно из-за
    обладания правом на добычу подземных вод и (или) общераспространенных полезных ископаемых для собственных нужд»: True снимает
    issuer_is_subsoil.
    buyer ('third', 'own', 'holding') и share_sale_reading ('A', 'B'): развилка Р3.6-3 (docs/v3/razvilki.md, НК ст. 13 п. 3): доля
    продана своей компании или холдингу; А: продажа, пп. 4) применяется; Б: цена доли это конструктивный дивиденд, пп. 4) не применяется (0).
    Как nk/analysis/poisk_doli.dividend_vs_sale.
    пп. 6) «методом открытых торгов на фондовой бирже, функционирующей на территории Республики Казахстан, ценных бумаг, находящихся на
    день реализации в официальных списках»: три признака отдельно: open_trading, kz_exchange, in_official_list (все и прежний
    listed_on_kz_exchange_open_trading должны быть True).
    conditions_met: пп. 7)-24): условие самого подпункта или статьи 429-436, на которую он отсылает, выполнено (False: 0). Это факт
    вызывающего: пп. 7) актив добыт майнингом; пп. 8), 9) даритель не налоговый агент; пп. 10) работник не гражданин РК; пп. 11) доход
    облагается в иностранном государстве; пп. 12) доход в иностранной валюте за счёт бюджета; пп. 13) алименты по законодательству о
    браке и семье; пп. 14) вред жизни и здоровью по законодательству; пп. 15) ущерб присуждён вступившим в силу судебным актом; пп. 16)
    ребёнку нет 16 лет; пп. 17)-24) доход назван в ст. 429-436 со всеми её условиями (сроки, например ст. 429 пп. 3) до 01.01.2029 по
    ст. 848 п. 2 пп. 3); банк РК по ст. 430 пп. 1); выплаты по законодательству о социальной защите по ст. 431; ст. 434 «в порядке и
    размерах»; источники премий по ст. 435 пп. 2) и т. п.).
    cap_mrp, excess_share, mrp: предел строки статьи 429-436 в МРП на 1 января года: уменьшение min(сумма, cap_mrp x МРП) плюс
    excess_share от превышения (ст. 432 пп. 13): 12 МРП; ст. 436 пп. 12): 6 МРП; пп. 3): 94 МРП; пп. 2): 282 МРП и excess_share 0.8).
    None: без предела. Пример: выплата на обучение 1 000 000, cap_mrp=12: 51 900."""
    if text not in ('rus', 'kaz'):
        raise ValueError(f"text={text!r}: допустимо 'rus' или 'kaz'")
    if buyer not in ('third', 'own', 'holding'):
        raise ValueError(f"buyer={buyer!r}: допустимо 'third', 'own' или 'holding'")
    if share_sale_reading not in ('A', 'B'):
        raise ValueError(f"share_sale_reading={share_sale_reading!r}: допустимо 'A' или 'B'")
    if sub in (4, 5):
        if sub == 5 and preferential_resident:
            return 0.0
        if not issuer_resident:
            return 0.0       # НК ст. 400 п. 1 пп. 4), 5): эмитент резидент
        if sub == 4 and share_sale_reading == 'B' and buyer in ('own', 'holding'):
            return 0.0       # Р3.6-3, вариант Б: конструктивный дивиденд (ст. 13 п. 3)
        subsoil = issuer_is_subsoil and not subsoil_groundwater_only   # пп. 4), 5): подземные воды для собственных нужд
        share_ok = subsoil_share < SUBSOIL_MAX_SHARE if text == 'kaz' else subsoil_share <= SUBSOIL_MAX_SHARE
        ok = hold_years > HOLD_YEARS_MIN and not subsoil and share_ok
        return amount if ok else 0.0
    if sub == 6:
        ok = listed_on_kz_exchange_open_trading and open_trading and kz_exchange and in_official_list
        return amount if ok else 0.0
    if sub not in SIMPLE_EXEMPT:
        raise ValueError(sub)
    if sub >= 7 and not conditions_met:
        return 0.0
    if sub == 14:
        # пп. 14): возмещение вреда жизни и здоровью, за исключением морального вреда (moral_damage часть суммы). Пример: 3 000 000, из них моральный 1 000 000: 2 000 000
        amount = max(amount - moral_damage, 0.0)
    if cap_mrp is not None:
        cap = cap_mrp * mrp
        return min(amount, cap) + excess_share * max(amount - cap, 0.0)
    return amount


def reduction_400_3vl(sub: int, amount: float, hold_years=UNKNOWN, issuer_is_subsoil=UNKNOWN, subsoil_share=UNKNOWN,
                      preferential_resident=UNKNOWN, listed_on_kz_exchange_open_trading=UNKNOWN, moral_damage=UNKNOWN,
                      text: str = 'rus'):
    """НК ст. 400 п. 1 (М-1): как reduction_400, но не заданный факт (None или UNKNOWN) не заменяется значением по умолчанию.
    пп. 4): владение более 3 лет И эмитент не недропользователь И доля имущества недропользователей в пределах 50%.
    пп. 5): то же, но получатель из льготного государства (preferential_resident) даёт 0 при любых остальных фактах.
    пп. 6): бумага на открытых торгах биржи РК. пп. 14): вычитается моральный вред. Остальные подпункты безусловные.
    Результат: сумма уменьшения, 0.0 или UNKNOWN, если исход зависит от не заданного факта."""
    def u(x):
        return UNKNOWN if x is None else x

    if sub in (4, 5):
        if sub == 5 and u(preferential_resident) is True:
            return 0.0
        h = u(hold_years)
        hold_ok = UNKNOWN if h is UNKNOWN else h > HOLD_YEARS_MIN
        sh = u(subsoil_share)
        if sh is UNKNOWN:
            share_ok = UNKNOWN
        else:
            share_ok = sh < SUBSOIL_MAX_SHARE if text == 'kaz' else sh <= SUBSOIL_MAX_SHARE
        iss = u(issuer_is_subsoil)
        ok = and3(hold_ok, _not3(iss), share_ok)
        if sub == 5:
            ok = and3(ok, _not3(u(preferential_resident)))
        return amount if ok is True else (0.0 if ok is False or amount == 0 else UNKNOWN)
    if sub == 6:
        ok = u(listed_on_kz_exchange_open_trading)
        return UNKNOWN if (ok is UNKNOWN and amount != 0) else (amount if ok is True else 0.0)
    if sub == 14:
        m = u(moral_damage)
        return UNKNOWN if (m is UNKNOWN and amount != 0) else max(amount - (0.0 if m is UNKNOWN else m), 0.0)
    if sub in SIMPLE_EXEMPT:
        return amount
    raise ValueError(sub)


def _not3(x):
    return UNKNOWN if (x is UNKNOWN or x is None) else (not x)


def late_claim_allowed(payment_year: int, claim_year: int) -> bool:
    """НК ст. 400 п. 2: по пп. 12)-24) физлицо вправе обратиться к агенту в течение года выплаты и следующего года."""
    return claim_year in (payment_year, payment_year + 1)


# --- НК ст. 401-404: личные вычеты ---
DEDUCTION_ORDER = ('социальные платежи', 'базовый', 'социальные')       # НК ст. 401 п. 3: порядок применения
SOCIAL_PAYMENTS = ('ОПВ', 'ВОСМС', 'социальные отчисления по ГПХ')        # НК ст. 402


def social_deduction_full(mrp: int = 4325, inv12: bool = False, category_882: bool = False,
                          disabled_children_under_18: int = 0, disabled_from_childhood_wards: int = 0,
                          adopted_under_18: int = 0, foster_children: int = 0,
                          guardian_excluded: bool = False, adoption_reading: str = 'A',
                          adopted_disabled: int = 0, foster_disabled: int = 0, pp3_claimed_by_other: bool = False,
                          text: str = 'rus') -> float:
    """НК ст. 404 п. 1: вычеты складываются. пп. 1) 5000 МРП (инвалидность 1, 2 группы); пп. 2) 882 МРП (инвалидность
    3 группы, ребёнок с инвалидностью, участники ВОВ и приравненные); пп. 3) 882 МРП за каждого ребёнка с инвалидностью до 18 лет,
    за каждого с инвалидностью с детства, за каждого усыновлённого до 18 лет, за каждого приёмного. Не применяется пп. 3)
    к работникам организаций, опекающим по службе, и к вступившим в брак с родителем усыновляемого (guardian_excluded).
    adoption_reading: развилка Р3.6-2, 'A' или 'B'; иное значение: ValueError.
    pp3_claimed_by_other: пп. 3) «одним из родителей, опекунов, попечителей ... одним из усыновителей ... одним из приемных родителей»
    (sources/nk/st_0404.txt строки 11-14): вычет за ребёнка получает один из них; True: вычет пп. 3) уже применяет другой родитель
    (опекун, усыновитель), у этого лица вычета пп. 3) нет (0). Факт передаёт вызывающий.
    text: единица счёта усыновлённых и приёмных детей (Н3.9-88). 'rus' (по умолчанию): «за каждое такое лицо», за каждого ребёнка;
    'kaz' (sources/nk2025_kaz.txt строки 7157-7158): «әрбір бала асырап алушы үшін – осындай адамдардың бірі», «әрбір ата-ана үшін»:
    за каждого усыновителя (приёмного родителя), у одного из них: один вычет 882 МРП независимо от числа детей. Иное: ValueError.
    Пример: три приёмных ребёнка: 'rus' 11 443 950, 'kaz' 3 814 650."""
    if adoption_reading not in ('A', 'B'):
        raise ValueError(f"adoption_reading={adoption_reading!r}: допустимо 'A' или 'B'")
    if text not in ('rus', 'kaz'):
        raise ValueError(f"text={text!r}: допустимо 'rus' или 'kaz'")
    total = 0.0
    if inv12:
        total += 5000 * mrp
    if category_882:
        total += 882 * mrp
    if not guardian_excluded and not pp3_claimed_by_other:
        if adoption_reading == 'B':
            # Р3.6-2, вариант Б: «за каждое такое лицо» относится к лицам с инвалидностью: усыновлённые и приёмные считаются только с инвалидностью
            adopted_under_18, foster_children = adopted_disabled, foster_disabled
        if text == 'kaz':
            # Н3.9-88: по государственному тексту вычет за усыновителя (приёмного родителя), а не за каждого ребёнка
            adopted_under_18, foster_children = min(adopted_under_18, 1), min(foster_children, 1)
        total += 882 * mrp * (disabled_children_under_18 + disabled_from_childhood_wards + adopted_under_18 + foster_children)
    return total


def social_deduction_full_3vl(mrp: int = 4325, inv12=UNKNOWN, category_882=UNKNOWN, disabled_children_under_18=UNKNOWN,
                              disabled_from_childhood_wards=UNKNOWN, adopted_under_18=UNKNOWN, foster_children=UNKNOWN,
                              guardian_excluded=UNKNOWN):
    """НК ст. 404 п. 1 (М-1): как social_deduction_full, но основания (пп. 1), 2)), число детей и исключение опекунов по службе
    могут быть не заданы (None или UNKNOWN). Перебираются все допустимые значения не заданных фактов: один исход: он и возвращается,
    иначе UNKNOWN. Не заданное число детей при неисключённом опекуне даёт UNKNOWN (число не перебирается). Чтение Р3.6-2 (вариант Б) здесь не поддержано: только вариант А."""
    def u(x):
        return UNKNOWN if x is None else x

    flags = [u(inv12), u(category_882), u(guardian_excluded)]
    counts = [u(disabled_children_under_18), u(disabled_from_childhood_wards), u(adopted_under_18), u(foster_children)]
    results = set()
    import itertools
    options = [(True, False) if f is UNKNOWN else (f,) for f in flags]
    for a, b, g in itertools.product(*options):
        if g is True:
            n = 0
        elif any(c is UNKNOWN for c in counts):
            return UNKNOWN
        else:
            n = sum(counts)
        results.add((5000 * mrp if a else 0) + (882 * mrp if b else 0) + 882 * mrp * n)
        if len(results) > 1:
            return UNKNOWN
    return float(results.pop())


def cfc_taxable_profit_3vl(profit: float, ratio_parts: list = (), direct_amounts: float = 0.0, preferential_jurisdiction=UNKNOWN,
                           exempt=UNKNOWN, share: float = 1.0, prior_losses: float = 0.0, passive_share=UNKNOWN):
    """Вариант cfc_taxable_profit с «неизвестно» (М-1 часть 61, НК ст. 399 п. 1-3, ст. 335 п. 2): освобождение по ст. 399 п. 2 (exempt) и регистрация в
    государстве с льготным налогообложением (preferential_jurisdiction: уменьшения п. 3 и убытки не применяются) по умолчанию не заданы (True, False, None
    или UNKNOWN). Формула ст. 335 п. 2 «определяемая резидентом, по одной из следующих формул»: passive_share число (вторая формула, П1 = Пдн x ДПД),
    None (установлено: резидент выбрал первую формулу, как в исходной функции) или UNKNOWN (по умолчанию: выбор формулы и доля пассивных доходов не заданы).
    Перебор доопределений в cfc_taxable_profit: исход известен, если он один. При незаданной формуле вторая формула даёт от 0 до Пдн x Д (ДПД от 0 до 1):
    исход известен, только если Пдн x Д равно 0 и первая формула тоже даёт 0, либо освобождение установлено.
    Пример: прибыль 1 000 000, доля 1, первая формула, юрисдикция не льготная, освобождение не задано: UNKNOWN (0 или 1 000 000; исходная функция
    дала бы 1 000 000); освобождение установлено: 0.0 при любом остальном."""
    from nk.core.tri import by_cases3
    if exempt is True:
        return 0.0
    formula_unknown = passive_share is UNKNOWN
    first = by_cases3(cfc_taxable_profit, {'preferential_jurisdiction': (True, False), 'exempt': (True, False)}, profit=profit, ratio_parts=ratio_parts,
                      direct_amounts=direct_amounts, preferential_jurisdiction=preferential_jurisdiction, exempt=exempt, share=share,
                      prior_losses=prior_losses, passive_share=None if formula_unknown else passive_share)
    if not formula_unknown:
        return first
    if max(profit, 0.0) * share != 0 or first is UNKNOWN or first != 0:
        return UNKNOWN
    return 0.0
