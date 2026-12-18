"""НДС: плательщики, объекты и состав облагаемого оборота (НК ст. 447-451)."""
from nk.nds.core import reg_threshold
from nk.core.tri import UNKNOWN, or3


def is_vat_payer(registered: bool = False, importer: bool = False, foreign_conditional: bool = False) -> bool:
    """НК ст. 447 п. 1, 3: плательщики НДС: лица, состоящие на учёте по НДС (постановка по ст. 99-101), и лица, импортирующие товары; иностранные компании с условной постановкой."""
    return registered or importer or foreign_conditional


def is_vat_payer_3vl(registered=UNKNOWN, importer=UNKNOWN, foreign_conditional=UNKNOWN):
    """НК ст. 447 п. 1, 3 (М-1): плательщик НДС, если состоит на учёте, или импортирует товары, или иностранная компания с условной постановкой.
    Каждый факт: True, False или UNKNOWN (не задан). Установленное «да» по любому основанию даёт True, даже если другие неизвестны;
    все три «нет» дают False; иначе UNKNOWN."""
    return or3(registered, importer, foreign_conditional)


MUST_REGISTER_SUBJECTS = ('other', 'state_institution', 'structural_unit_resident', 'private_practice', 'special_regime', 'individual',
                          'foreign_internet_company')


def must_register(cum_turnover: float, subject: str = 'other', trust_founder_vat_payer: bool = False) -> bool:
    """НК ст. 447 п. 2, ст. 99-101: постановка на учёт при обороте свыше порога (43 250 000 тг на 2026 год): nk/nds/core.py. Оборот нарастающим итогом с даты ст. 101 п. 2
    (не двенадцатимесячный); полная функция с кругом лиц: nk/admin/registration.py::vat_registration_required.
    subject: вид лица. 'other' (по умолчанию, прежнее поведение): обычный налогоплательщик. Ст. 99 п. 3 пп. 1)-5) (sources/nk/st_0099.txt, строки 8-12):
    «Постановке на регистрационный учет плательщика налога не подлежат» государственное учреждение ('state_institution'), структурное подразделение
    юрлица-резидента ('structural_unit_resident'), лицо, занимающееся частной практикой ('private_practice'), применяющий специальный налоговый режим
    ('special_regime'), физическое лицо ('individual'): False при любом обороте (перечень nk/admin/registration.py::VAT_NOT_REGISTERED_SUBJECTS).
    Ст. 99 п. 8 (строка 18): иностранная компания с интернет-площадкой ('foreign_internet_company') ставится только условно по ст. 102: по ст. 99-101 False.
    Иное значение subject: ValueError.
    trust_founder_vat_payer: лицо является доверительным управляющим, учредитель (выгодоприобретатель) которого плательщик налога: ст. 101 п. 1 «а также
    в случаях, предусмотренных настоящей статьей», п. 5 пп. 1) (sources/nk/st_0101.txt, строки 2, 10): заявление в явочном порядке при любом обороте: True.
    Пример: государственное учреждение с оборотом 43 250 001: False; доверительный управляющий без оборота при учредителе плательщике НДС: True."""
    from nk.admin.registration import VAT_NOT_REGISTERED_SUBJECTS
    if subject not in MUST_REGISTER_SUBJECTS:
        raise ValueError(f'subject={subject!r}: допустимы {MUST_REGISTER_SUBJECTS}')
    if subject in VAT_NOT_REGISTERED_SUBJECTS or subject == 'foreign_internet_company':
        return False
    if trust_founder_vat_payer:
        return True
    return cum_turnover > reg_threshold()


OBJECTS = ('taxable_turnover', 'taxable_import')           # ст. 448


def is_goods(asset_kind: str) -> bool:
    """НК ст. 449 п. 2: товары: основные средства, нематериальные и биологические активы, инвестиции в недвижимость и иное имущество, кроме работ, услуг, денег (включая авансы) и цифровых активов."""
    return asset_kind not in ('works', 'services', 'money', 'advance', 'digital_asset')


