"""Пункт 10.2: полная нагрузка субъекта с налогами обеих волн (годовая, тенге, 2026).
Первая волна: nk.run (person_burden, subject_burden). Вторая волна добавляет:
 домохозяйства: налог на транспортные средства (НК гл. 59-61), налог на имущество физлиц (ст. 602 п. 1, жильё без освобождений ст. 601: завышение для малых объектов),
   налог на земельный участок при жилье (ст. 602 п. 3, без учёта категории и местных поправок), НДС с покупок в иностранных интернет-магазинах (ст. 827: 16% с суммы, если покупатель в РК);
 субъекты: налог на транспорт организации (флот одинаковых легковых 5 лет, ст. 565), налог на имущество организации (ст. 592, 593; база: балансовая стоимость на 1 января),
   КПН у источника с выплат нерезидентам (ст. 682 пп. 1): 20% прочих доходов, НДС на импорт из ЕАЭС (ст. 520, 16% с эаес-закупок, только у НЕплательщиков НДС: у плательщиков к зачёту).
Не включено: акцизы (в популяции только доля подакцизной деятельности, нет объёмов), земельный налог субъектов (нет категории и бонитета), плата за недра и природу (нет объёмов), КПН недропользователей без ст. 305-316 (признак subsoil_user у 9 ТОО создан, но не читается: нет данных по контрактам),
игорный налог (число столов не задано), налог на транспорт ИП на спецрежиме с освобождениями. Допущения помечены: «приблизительно»."""
import pathlib
import numpy as np
import pandas as pd
from nk.population.generator import households, subjects
from nk.population.features2 import household_features2, subject_features2
from nk import run as run1
from nk.transport.tax import Vehicle, person_tax, org_tax, annual_tax, benefit_target, excluded_from_person_benefit, AUTO_KINDS_5, AUTO_KINDS_6
from nk.property.individual import progressive_tax, yard_plot_tax, tax_with_exemption, exempt_land, settlement_row, statutory_value, total_tax, agri_lph_plot_tax, housing_land_rate, housing_value, ancillary_value, object_value_share, K_MRP_2026
from nk.property import legal as prop_legal
from nk.ecom.foreign_vat import vat_amount as eshop_vat, vat_excluded
from nk.nds.core import vat_rate
from nk.nonres.rates import tax_at_source
from nk.eaeu.vat import RATE_STD

ROOT = pathlib.Path(__file__).resolve().parents[1]


DISABILITY_GROUPS = ('inv12', 'inv3', 'other')     # значения disability_group популяции (пусто или None: группы нет)
OTHER_READINGS = ('veteran', 'inv3', 'parent')     # Р3.2-9: чтения группы 'other' (nk.total.OTHER_READING)


def _group(row):
    """disability_group строки: None, если группы нет (None, '', NaN); значение вне DISABILITY_GROUPS: ValueError (опечатка не должна давать льготу)."""
    g = getattr(row, 'disability_group', None)
    if g is None or (isinstance(g, float) and g != g) or g == '':
        return None
    if g not in DISABILITY_GROUPS:
        raise ValueError(f'disability_group вне перечня {DISABILITY_GROUPS}: {g!r}')
    return g


def _other_reading(other_reading):
    from nk import total
    r = total.OTHER_READING if other_reading is None else other_reading
    if r not in OTHER_READINGS:
        raise ValueError(f'other_reading вне перечня {OTHER_READINGS}: {r!r}')
    return r


def is_disabled(row, other_reading: str | None = None) -> bool:
    """Признак «льгота лица с инвалидностью» (НК ст. 563 п. 3 пп. 6), ст. 597 п. 2 пп. 2)): disability_group задана (inv12, inv3, other). Допущение В3-7: срок установления инвалидности
    (бессрочно) в популяции не задан. Группа 'other' (882 МРП, ст. 404 п. 1 пп. 2), 3)) читается по other_reading (None: nk.total.OTHER_READING; Р3.2-9, Б3-63): 'veteran' (по умолчанию: ветеран или
    труженик тыла, льготы ст. 563 п. 3 пп. 5), ст. 597 п. 2 пп. 2) есть, ОСМС платится) и 'inv3': льготы есть; 'parent' (родитель ребёнка с инвалидностью): льгот по транспорту и имуществу нет, но земельные участки освобождены (ст. 597 п. 2 пп. 4), Г3-41).
    Значение группы вне ('inv12', 'inv3', 'other', пусто) и other_reading вне ('veteran', 'inv3', 'parent'): ValueError."""
    g = _group(row)
    reading = _other_reading(other_reading)
    if g == 'other' and reading == 'parent':
        return False
    return g is not None


