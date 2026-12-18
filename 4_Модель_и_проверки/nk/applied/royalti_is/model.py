"""12.15 (подраздел 9.8): нагрузка в РК на выплату роялти за интеллектуальную собственность по схемам получателя и покупателя.

Единица: выплата A тенге (по умолчанию 1 000 000) по договору без НДС. Налог считают функции ядра:
  nk.nonres.rates.tax_at_source, category_of_679 (НК ст. 679 п. 1, ст. 682 п. 1-2, развилка Р3.9-К682: меньшая из ставок договора и Кодекса);
  nk.nonres.withholding.royalty_base (НК ст. 683 п. 5); nk.nonres.exemptions.not_taxed_681 (НК ст. 681 пп. 5), 13));
  nk.nonres.treaty_agent.article706_conditions (НК ст. 706 п. 1 пп. 1)-4));
  nk.nds.turnover.place_of_service_in_kz, nonresident_purchase_turnover (НК ст. 459 п. 2 пп. 4), 5), ст. 454 п. 1, 3);
  nk.nds.payment.vat_for_nonresident (НК ст. 502 п. 4); nk.nds.credit.nonresident_services_credit (НК ст. 480 п. 7 пп. 2));
  nk.ecom.foreign_vat.kz_buyer, vat_amount (НК ст. 826 п. 2, ст. 827 п. 1); nk.kpn.deduct_interest.related_nonresident_services_deduction (НК ст. 264 п. 1);
  nk.kpn.core.RATES['other'] (НК ст. 357 п. 2 пп. 5): 20%).
Чего нет в ядре (считается здесь, со ссылкой на норму):
  ставки прежнего кодекса (НК 2017 ст. 646 п. 1 пп. 1), 5): 20% и 15%; ст. 1 п. 1 пп. 52): роялти «морских судов, арендуемых по договорам
  бербоут-чартера или димайз-чартера, и воздушных судов, арендуемых по договорам димайз-чартера»), sources/nk2017/nk2017_na_2025-12-26_rus.txt строки 140-143, 15413-15417;
  КПН резидента-правообладателя с прибыли от роялти (НК ст. 357 п. 2 пп. 5)), доля прибыли: допущение 15-1.
Нагрузка в РК (total) = налог у источника + НДС, не принятый в зачёт + КПН покупателя с невычитаемой части (20%) + КПН резидента-правообладателя.
Налог получателя-нерезидента в стране его резидентства не считается (вне РК).
Переключатели неоднозначных норм:
  crew_reading (Н4.15-1): судно с экипажем по ст. 7 п. 1 пп. 7) роялти 15% ('A') или доход от международной перевозки 5% ('B', ст. 682 п. 1 пп. 4)):
    п. 1 ст. 682 не даёт старшинства между пп. 4) и пп. 5);
  alienation_vat (Н4.15-2, Р4.10-1): полное отчуждение исключительных прав для НДС: 'B' (по умолчанию) не «передача прав на использование»,
    место реализации по ст. 459 п. 2 пп. 5) (у поставщика, вне РК), НДС нет; 'A' то же, что лицензия (пп. 4)), НДС за нерезидента 16%;
  support_kind (Н4.15-2): сопровождение, выделенное в договоре (ст. 683 п. 5), оказано за рубежом: 'plain' (по умолчанию) не из ст. 679 п. 1 пп. 3),
    освобождено ст. 681 пп. 5); 'pp3' отнесено к услугам по обработке информации или инжиниринговым (ст. 679 п. 1 пп. 3), ст. 8 пп. 1), 3)): 20%;
  ip_as_individual_826 (Н4.15-3): ИП не плательщик НДС, покупающий услугу иностранной компании через интернет-площадку, «физическое лицо» ст. 826 п. 2
    (True: НДС 16% в цене, зачёта нет) или нет (False, по умолчанию: НДС нет ни по ст. 826, ни по ст. 454 п. 1)."""