def turnover_class(kind: str, place_in_kz: bool = True, exempt: bool = False, special_regime: bool = False, gambling: bool = False,
                   lottery: bool = False, goods_under_474: bool = False, nds_credited_on_purchase: bool = True,
                   reorganized_into_payers: bool = False, reorganization_form: str = 'merger', leasing_exempt_condition_213_failed: bool = False,
                   reading_102: str = 'B', vat_payer: bool = True, for_consideration: bool = True, in_customs_value: bool = False,
                   exempt_legal_art17: bool = False, in_taxable_import: bool = False, nonresident_branch_turnover: bool = False,
                   vat_included_by_foreign_company: bool = False, year: int = 2026, owned_before_liquidation_report: bool = True) -> str:
    """НК ст. 449-450: облагаемый оборот: реализация плательщиком (кроме необлагаемого), приобретение работ и услуг у нерезидента (ст. 454), остатки товаров при снятии с учёта.
    Необлагаемый оборот ст. 450: освобождённый, место реализации вне РК (ст. 459), остатки товаров по ст. 474, игорный бизнес, спецрежим, лотереи. kind: 'sale', 'nonresident_purchase', 'remaining_goods'.
    НК ст. 449 п. 1 пп. 3): остатки товаров облагаются, только если НДС по ним был отнесён в зачёт (nds_credited_on_purchase);
    последняя часть п. 1: не применяется при снятии с учёта в связи с реорганизацией, если все новые лица плательщики
    (reorganized_into_payers) и только при слиянии или присоединении (reorganization_form: 'merger', 'accession';
    при разделении и выделении остатки облагаются). Пп. 1) ч. 2: при несоблюдении ст. 213 освобождённый оборот по передаче в финансовый лизинг
    облагается с даты оборота (leasing_exempt_condition_213_failed).
    Развилка Р3.9-102 (В4-58 п. 8): «Положение настоящего пункта не применяется» при снятии с учёта в связи с реорганизацией. reading_102='B' (по умолчанию, прежнее
    поведение): исключение снимает только правило пп. 3) об остатках товаров. reading_102='A': по буквам исключение относится ко всему п. 1, при таком снятии с учёта
    (reorganized_into_payers и слияние или присоединение) ни один вид оборота п. 1 облагаемым не признаётся.
    reorganization_form вне ('merger', 'accession', 'division', 'separation'): ValueError.
    vat_payer (по умолчанию True): лицо плательщик НДС. Ст. 449 п. 1 пп. 1), 2) (sources/nk/st_0449.txt, строки 3, 5): облагаемый оборот совершается
    «плательщиком налога на добавленную стоимость»; False: 'non_taxable' для 'sale' и 'nonresident_purchase'. Для 'nonresident_purchase' это признак
    buyer_vat_payer: относится ли он к импортёру без регистрации (ст. 447 п. 1 пп. 2)), развилка Р3.9-К454, решает вызывающий.
    kind='nonresident_purchase': по nk/nds/turnover.py::nonresident_purchase_turnover (ст. 454 п. 1, 3, sources/nk/st_0454.txt, строки 2-12): оборота нет,
    если место реализации не РК (place_in_kz=False), работы, услуги безвозмездны (for_consideration=False), освобождены по ст. 474 (exempt, п. 3 пп. 1)),
    включены в таможенную стоимость (in_customs_value, пп. 2)), приобретены участником по ст. 17 для приоритетной деятельности ИКТ
    (exempt_legal_art17, пп. 3), до 01.01.2029 по year), включены в облагаемый импорт из ЕАЭС (in_taxable_import, пп. 4)), являются оборотом
    структурного подразделения нерезидента (nonresident_branch_turnover, пп. 5)), НДС включён иностранной компанией (vat_included_by_foreign_company, пп. 6)).
    owned_before_liquidation_report (по умолчанию True): для 'remaining_goods' товар принадлежит плательщику на дату, предшествующую дате представления
    ликвидационной отчётности (ст. 449 п. 1 пп. 3) ч. 3, строка 8); False: в остатки не входит, 'non_taxable'."""
    if reading_102 not in ('A', 'B'):
        raise ValueError(reading_102)
    if kind not in ('sale', 'nonresident_purchase', 'remaining_goods'):
        raise ValueError(kind)
    if reorganization_form not in ('merger', 'accession', 'division', 'separation'):
        raise ValueError(f"reorganization_form={reorganization_form!r}: допустимы ('merger', 'accession', 'division', 'separation')")
    if reading_102 == 'A' and reorganized_into_payers and reorganization_form in ('merger', 'accession'):
        return 'non_taxable'
    if kind == 'sale':
        if exempt and leasing_exempt_condition_213_failed:
            exempt = False
        if exempt or not place_in_kz or special_regime or gambling or lottery or not vat_payer:
            return 'non_taxable'
        return 'taxable'
    if kind == 'nonresident_purchase':
        from nk.nds.turnover import nonresident_purchase_turnover      # ст. 454 п. 1, 3
        v = nonresident_purchase_turnover(1.0, place_in_kz=place_in_kz, excluded_474=exempt, in_customs_value=in_customs_value,
                                          exempt_legal_art17=exempt_legal_art17, in_taxable_import=in_taxable_import,
                                          nonresident_branch_turnover=nonresident_branch_turnover,
                                          vat_included_by_foreign_company=vat_included_by_foreign_company, year=year,
                                          buyer_vat_payer=vat_payer, for_consideration=for_consideration)
        return 'taxable' if v > 0 else 'non_taxable'
    if kind == 'remaining_goods':
        if not owned_before_liquidation_report:                         # ст. 449 п. 1 пп. 3) ч. 3
            return 'non_taxable'
        if goods_under_474 or (reorganized_into_payers and reorganization_form in ('merger', 'accession')) or not nds_credited_on_purchase:
            return 'non_taxable'
        return 'taxable'
    raise ValueError(kind)