# Явное основание льгот физлица (параметр person_category функций ниже). НК ст. 563 п. 3 пп. 5): ветераны, герои, кавалеры, многодетные матери («Мать-героиня»,
# «Алтын алқа», «Күміс алқа»): транспорт по категории '5'; пп. 6): лица с инвалидностью: '6'. НК ст. 597 п. 2: пп. 1) герои (имущество 1000 МРП), пп. 2) ветераны и лица
# с инвалидностью (1500 МРП, земля), пп. 3) сироты (всё), пп. 4) родитель ребёнка с инвалидностью (земля), пп. 5) «Мать-героиня», «Алтын алқа» (не «Күміс алқа»), отдельно
# проживающие пенсионеры (1000 МРП, жилищная и придомовая земля). 'none': основания нет.
PERSON_CATEGORIES = ('hero', 'veteran', 'disabled', 'orphan', 'parent_disabled_child', 'large_family_mother', 'kumis_alka_mother', 'lonely_pensioner', 'none')
TRANSPORT_BY_CATEGORY = {'hero': '5', 'veteran': '5', 'large_family_mother': '5', 'kumis_alka_mother': '5', 'disabled': '6'}


def _person_category(person_category):
    if person_category is not None and person_category not in PERSON_CATEGORIES:
        raise ValueError(f'person_category вне перечня {PERSON_CATEGORIES}: {person_category!r}')
    return person_category


def transport_category(row, other_reading: str | None = None, person_category: str | None = None) -> str | None:
    """Б3-65 п. 5: основание транспортной льготы. 'other' при чтении 'veteran' (по умолчанию): ветеран, НК ст. 563 п. 3 пп. 5) (категория '5': AUTO_KINDS_5);
    лицо с инвалидностью (inv12, inv3, 'other' при 'inv3'): пп. 6) (категория '6': AUTO_KINDS_6, мотоколяски). Основания нет (группы нет, 'other' при 'parent'): None
    (было '6'; на расчёт не влияло: льгота без основания не даётся). person_category (явное основание, PERSON_CATEGORIES): вместо disability_group; категории пп. 1)-4)
    (КФХ, юрлица, госучреждения, общественные объединения) у физлица-домохозяйства не возникают: их считает nk.transport.tax.org_tax."""
    if _person_category(person_category) is not None:
        return TRANSPORT_BY_CATEGORY.get(person_category)
    g = _group(row)
    reading = _other_reading(other_reading)
    if g is None or (g == 'other' and reading == 'parent'):
        return None
    return '5' if g == 'other' and reading == 'veteran' else '6'


def lonely_pensioner_hh_ids(df, registered_only_pensioners: dict | None = None) -> set:
    """Допущение В3-7 (НК ст. 597 п. 2 пп. 5) ч. 2: «отдельно проживающие пенсионеры»: по адресу зарегистрированы исключительно пенсионеры): в популяции регистрации нет,
    поэтому отдельно проживающим считается домохозяйство без детей, где у каждого члена пенсия (pension_year > 0). Возвращает множество hh_id.
    registered_only_pensioners: {hh_id: bool} по данным регистрации (по адресу зарегистрированы исключительно пенсионеры); для hh_id из словаря признак берётся из него,
    а не из состава домохозяйства. Многодетные матери пп. 5) и месяц возникновения права (ст. 603 п. 6) задаются в hh_wave2 (person_category, benefit_months)."""
    g = df.groupby('hh_id').agg(allp=('pension_year', lambda s: bool((s > 0).all())), ch=('children', 'max'))
    out = set(g[g.allp & (g.ch == 0)].index)
    for h, flag in (registered_only_pensioners or {}).items():
        if h in g.index:
            (out.add if flag else out.discard)(h)
    return out


HOUSING_BASE = 'st600'    # Е3-12: 'st600' (база по ст. 600 п. 1: Сб x S x К, площадь есть) или 'market' (рыночная стоимость популяции как база: прежний расчёт, завышение)
HOUSING_BASES = ('st600', 'market')
SECOND_KINDS = ('housing', 'garage_parking', 'storage_cold_extension_basement')   # НК ст. 600 п. 3: вид второго объекта