from dataclasses import dataclass, replace

from nk.nonres.rates import tax_at_source, category_of_679
from nk.nonres.withholding import royalty_base
from nk.nonres.exemptions import not_taxed_681
from nk.nonres.treaty_agent import article706_conditions
from nk.nds.turnover import place_of_service_in_kz, nonresident_purchase_turnover
from nk.nds.payment import vat_for_nonresident
from nk.nds.credit import nonresident_services_credit
from nk.nds.core import vat_rate
from nk.ecom.foreign_vat import kz_buyer, vat_amount
from nk.kpn.deduct_interest import related_nonresident_services_deduction
from nk.kpn.core import RATES

KPN = RATES['other']                 # НК ст. 357 п. 2 пп. 5): 20%
OLD_RATE_OTHER = 0.20                # НК 2017 ст. 646 п. 1 пп. 1) (sources/nk2017/nk2017_na_2025-12-26_rus.txt:15413)
OLD_RATE_ROYALTY = 0.15              # НК 2017 ст. 646 п. 1 пп. 5) (там же, строка 15417)
OLD_RATE_CARRIAGE = 0.05             # НК 2017 ст. 646 п. 1 пп. 4) (там же, строка 15416)


@dataclass(frozen=True)
class Params:
    amount: float = 1_000_000.0          # выплата, тг без НДС
    treaty_rate: float = 0.10            # ст. 12 п. 2 конвенций РК с Великобританией, Нидерландами, Германией, США, Россией (docs/v4/royalti_is/istochniki.csv)
    licensor_margin: float = 0.5         # допущение 15-1: доля прибыли в роялти у резидента-правообладателя (0,2-1,0)
    support_share: float = 0.3           # допущение 15-2: доля сопровождения и техподдержки в пакете ПО (0,1-0,5)
    payer_taxable_before_264: float = 10_000_000.0   # допущение 15-3: налогооблагаемый доход плательщика до вычета по ст. 264 (5-100 млн)
    crew_reading: str = 'A'
    alienation_vat: str = 'B'
    support_kind: str = 'plain'
    ip_as_individual_826: bool = False
    year: int = 2026


def _row(name, p, wht, vat_charged=0.0, vat_credit=0.0, deductible=None, licensor_kpn=0.0, note=''):
    a = p.amount
    deductible = a if deductible is None else deductible
    nondeductible = max(a - deductible, 0.0)
    vat_cost = max(vat_charged - vat_credit, 0.0)
    kpn_extra = KPN * nondeductible
    total = wht + vat_cost + kpn_extra + licensor_kpn
    return {'схема': name, 'выплата': a, 'налог_у_источника': wht, 'НДС_начислен': vat_charged, 'НДС_в_зачёт': vat_credit,
            'НДС_затрата': vat_cost, 'невычитаемая_часть': nondeductible, 'КПН_покупателя_сверх': kpn_extra,
            'КПН_правообладателя_РК': licensor_kpn, 'нагрузка_РК': total, 'доля_выплаты': total / a if a else 0.0, 'пояснение': note}


def _reverse_vat(base: float, buyer_vat_payer: bool, kind: str = 'ip_rights', year: int = 2026) -> tuple:
    """НДС за нерезидента: место реализации (НК ст. 459 п. 2 пп. 4): «передача прав на использование объектов интеллектуальной собственности;
    по техническому обслуживанию и обновлению программного обеспечения» по месту деятельности покупателя), оборот (ст. 454 п. 1: только у
    плательщика НДС), налог (ст. 502 п. 4), зачёт (ст. 480 п. 7 пп. 2): не более уплаченного; уплачен полностью)."""
    place = place_of_service_in_kz(kind, buyer_in_kz=True)
    turnover = nonresident_purchase_turnover(base, place_in_kz=place, buyer_vat_payer=buyer_vat_payer, year=year)
    vat = vat_for_nonresident(turnover)
    credit = nonresident_services_credit(vat, vat) if buyer_vat_payer else 0.0
    return vat, credit


