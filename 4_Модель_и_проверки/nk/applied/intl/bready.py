"""12.T4 B-READY (Всемирный банк), тема «Налогообложение»: структура баллов по Methodology Handbook (второе издание,
декабрь 2025, гл. 8, табл. 34-37; docs/v4/intl/bready/struktura.csv) и правовая часть возврата НДС (1.2.4 и 3.1.5) по ядру.
Баллы и ответы анкеты Казахстана не воспроизводятся: ответы экспертов в облаке не получены."""
from nk.applied.intl import tadat

# Структура баллов по Methodology Handbook B-READY, Final Second Edition (декабрь 2025), гл. 8, табл. 34-37
# (vendor/v4/НЕ_ДЛЯ_ОПУБЛИКОВАНИЯ_bready_handbook_ed2_gl8_taxation.txt; второе издание сопровождает выпуск B-READY 2025).
# (код, название, баллы FFP, баллы SBP); FFP: гибкость фирмы, SBP: общественная выгода; n/a записано как 0.
PILLAR_I = [('1.1.1', 'Clarity of Tax Regulations', 2, 2), ('1.1.2', 'Transparency of Changes in Tax Regulations', 2, 2),
            ('1.2.1', 'Simplified Tax Record Keeping and Reporting', 1, 1), ('1.2.2', 'General Tax Registration', 1, 1),
            ('1.2.3', 'VAT Registration', 1, 1), ('1.2.4', 'VAT Refund', 1, 1),
            ('1.3.1', 'Existence of Environmental Fiscal Instruments', 0, 1),
            ('1.3.2', 'Supplementary Environmental Fiscal Measures', 1, 2),
            ('1.3.3', 'Transparency of Changes in Environmental Fiscal Instruments', 2, 2)]
PILLAR_II = [('2.1.1', 'Online Service Taxpayer Portal', 1, 1), ('2.1.2', 'Electronic Filing of Taxes', 1, 1),
             ('2.1.3', 'Pre-Filled Tax Declarations', 1, 1), ('2.1.4', 'Electronic Payment of Taxes', 1, 1),
             ('2.2.1', 'Tax Registration', 1, 1), ('2.2.2', 'Unified TIN', 1, 1), ('2.2.3', 'Tax Deregistration', 1, 1),
             ('2.2.4', 'Analysis and Publication of Sex-Disaggregated Data', 1, 1),
             ('2.3.1', 'Annual Performance and Gender Diversity in the Tax Administration', 1, 2),
             ('2.3.2', 'Public Accountability', 1, 1), ('2.4.1', 'Tax Audits', 2, 2), ('2.4.2', 'Dispute of Tax Audit Results', 2, 2)]
# столп III: 7 индикаторов, баллы 0-100 только по гибкости фирмы (табл. 37)
PILLAR_III = [('3.1.1', 'Time to File and Pay Taxes', 10), ('3.1.2', 'Use of Electronic Systems to File and Pay Taxes', 10),
              ('3.1.3', 'Duration of a Generic Tax Audit', 10), ('3.1.4', 'Duration of a Tax Dispute', 10),
              ('3.1.5', 'Use of a VAT Refund', 10), ('3.2.1', 'ETR for Profit Taxes', 40),
              ('3.2.2', 'ETR for Employment Taxes and Social Contributions', 10)]
N_INDICATORS = {'I': 13, 'II': 15, 'III': 7}  # число индикаторов (подкатегории 1.1.1 и др. содержат по 1-2)

# Предварительная схема семинара май 2023 (слайды 7, 10, 13): только история, не применять
SLIDES_2023_PILLAR_I = [('1.1.1', 2, 2), ('1.1.2', 2, 2), ('1.1.3', 2, 2), ('1.1.4', 2, 2), ('1.2.1', 0, 2), ('1.2.2', 1, 1), ('1.2.3', 1, 1)]
SLIDES_2023_PILLAR_II = [('2.1.1', 8, 8), ('2.1.2', 1, 1), ('2.1.3', 4, 4), ('2.1.4', 2, 2), ('2.2.1', 2, 2), ('2.2.2', 2, 3),
                         ('2.3.1', 2, 2), ('2.3.2', 1, 1), ('2.3.3', 1, 1), ('2.4.1', 0, 1), ('2.4.2', 1, 1), ('2.4.3', 1, 1)]

# Опубликованные числа по Казахстану, вторичные источники (docs/v4/istochniki.csv)
KZ_BREADY_2025 = {'overall': 69.2, 'taxation': 55.2, 'taxation_place_unofficial': 48, 'economies': 101}
KZ_DB2020 = {'paying_taxes_rank': 64, 'score': 78.2, 'ttcr_pct_profit': 28.4, 'hours': 186, 'payments': 10,
             'postfiling_index': 48.9, 'data_year': 2018}


def total_points(rows, kind):
    i = 2 if kind == 'FFP' else 3
    return sum(r[i] for r in rows) if len(rows[0]) == 4 else sum(r[i - 1] for r in rows)


def rescaled(points: float, total: float) -> float:
    return round(100 * points / total, 1)


def vat_refund_legal_days() -> dict:
    """Показатель 3.1.5 (по закону): календарные дни от требования до срока возврата превышения НДС
    (НК ст. 127 п. 4: 15 рабочих дней; ст. 128 п. 5: срок после тематической проверки). Праздники учтены (tadat.legal_days_from_claim, В4-7).
    Подкатегория 1.2.4 сроков не содержит: она про наличие и ограничения возврата (ст. 125 п. 2-3)."""
    return {k: tadat.legal_days_from_claim(k) for k in ('simplified', 'thematic')}


def vat_refund_components_nk2025() -> dict:
    """1.2.4 по НК ст. 125: Q37 механизм возврата есть (п. 2); Q38 ограничения есть (п. 2: три круга плательщиков, п. 3: три запрета),
    поэтому компонента ii баллов не получает. Баллы FFP/SBP по Annex A Handbook: 0,5 + 0,5 из 1 + 1."""
    available, restricted = True, True
    ffp = 0.5 * available + 0.5 * (not restricted)
    return {'available': available, 'restricted': restricted, 'ffp': ffp, 'sbp': ffp, 'of': 1.0}