def housing_objects(row, base: str | None = None, second_area_m2: float | None = None, second_kind: str = 'housing', k_physical: float = 1.0, k_func: float = 1.0,
                    k_zone: float = 1.0, k_lux: float = 1.0, share: float = 1.0, area_m2: float | None = None) -> list:
    """Стоимости объектов жилья для налога на имущество физлиц. НК ст. 600 п. 1: стоимость определяет Государственная корпорация по формуле
    С = Сб x S x К физ x К функц x К зон x К изм.мрп x К роск, а не рынок; ст. 602 п. 1: шкала применяется к этой стоимости.
    base None (HOUSING_BASE, вызов из hh_wave2): если площади нет в строке (тесты, ручные примеры), берётся заданная стоимость (допущение, вариант Б Р3.2-1 для таких строк;
    в популяции площадь есть у всего жилья). Явный base='st600' без площади: ValueError (стоимость по ст. 600 п. 1 без S не определяется). base вне ('st600', 'market'): ValueError.
    Площадь есть, рыночной стоимости нет: стоимость по формуле. area_m2: площадь на дату оценки (вместо dwelling_area_m2 строки).
    Вторая недвижимость: second_area_m2 (в популяции нет: площадь пропорциональна отношению стоимостей, допущение); second_kind: 'housing' (жилище, по умолчанию),
    'garage_parking' (15% Сб), 'storage_cold_extension_basement' (25% Сб), ст. 600 п. 3, без К функц и К роск.
    Коэффициенты основного жилища (в популяции нет года ввода, этажа, стен, зоны: К = 1): k_physical (ст. 600 п. 4, nk.property.individual.k_phys), k_func (п. 5, k_functional),
    k_zone (п. 6), k_lux (п. 8, от 1 до 1,5); второго жилища: К = 1 кроме k_zone. share: доля в общей долевой собственности (п. 10), к каждому объекту."""
    if base is not None and base not in HOUSING_BASES:
        raise ValueError(f'base вне перечня {HOUSING_BASES}: {base!r}')
    if second_kind not in SECOND_KINDS:
        raise ValueError(f'second_kind вне перечня {SECOND_KINDS}: {second_kind!r}')
    if not 0 < share <= 1:
        raise ValueError(share)
    if not 1.0 <= k_lux <= 1.5 + 1e-12:
        raise ValueError('К роск от 1 до 1,5 (НК ст. 600 п. 8)')
    strict = base == 'st600'
    base = base or HOUSING_BASE
    area = area_m2 if area_m2 is not None else (getattr(row, 'dwelling_area_m2', 0.0) or 0.0)
    dv = getattr(row, 'dwelling_value', 0) or 0
    sv = getattr(row, 'second_property_value', 0) or 0
    market = [object_value_share(v, share) for v in (dv, sv) if v > 0]
    if base == 'market':
        return market
    if area <= 0:
        if strict and (dv > 0 or sv > 0):
            raise ValueError('НК ст. 600 п. 1: стоимость без площади не определяется')
        return market
    if sv > 0 and second_area_m2 is None and dv <= 0:
        if strict:
            raise ValueError('площадь второго объекта не задана, а отношение стоимостей не определено')
        return market
    r = settlement_row(int(getattr(row, 'hh_id', 0)))
    out = [housing_value(r, area, k_physical, k_func, k_zone, K_MRP_2026, k_lux)]
    if sv > 0 or second_area_m2:
        a2 = second_area_m2 if second_area_m2 is not None else area * sv / dv
        if second_kind == 'housing':
            out.append(housing_value(r, a2, 1.0, 1.0, k_zone, K_MRP_2026))
        else:
            out.append(ancillary_value(r, second_kind, a2, 1.0, k_zone, K_MRP_2026))
    return [object_value_share(v, share) for v in out] if share != 1 else out


def _months(span) -> set:
    """Месяцы (0..11) периода span = (с месяца, до месяца): месяц начала включается, месяц конца нет (НК ст. 563 п. 6, ст. 566 п. 4, ст. 603 п. 3, 6);
    None на месте границы: с начала или до конца года; span None: весь год."""
    if span is None:
        return set(range(12))
    a, b = span
    for m in (a, b):
        if m is not None and not 1 <= m <= 12:
            raise ValueError(f'месяц 1..12: {span!r}')
    return set(range((a - 1) if a else 0, (b - 1) if b else 12))


LAND_KINDS_HH = ('yard', 'lph_garden_dacha')     # вид участка домохозяйства: придомовой (ст. 602 п. 3) или ЛПХ, садоводство, дача (ст. 602 п. 4)
ESHOP_READINGS = ('A', 'B')                       # Р4.6-1 (docs/v4/razvilki.md:25): A: 16% сверх цены; B: цена включает НДС (16/116)