def wht_royalty(a: float, haven: bool = False, treaty: float | None = None) -> float:
    """НК ст. 679 п. 1 пп. 15) (роялти), ст. 682 п. 1 пп. 5) 15%, п. 2 льготное государство 20%, договор (п. 1 последняя часть, ст. 706)."""
    return tax_at_source(category_of_679(15), a, haven=haven, treaty_rate=treaty)


def scheme(name: str, p: Params = Params()) -> dict:
    a = p.amount
    vat_r = vat_rate('std', p.year)                      # НК ст. 503 п. 1: 16%
    treaty_ok = article706_conditions(treaty_ratified=True, residency_doc_on_time=True, residency_doc_valid=True,
                                      income_linked_to_pe=False, final_recipient=True, income_kind='royalty')
    if name == 'rezident':
        # резидент-правообладатель на общем режиме, плательщик НДС: счёт-фактура с НДС 16%, зачёт у покупателя (ст. 480 п. 1); у источника нет
        return _row(name, p, 0.0, a * vat_r, a * vat_r, licensor_kpn=KPN * p.licensor_margin * a,
                    note='резидент: НДС 16% в зачёт, КПН 20% с прибыли правообладателя (допущение 15-1)')
    if name in ('nerezident', 'dogovor', 'dogovor_bez_sertifikata', 'lgotnoe', 'lgotnoe_vzaimosv', 'lgotnoe_dogovor_vzaimosv'):
        haven = name.startswith('lgotnoe')
        treaty = p.treaty_rate if name in ('dogovor', 'lgotnoe_dogovor_vzaimosv') and treaty_ok else None
        wht = wht_royalty(a, haven=haven, treaty=treaty)
        vat, credit = _reverse_vat(a, True, year=p.year)
        ded = a
        if name in ('lgotnoe_vzaimosv', 'lgotnoe_dogovor_vzaimosv'):
            ded = related_nonresident_services_deduction(a, p.payer_taxable_before_264, related=True, preferential_state=True)
        notes = {'nerezident': 'нерезидент без договора: 15% (ст. 682 п. 1 пп. 5))',
                 'dogovor': 'договор, условия ст. 706 п. 1 выполнены: ставка договора',
                 'dogovor_bez_sertifikata': 'договор есть, документа о резидентстве нет: 15% до возврата (ст. 706 п. 4, ст. 699)',
                 'lgotnoe': 'льготное государство, сторона не взаимосвязана: 20% (ст. 682 п. 2)',
                 'lgotnoe_vzaimosv': 'льготное государство, взаимосвязанная сторона: 20% и вычет не более 3% (ст. 264 п. 1)',
                 'lgotnoe_dogovor_vzaimosv': 'территория из перечня в государстве с договором (штат Вайоминг): ставка договора, предел ст. 264 остаётся'}
        return _row(name, p, wht, vat, credit, deductible=ded, note=notes[name])
    if name == 'astana_hub':
        # ст. 681 пп. 13): роялти от участника «Астана Хаб» для приоритетной деятельности ИКТ; НДС: ст. 454 п. 3 пп. 3)
        free = not_taxed_681('13', payer_astana_hub=True, payee_legal_entity=True, payee_haven=False, for_priority_ict=True, year=p.year)
        wht = 0.0 if free else wht_royalty(a)
        turnover = nonresident_purchase_turnover(a, exempt_legal_art17=True, year=p.year)
        return _row(name, p, wht, vat_for_nonresident(turnover), vat_for_nonresident(turnover), note='участник «Астана Хаб»: ст. 681 пп. 13), ст. 454 п. 3 пп. 3)')
    if name == 'pokupatel_ne_nds_nerezident':
        wht = wht_royalty(a)
        vat, credit = _reverse_vat(a, False, year=p.year)          # ст. 454 п. 1: оборота нет
        return _row(name, p, wht, vat, credit, note='покупатель не плательщик НДС, лицензиар нерезидент: НДС нет')
    if name == 'pokupatel_ne_nds_rezident':
        return _row(name, p, 0.0, a * vat_r, 0.0, licensor_kpn=KPN * p.licensor_margin * a,
                    note='покупатель не плательщик НДС, лицензиар резидент-плательщик НДС: 16% затрата')
    if name == 'ip_ne_nds_ploshchadka':
        # ИП не плательщик НДС покупает подписку у иностранной компании через интернет-площадку (ст. 8 пп. 10)); агент по ст. 683 п. 7 пп. 1)
        wht = wht_royalty(a)
        vat = vat_amount(a, p.year) if kz_buyer(residence_kz=True, buyer_individual=p.ip_as_individual_826) else 0.0
        return _row(name, p, wht, vat, 0.0, note='ИП, услуга в электронной форме: НДС ст. 826 только если ИП «физическое лицо»')
    if name == 'fizlico_ploshchadka':
        # физлицо (не ИП) покупает подписку: НДС по ст. 826-827; налогового агента нет (ст. 683 п. 7 физлицо агентом не называет)
        vat = vat_amount(a, p.year) if kz_buyer(residence_kz=True) else 0.0
        return _row(name, p, 0.0, vat, 0.0, note='физлицо: НДС 16% по ст. 827 п. 1, у источника нет (агента нет)')
    if name in ('paket_po_slitno', 'paket_po_razdelno'):
        sep = name == 'paket_po_razdelno'
        lic, sup = a * (1 - p.support_share), a * p.support_share
        base = royalty_base(lic, sup, separated_in_contract=sep)            # ст. 683 п. 5
        wht = wht_royalty(base)
        if sep:
            sup_free = not_taxed_681('5', work_abroad=True, is_679_p1_pp3=(p.support_kind == 'pp3'))
            wht += 0.0 if sup_free else tax_at_source(category_of_679(3), sup)
        vat, credit = _reverse_vat(a, True, year=p.year)                    # лицензия и сопровождение ПО: ст. 459 п. 2 пп. 4)
        return _row(name, p, wht, vat, credit, note=f'пакет ПО, сопровождение {p.support_share:.0%}, ' + ('раздельно' if sep else 'слитно'))
    if name == 'konsult_za_rubezhom':
        wht = tax_at_source(category_of_679(3), a)                         # ст. 679 п. 1 пп. 3): 20%
        vat, credit = _reverse_vat(a, True, kind='consulting', year=p.year)
        return _row(name, p, wht, vat, credit, note='консультационные услуги за рубежом: 20%')
    if name == 'usluga_za_rubezhom':
        free = not_taxed_681('5', work_abroad=True)
        wht = 0.0 if free else tax_at_source(category_of_679(2), a)
        vat, credit = _reverse_vat(a, True, kind='software_support', year=p.year)
        return _row(name, p, wht, vat, credit, note='техподдержка ПО за рубежом, не из ст. 679 п. 1 пп. 3): освобождена ст. 681 пп. 5)')
    if name == 'polnoe_otchuzhdenie':
        # ст. 7 п. 2: не роялти; доход нерезидента от продажи ПО из-за рубежа в ст. 679 п. 1 не назван (пп. 7) только имущество в РК с госрегистрацией)
        if p.alienation_vat == 'A':
            vat, credit = _reverse_vat(a, True, year=p.year)
        else:
            place = place_of_service_in_kz('other', seller_in_kz=False)     # ст. 459 п. 2 пп. 5)
            vat = vat_for_nonresident(nonresident_purchase_turnover(a, place_in_kz=place, year=p.year)); credit = vat
        return _row(name, p, 0.0, vat, credit, note='полное отчуждение исключительных прав на ПО: не роялти (ст. 7 п. 2)')
    if name in ('sudno_bez_ekipazha', 'sudno_s_ekipazhem', 'sudno_bez_ekipazha_2017', 'sudno_s_ekipazhem_2017'):
        return vessel(name, p)
    raise ValueError(name)