def taxable_import(goods_imported_to_eaeu: bool, exempt: bool = False, subject_to_customs_declaring: bool = True) -> bool:
    """НК ст. 451: облагаемый импорт: товары, ввозимые на территорию РК/ЕАЭС, кроме освобождённых от НДС,
    подлежащие декларированию в соответствии с таможенным законодательством (ввоз из государств ЕАЭС не декларируется, глава 52)."""
    return goods_imported_to_eaeu and not exempt and subject_to_customs_declaring



def taxable_import_3vl(goods_imported_to_eaeu=None, exempt=None, subject_to_customs_declaring=None):
    """НК ст. 451 (М-1 часть 33, исполнитель 5): True, False или UNKNOWN. Освобождение от НДС и обязанность таможенного декларирования не подставляются
    (taxable_import подставляет «не освобождён» и «подлежит декларированию»): None или UNKNOWN значит не задан; одно известное «нет» по условию даёт False."""
    from nk.core.tri import by_cases3
    tb = (True, False)
    return by_cases3(taxable_import, {'goods_imported_to_eaeu': tb, 'exempt': tb, 'subject_to_customs_declaring': tb},
                     goods_imported_to_eaeu=goods_imported_to_eaeu, exempt=exempt, subject_to_customs_declaring=subject_to_customs_declaring)


_TB = (True, False)


def turnover_class_3vl(kind=None, place_in_kz=None, exempt=None, special_regime=None, gambling=None, lottery=None, goods_under_474=None,
                       nds_credited_on_purchase=None, reorganized_into_payers=None, reorganization_form=None, leasing_exempt_condition_213_failed=None):
    """НК ст. 449-450 (М-1, Е4-16 п. 6, исполнитель 5): вид оборота 'taxable', 'non_taxable' или UNKNOWN. Факты, которые turnover_class подставляет по умолчанию
    (место реализации РК, не освобождён, не спецрежим, не игорный бизнес, не лотерея, не остатки по ст. 474, НДС по остаткам отнесён в зачёт, реорганизации нет,
    форма реорганизации «слияние», условие ст. 213 не нарушено), здесь не подставляются: None или UNKNOWN значит не задан. Исход известен, если все значения
    незаданных фактов дают один вид оборота (nk/core/tri.py::by_cases3); факты, не влияющие на исход для данного kind, на ответ не влияют. kind не задан: перебор трёх видов."""
    from nk.core.tri import UNKNOWN, by_cases3
    cases = {'kind': ('sale', 'nonresident_purchase', 'remaining_goods'), 'place_in_kz': _TB, 'exempt': _TB, 'special_regime': _TB, 'gambling': _TB,
             'lottery': _TB, 'goods_under_474': _TB, 'nds_credited_on_purchase': _TB, 'reorganized_into_payers': _TB,
             'reorganization_form': ('merger', 'accession', 'division', 'separation'), 'leasing_exempt_condition_213_failed': _TB}
    known = dict(kind=kind, place_in_kz=place_in_kz, exempt=exempt, special_regime=special_regime, gambling=gambling, lottery=lottery,
                 goods_under_474=goods_under_474, nds_credited_on_purchase=nds_credited_on_purchase, reorganized_into_payers=reorganized_into_payers,
                 reorganization_form=reorganization_form, leasing_exempt_condition_213_failed=leasing_exempt_condition_213_failed)
    return by_cases3(turnover_class, cases, **known)