def hh_wave2(row, lonely_pensioner: bool = False, other_reading: str | None = None, person_category: str | None = None, coef_on_surcharge: bool = True,
             car_owner_change_after_2013: list | None = None, car_owned_months: list | None = None, benefit_months: tuple | None = None,
             exemption_reading: str = 'A', rented_out: list | None = None, property_owned_months: tuple | None = None,
             land_kind: str | None = None, land_under_dwelling_m2: float = 0.0, yard_above_rate: float | None = None,
             eshop_reading: str = 'A', eshop_seller_registered: bool = True, eshop_customs_paid_part: float = 0.0, eshop_in_eaeu_import: bool = False) -> dict:
    """Налоги физлиц второй волны по строке-домохозяйству (имущество записано на строке члена 0). Льготы (В3-7): лицо с инвалидностью (disability_group): транспорт
    ст. 563 п. 3 пп. 6) по одному автотранспортному средству с наибольшим налогом (п. 5); имущество ст. 597 п. 2 пп. 2) в пределах 1500 МРП; земельный участок при жилье
    освобождён (пп. 2)); отдельно проживающие пенсионеры (lonely_pensioner, допущение выше): ст. 597 п. 2 пп. 5): имущество в пределах 1000 МРП, придомовой участок освобождён.
    Значения по умолчанию всех параметров ниже дают прежний расчёт популяции (в ней этих признаков нет: допущения).
    other_reading: чтение группы 'other' (Р3.2-9), None: nk.total.OTHER_READING. person_category (PERSON_CATEGORIES): явное основание льгот вместо disability_group
    и lonely_pensioner (герой, многодетная мать, сирота и т. д., ст. 563 п. 3 пп. 5), ст. 597 п. 2 пп. 1)-5)).
    Транспорт: coef_on_surcharge (Р2-2, nk.transport.tax.annual_tax); car_owner_change_after_2013: [bool по car1, car2] (ст. 563 п. 4, по умолчанию False);
    car_owned_months: [(месяц приобретения, месяц передачи) по car1, car2] (ст. 566 п. 3-5); benefit_months: (с месяца, до месяца) права на льготу (ст. 563 п. 6, ст. 603 п. 6;
    по умолчанию весь год).
    Имущество: exemption_reading (Р2-14, nk.property.individual.tax_with_exemption); rented_out: [bool по объектам] (ст. 597 п. 3); property_owned_months: (месяц приобретения,
    месяц передачи) общий для объектов строки (ст. 603 п. 3; объекты с разными периодами считать отдельными вызовами).
    Земля: land_kind ('yard' по умолчанию; 'lph_garden_dacha': ст. 602 п. 4, льгота пп. 5) на такой участок не распространяется); land_under_dwelling_m2: площадь под жилищем
    (ст. 602 п. 2, ставка графы 4 ст. 577 по строке населённого пункта); yard_above_rate: ставка маслихата свыше лимита площади (ст. 602 п. 3).
    Иностранные покупки: eshop_reading (Р4.6-1); eshop_seller_registered (ст. 826 п. 1: продавец зарегистрирован по ст. 102, иначе НДС нет);
    eshop_customs_paid_part, eshop_in_eaeu_import (ст. 826 п. 4 пп. 1), 2))."""
    t = {}
    vs = []
    pc = _person_category(person_category)
    reading = _other_reading(other_reading)
    if exemption_reading not in ('A', 'B', 'C'):
        raise ValueError(exemption_reading)
    if land_kind is not None and land_kind not in LAND_KINDS_HH:
        raise ValueError(f'land_kind вне перечня {LAND_KINDS_HH}: {land_kind!r}')
    if eshop_reading not in ESHOP_READINGS:
        raise ValueError(eshop_reading)
    if pc is None:
        disabled = is_disabled(row) if other_reading is None else is_disabled(row, reading)   # вызов с одним аргументом: scripts/lgoty_fiz_h3414.py подменяет is_disabled
        parent = _group(row) == 'other' and reading == 'parent'   # Г3-41: НК ст. 597 п. 2 пп. 4): один из родителей ребёнка с инвалидностью, земля под жильём, придомовая, ЛПХ, гараж; объекты ст. 599 пп. 1) и транспорт без льготы
        # Г3-43: пп. 4) (только земля) и пп. 5) (имущество в пределах 1000 МРП и придомовой участок) независимы: при совпадении земля по пп. 4), имущество по пп. 5)
        cat = 'disabled' if disabled else ('lonely_pensioner' if lonely_pensioner else ('parent_disabled_child' if parent else None))
        cat_land = cat if not (parent and cat == 'lonely_pensioner') else 'parent_disabled_child'
        tcat = transport_category(row, reading)
        benefit = disabled
    else:
        cat = cat_land = None if pc == 'none' else pc
        tcat = TRANSPORT_BY_CATEGORY.get(pc)
        benefit = tcat is not None
    ben = _months(benefit_months)
    chg, own = [], []
    for k in (1, 2):
        cc = getattr(row, f'car{k}_engine_cc')
        if cc:
            vs.append(Vehicle('car', engine_cc=int(cc), year_made=2026 - int(getattr(row, f'car{k}_age_years'))))
            chg.append(bool(car_owner_change_after_2013[k - 1]) if car_owner_change_after_2013 else False)
            own.append(_months(car_owned_months[k - 1]) if car_owned_months else set(range(12)))
    if vs:
        if car_owned_months is None:
            t['Транспорт физлица'] = person_tax(vs, 2026, benefit=benefit, benefit_months_n=len(ben), owner_change_after_2013=chg,
                                                coef_on_surcharge=coef_on_surcharge, category=tcat or '5')
        else:
            # НК ст. 566 п. 3 (налог за месяцы владения), ст. 563 п. 4-6 (одно средство с наибольшей суммой исчисленного налога, за месяцы права на льготу)
            annual = [annual_tax(v, 2026, coef_on_surcharge=coef_on_surcharge) for v in vs]
            taxes = [a * len(o) / 12 for a, o in zip(annual, own)]
            total_t = sum(taxes)
            if benefit:
                elig = AUTO_KINDS_6 if tcat == '6' else AUTO_KINDS_5
                idx = benefit_target(taxes, [excluded_from_person_benefit(v, c) or v.kind not in elig for v, c in zip(vs, chg)])
                if idx is not None:
                    total_t -= annual[idx] * len(own[idx] & ben) / 12
            t['Транспорт физлица'] = round(total_t, 2)
    objs = housing_objects(row)
    if objs:
        full = total_tax(objs)
        if cat in ('hero', 'veteran', 'disabled', 'orphan', 'large_family_mother', 'lonely_pensioner'):
            ex = tax_with_exemption(objs, cat, rented_out_flags=rented_out, reading=exemption_reading)
        else:
            ex = full       # НК ст. 597 п. 2 пп. 4): у родителя ребёнка с инвалидностью льготы по объектам ст. 599 пп. 1) нет; совокупный режим ст. 604 через total_tax
        if benefit_months is None and property_owned_months is None:
            t['Имущество физлица'] = ex
        else:
            # НК ст. 603 п. 3: за месяцы владения; п. 6: льгота с 1 числа месяца возникновения права до 1 числа месяца прекращения
            po = _months(property_owned_months)
            t['Имущество физлица'] = round(full * len(po - ben) / 12 + ex * len(po & ben) / 12, 2)
    if row.land_area_ha > 0:
        kind = land_kind or 'yard'
        exempt = bool(cat_land and exempt_land(cat_land, kind))
        if kind == 'lph_garden_dacha':
            # НК ст. 602 п. 4: до 0,50 га 20 тг за 0,01 га, свыше 100 тг
            land = agri_lph_plot_tax(row.land_area_ha)
        else:
            # НК ст. 602 п. 3: пп. 1) столица, города республиканского и областного значения (строки ст. 600 п. 2 №1-21): свыше 1000 кв. м 6,00 тг;
            # пп. 2) прочие (города районного значения, поселки, села, строки 22-24): свыше 5000 кв. м 1,00 тг. Тип по строке допущения о категории
            # населённого пункта (settlement_row, Е3-16), если у домохозяйства есть жильё (площадь или стоимость; без жилья: прочие пункты, допущение).
            # Земля под самим жилищем (ст. 602 п. 2): land_under_dwelling_m2 (в популяции площади застройки нет: 0).
            has_dwelling = bool(getattr(row, 'dwelling_area_m2', 0.0)) or (getattr(row, 'dwelling_value', 0) or 0) > 0
            srow = settlement_row(int(getattr(row, 'hh_id', 0)))
            big = srow <= 21 if has_dwelling else False
            under = min(max(land_under_dwelling_m2, 0.0), row.land_area_ha * 10_000)
            land = yard_plot_tax(row.land_area_ha * 10_000 - under, big_city=big, above_rate=yard_above_rate)
            if under > 0:
                land = round(land + under * housing_land_rate(srow), 2)
        if not exempt:
            t['Земля при жилье'] = land
        elif benefit_months is not None and len(ben) < 12:
            t['Земля при жилье'] = round(land * (12 - len(ben)) / 12, 2)   # НК ст. 603 п. 6: без льготы за месяцы вне права
    if row.foreign_eshop_purchases_year > 0 and eshop_seller_registered:
        # НК ст. 826 п. 1: плательщик НДС только иностранная компания, зарегистрированная по ст. 102; п. 4: без части, по которой уплачен совокупный таможенный платёж,
        # и без стоимости, включённой в облагаемый импорт ЕАЭС
        base = vat_excluded(row.foreign_eshop_purchases_year, eshop_customs_paid_part, eshop_in_eaeu_import)
        if eshop_reading == 'B':
            base = base / (1 + vat_rate('std', 2026))    # Р4.6-1 вариант Б: цена покупки включает НДС
        if base > 0:
            t['НДС иностранные покупки'] = eshop_vat(base)
    return t