def vessel(name: str, p: Params = Params()) -> dict:
    """Н4.15-1. Аренда судна (воздушного или морского), используемого в РК, у нерезидента без постоянного учреждения.
    НК 2025 ст. 7 п. 1 пп. 7): роялти, «за исключением судов, арендуемых без экипажа»: без экипажа это аренда имущества в РК (ст. 679 п. 1 пп. 16),
    ставка ст. 682 п. 1 пп. 1) 20%); с экипажем роялти 15% (пп. 5)) или, по crew_reading 'B', международная перевозка 5% (пп. 4)).
    НК 2017 ст. 1 п. 1 пп. 52): роялти именно бербоут- и димайз-чартер (без экипажа) 15%; с экипажем услуга в РК 20% (ст. 646 п. 1 пп. 1)) или перевозка 5%."""
    a = p.amount
    if p.crew_reading not in ('A', 'B'):
        raise ValueError(p.crew_reading)
    if name == 'sudno_bez_ekipazha':
        wht = tax_at_source(category_of_679(16), a)
    elif name == 'sudno_s_ekipazhem':
        wht = tax_at_source(category_of_679(15 if p.crew_reading == 'A' else 20), a)
    elif name == 'sudno_bez_ekipazha_2017':
        wht = OLD_RATE_ROYALTY * a
    else:
        wht = (OLD_RATE_OTHER if p.crew_reading == 'A' else OLD_RATE_CARRIAGE) * a
    return _row(name, p, wht, note=f'судно, crew_reading={p.crew_reading}; НДС не считается (транспортные средства, ст. 459 п. 2 пп. 4))')