FARM_NONPRODUCTION_SHARE = 0.0  # доля имущества КФХ вне производства сельхозпродукции (А2-56); допущение: 0


IP_TYPES = ('ip_simplified', 'ip_general', 'farm')


# Развилка (I11a, хвост п. 13; запись в docs/razvilki.md ведёт другой инженер): НК ст. 566 п. 2 исключает из уменьшения на 70 % средства, «указанные в
# подпункте 1) пункта 3 статьи 563»; спецтехника сельхозпроизводителя, переданная в пользование (ст. 563 п. 3 ч. 2): 'A' исключение действует (вид средства),
# 'B' не действует (пп. 1) описывает технику, используемую в собственном производстве, переданная под него не подпадает).
TRANSFERRED_SPECIAL_READING = 'A'


def subj_wave2(row, se_eaeu_payer: bool = False, vehicles: list | None = None, vehicles_transferred_to_use: bool = False,
               property_values_13: list | None = None, social_entrepreneur: bool = False, farm_nonproduction_share: float | None = None,
               agri_producer: bool = False, nonres_kz_source: bool = True, transferred_special_reading: str | None = None) -> dict:
    """Налоги субъекта второй волны. Развилка Р3.4-2 (Ж3-7, НК ст. 512 пп. 2) последний абзац: «физическое лицо, импортирующее товары в целях предпринимательской деятельности»):
    se_eaeu_payer=False (Б, по умолчанию): самозанятый не плательщик НДС при ввозе из ЕАЭС; True (А): самозанятый, ввозящий товары для своей деятельности, платит НДС 16% с импорта ЕАЭС.
    Транспорт (НК ст. 565 п. 1, 4, 8): vehicles (список nk.transport.tax.Vehicle с видом, объёмом или грузоподъёмностью, годом выпуска): налог по каждому средству по норме.
    Допущение: в популяции состава автопарка нет (только vehicles_count и vehicles_engine_cc_avg); без vehicles все средства считаются легковыми со средним объёмом
    двигателя и годом выпуска 2021 (5 лет), что неверно при разных объёмах (ставка ступенчатая) и для грузовых. farm (глава КФХ на спецрежиме): освобождение НК ст. 563 п. 3 пп. 2)
    через org_tax(person='kfh_regime'); vehicles_transferred_to_use: ст. 563 п. 3 ч. 2 (передача в пользование, аренду: пп. 2) не применяется).
    Имущество (НК ст. 591 п. 3): property_values_13: балансовые стоимости на 1 число 12 месяцев и на 1 января следующего года, база = 1/13 суммы.
    Допущение: без помесячных данных база = property_book_value (одна стоимость за год). social_entrepreneur: ст. 592 п. 2 (0,5%); farm_nonproduction_share: доля
    непроизводственного имущества КФХ (ст. 588 п. 3 пп. 1)), None: FARM_NONPRODUCTION_SHARE; agri_producer: юрлицо-сельхозпроизводитель ст. 593 п. 1 ч. 2 (налог x 0,3; для ИП ValueError);
    у него же транспорт (I11a): спецтехника из перечня не облагается (ст. 563 п. 3 пп. 1), при передаче в пользование облагается, ч. 2 п. 3), по остальным средствам
    налог уменьшается на 70 % (ст. 566 п. 2). transferred_special_reading (None: TRANSFERRED_SPECIAL_READING = 'A'): спецтехника, переданная в пользование,
    'A' уменьшения не получает (ст. 566 п. 2 исключает средства «указанные в подпункте 1) пункта 3 статьи 563»: вид средства), 'B' получает (переданная в
    пользование уже не «используемая в процессе собственного производства» из пп. 1), под исключение не подпадает).
    nonres_kz_source: False, если выплаты нерезиденту не доход из источников в РК (ст. 679 п. 1), налога у источника нет."""
    t = {}
    if row.type == 'self_employed':
        if se_eaeu_payer and getattr(row, 'eaeu_import_purchases', 0) > 0:
            t['НДС импорт ЕАЭС'] = row.eaeu_import_purchases * RATE_STD
        return t
    if vehicles is None and row.vehicles_count > 0:
        # допущение (см. докстринг): легковые со средним объёмом двигателя, 5 лет
        vehicles = [Vehicle('car', engine_cc=int(row.vehicles_engine_cc_avg), year_made=2021)] * int(row.vehicles_count)
    if vehicles:
        if row.type == 'farm':
            # НК ст. 563 п. 3 пп. 2) (sources/nk/st_0563.txt:9-10): глава КФХ на спецрежиме не платит по одному легковому до 2500 куб. см, пикапу, грузовым по нормативу
            t['Транспорт организации'] = org_tax(vehicles, 2026, 'kfh_regime', transferred_to_use=vehicles_transferred_to_use,
                                                 arable_ha=float(getattr(row, 'farm_land_ha', 0.0) or 0.0))
        elif agri_producer:
            # I11a: юрлицо-сельхозпроизводитель ст. 357 п. 2 пп. 1), 2): НК ст. 563 п. 3 пп. 1) (sources/nk/st_0563.txt:8) спецтехника из перечня не облагается
            # (org_tax person='agri_legal'; при передаче в пользование ч. 2 п. 3 освобождения нет); ст. 566 п. 2 (sources/nk/st_0566.txt:3) налог по
            # остальным средствам уменьшается на 70 % (было: agri_producer действовал только на имущество, транспорт без освобождений)
            from nk.transport.tax import legal_entity_agri_reduction
            rest = [v for v in vehicles if not v.agri_specialized]
            special = [v for v in vehicles if v.agri_specialized]
            rd = transferred_special_reading or TRANSFERRED_SPECIAL_READING
            if rd not in ('A', 'B'):
                raise ValueError(f"transferred_special_reading: {rd!r}, допустимо 'A', 'B'")
            if vehicles_transferred_to_use and rd == 'B':     # прочтение Б: переданная спецтехника вне пп. 1), уменьшение ст. 566 п. 2 применяется
                rest, special = rest + special, []
            t['Транспорт организации'] = round(org_tax(special, 2026, 'agri_legal', transferred_to_use=vehicles_transferred_to_use)
                                               + sum(legal_entity_agri_reduction(annual_tax(v, 2026), False, True) for v in rest), 2)
        else:
            # НК ст. 565 п. 1, 4, 8 (sources/nk/st_0565.txt:9-24, 79, 86-88): ставка и надбавка по каждому средству
            t['Транспорт организации'] = round(sum(annual_tax(v, 2026) for v in vehicles), 2)
    if agri_producer and row.type in IP_TYPES:
        raise ValueError('НК ст. 593 п. 1 ч. 2: уменьшение на 70% только для юридических лиц')
    share = FARM_NONPRODUCTION_SHARE if farm_nonproduction_share is None else farm_nonproduction_share
    if not 0.0 <= share <= 1.0:
        raise ValueError(farm_nonproduction_share)
    if row.property_book_value > 0 or property_values_13 is not None:
        # А2-33, НК ст. 592 п. 2: 0,5% для ИП (пп. 1)) и юрлиц на упрощённой декларации (пп. 2)); КФХ в форме ИП (допущение), ТОО на упрощёнке: 0,5%; прочие 1,5%
        kinds = {'ip'} if row.type in IP_TYPES else ({'simplified_declaration_legal'} if row.type == 'too_simplified' else set())
        if social_entrepreneur:
            kinds = kinds | {'social_entrepreneur'}      # НК ст. 592 п. 2: субъекты социального предпринимательства 0,5%
        # НК ст. 591 п. 3 (sources/nk/st_0591.txt:5): среднегодовая балансовая стоимость = 1/13 суммы на 1 число месяцев и 1 января следующего года
        base = row.property_book_value if property_values_13 is None else prop_legal.average_annual_value(list(property_values_13))
        if row.type == 'farm':
            # А2-56, НК ст. 588 п. 3 пп. 1), ст. 731 п. 1 пп. 3): ИП на режиме для КФХ не плательщики по объектам, используемым в производстве, хранении и переработке
            # сельхозпродукции; допущение: всё имущество производственное (доля непроизводственного FARM_NONPRODUCTION_SHARE, по умолчанию 0)
            base = base * share
        if base > 0:
            # НК ст. 593 п. 1 ч. 2 (sources/nk/st_0593.txt:3): юрлица-сельхозпроизводители уменьшают налог на 70%
            t['Имущество организации'] = prop_legal.annual_tax(base, prop_legal.rate(kinds), agri_producer_reduction=agri_producer)
    if row.payments_to_nonresidents > 0 and nonres_kz_source:
        t['КПН у источника (нерезиденты)'] = tax_at_source('other', row.payments_to_nonresidents)
    if row.eaeu_import_purchases > 0:
        # Ж3-3, НК ст. 512 пп. 2): НДС при импорте из ЕАЭС платят и плательщики НДС (импортёры); у плательщика уплаченный налог попадает в зачёт (nk/analysis/nagruzka.py: зачёт 16% закупок,
        # куда входит импорт ЕАЭС), поэтому здесь он начисляется всем, а не только неплательщикам
        t['НДС импорт ЕАЭС'] = row.eaeu_import_purchases * RATE_STD
    return t


def run2(out=ROOT / 'data/results'):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    h = households(); s = subjects()
    lp = lonely_pensioner_hh_ids(h)
    hb = pd.DataFrame([run1.person_burden(r) for r in h.itertuples()]).fillna(0.0)
    hh = pd.concat([h.reset_index(drop=True), hb], axis=1)
    sb = pd.DataFrame([run1.subject_burden(r) for r in s.itertuples()]).fillna(0.0)
    ss = pd.concat([s.reset_index(drop=True), sb.drop(columns=['turnover'])], axis=1)
    h2 = pd.DataFrame([hh_wave2(r, r.hh_id in lp) for r in h.itertuples()]).fillna(0.0)
    s2 = pd.DataFrame([subj_wave2(r) for r in s.itertuples()]).fillna(0.0)
    hh['w1_total'] = hh.total
    hh['w2_total'] = h2.sum(axis=1) if len(h2.columns) else 0.0
    hh['total_all'] = hh.w1_total + hh.w2_total
    hh['rate_all'] = np.where(hh.gross_year > 0, hh.total_all / hh.gross_year.where(hh.gross_year > 0, 1), 0.0)
    for c in h2.columns:
        hh[f'w2:{c}'] = h2[c]
    ss['w1_total'] = ss.total
    ss['w2_total'] = s2.sum(axis=1) if len(s2.columns) else 0.0
    ss['total_all'] = ss.w1_total + ss.w2_total
    ss['rate_all'] = np.where(ss.turnover > 0, ss.total_all / ss.turnover.where(ss.turnover > 0, 1), 0.0)
    for c in s2.columns:
        ss[f'w2:{c}'] = s2[c]
    hh.to_csv(out / 'households_burden_all.csv', index=False)
    ss.to_csv(out / 'subjects_burden_all.csv', index=False)
    sh = hh[hh.gross_year > 0].groupby('status').agg(n=('rate_all', 'size'), gross=('gross_year', 'sum'), w1=('w1_total', 'sum'), w2=('w2_total', 'sum'), rate_all_median=('rate_all', 'median'))
    sh['rate_all_weighted'] = (sh.w1 + sh.w2) / sh.gross
    sh['w2_share_of_total'] = sh.w2 / (sh.w1 + sh.w2)
    sj = ss.groupby('type').agg(n=('rate_all', 'size'), turnover=('turnover', 'sum'), w1=('w1_total', 'sum'), w2=('w2_total', 'sum'), rate_all_median=('rate_all', 'median'))
    sj['rate_all_weighted'] = (sj.w1 + sj.w2) / sj.turnover
    sj['w2_share_of_total'] = sj.w2 / (sj.w1 + sj.w2)
    sh.to_csv(out / 'summary_households_all.csv'); sj.to_csv(out / 'summary_subjects_all.csv')
    return hh, ss, sh, sj


if __name__ == '__main__':
    hh, ss, sh, sj = run2()
    pd.set_option('display.width', 200)
    print(sh.round(4)); print(sj.round(4))