SCHEMES = ('rezident', 'nerezident', 'dogovor', 'dogovor_bez_sertifikata', 'lgotnoe', 'lgotnoe_vzaimosv', 'lgotnoe_dogovor_vzaimosv', 'astana_hub',
           'pokupatel_ne_nds_nerezident', 'pokupatel_ne_nds_rezident', 'ip_ne_nds_ploshchadka', 'fizlico_ploshchadka',
           'paket_po_slitno', 'paket_po_razdelno', 'usluga_za_rubezhom', 'konsult_za_rubezhom', 'polnoe_otchuzhdenie',
           'sudno_bez_ekipazha', 'sudno_s_ekipazhem', 'sudno_bez_ekipazha_2017', 'sudno_s_ekipazhem_2017')


def run_all(p: Params = Params()) -> list:
    return [scheme(s, p) for s in SCHEMES]


def variants(p: Params = Params()) -> list:
    """Строки переключателей и границ допущений."""
    out = []
    for field, vals, names in (('crew_reading', ('A', 'B'), ('sudno_s_ekipazhem', 'sudno_s_ekipazhem_2017')),
                               ('alienation_vat', ('A', 'B'), ('polnoe_otchuzhdenie',)),
                               ('support_kind', ('plain', 'pp3'), ('paket_po_razdelno',)),
                               ('ip_as_individual_826', (True, False), ('ip_ne_nds_ploshchadka',)),
                               ('licensor_margin', (0.2, 0.5, 0.75, 1.0), ('rezident',)),
                               ('support_share', (0.1, 0.3, 0.5), ('paket_po_slitno', 'paket_po_razdelno')),
                               ('payer_taxable_before_264', (5_000_000.0, 10_000_000.0, 100_000_000.0), ('lgotnoe_vzaimosv',))):
        for v in vals:
            q = replace(p, **{field: v})
            for n in names:
                r = scheme(n, q)
                r = {'переключатель': field, 'значение': v, **r}
                out.append(r)
    return out
