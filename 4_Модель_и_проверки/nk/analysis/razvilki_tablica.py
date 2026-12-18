"""В3-15: таблица «развилка -> функция с переключателем». Для каждой развилки (docs/razvilki.md, docs/v2/razvilki.md,
docs/v3/razvilki.md) берутся имена функций и модулей из её текста и сопоставляются с перечнем переключателей
(nk/analysis/razvilki_switch.py). Развилка без найденной функции с переключателем попадает в список «без переключателя»:
по ней причину надо записать вручную (data/results/v3_razvilki_bez_pereklyuchatelya.csv, столбец «причина»).
Результат: data/results/v3_razvilki_tablica.csv."""
import csv
import re
from pathlib import Path

from nk.analysis.razvilki_switch import switches, tested_both

ROOT = Path(__file__).resolve().parents[2]
FILES = ['docs/razvilki.md', 'docs/v2/razvilki.md', 'docs/v3/razvilki.md']
# Номер развилки: Р-12, Р2-4-11, Р2-4-2а, Р3.9-140, Р3.9-A36 (латинская A: серия таблицы A), Р3.9-К242 (кириллическая К: развилки из сверки ядра с нормой),
# Р2-А2-2 и Р2-Б2-2 (кириллические А, Б: по пунктам аудита второй волны). До правки (В4-63) бралась только латинская A, и шесть записей с буквами К, А, Б в таблицу
# не попадали; теперь перед числом допускается любая одна прописная буква, латинская или кириллическая.
RID = r'Р(?:\d(?:\.\d)?)?-[A-ZА-ЯЁ]?\d+(?:-\d+)?[а-я]?'
HEAD = re.compile(r'^(?:#+\s*|-\s*)(' + RID + r')(?![\w-])(.*)$')


def blocks():
    out = []
    for f in FILES:
        cur = None
        for line in (ROOT / f).read_text(encoding='utf-8').splitlines():
            m = HEAD.match(line)
            if m:
                cur = [m.group(1), f, line]
                out.append(cur)
            elif cur is not None and line.startswith('#'):
                cur = None
            elif cur is not None:
                cur[2] += '\n' + line
    return out


ONE_FUNCTION = {'Р3.5-17': 'leased_share', 'Р3.5-18': 'network_in_base',   # А3-104 п. 4
                'Р2-3-30': 'default_allocation_method',
                'Р3.9-К667': 'notary_real_estate_fee', 'Р3.9-К687': 'info_chain_deadlines'}   # I4: в тексте названы и вспомогательные функции модуля   # 11.40м-хвост, исполнитель 3: в тексте названы и другие модули примера
OTHER_PARAMS = {'so_deductible', 'coef_on_surcharge', 'literal', 'ip_base', 'min_object', 'rent_net', 'min_gap'}
GENERIC = {'mode', 'text', 'policy', 'reading', 'variant', 'boundary', 'literal'}


def all_params():
    """параметр -> [(модуль, функция)] по всему nk/ (для переключателей с любыми именами, названных в тексте развилки)"""
    import ast
    out = {}
    for f in sorted((ROOT / 'nk').rglob('*.py')):
        for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
            if isinstance(n, ast.FunctionDef) and not n.name.endswith('_3vl'):      # М-1: варианты с «неизвестно» не несут развилок
                for a in n.args.args + n.args.kwonlyargs:
                    out.setdefault(a.arg, []).append((str(f.relative_to(ROOT)), n.name))
    return out


def modules_named(text):
    """модули nk/, названные в тексте развилки: путь nk/a/b.py или точечное имя nk.a.b.func (берётся самый длинный существующий модуль)"""
    out = set(re.findall(r'nk/[\w/]+\.py', text))
    for d in re.findall(r'\bnk(?:\.\w+)+', text):
        parts = d.split('.')
        for k in range(len(parts), 1, -1):
            cand = '/'.join(parts[:k]) + '.py'
            if (ROOT / cand).exists():
                out.add(cand)
                break
    return {m for m in out if (ROOT / m).exists()}


def all_functions():
    import ast
    out = {}
    for f in sorted((ROOT / 'nk').rglob('*.py')):
        for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
            if isinstance(n, ast.FunctionDef):
                out.setdefault(n.name, []).append(str(f.relative_to(ROOT)))
    return out


def doc_index():
    """функции nk/, в докстроке которых назван номер развилки (Р-20, Р2-4-11): {номер: [(модуль, функция, [параметры])]}"""
    import ast
    out = {}
    for f in sorted((ROOT / 'nk').rglob('*.py')):
        for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
            if isinstance(n, ast.FunctionDef) and not n.name.endswith('_3vl'):      # М-1: вариант с «неизвестно» повторяет переключатель исходной функции, своей развилки не несёт
                d = ast.get_docstring(n) or ''
                params = [a.arg for a in n.args.args + n.args.kwonlyargs]
                for rid in sorted(set(re.findall(r'(?<![\w.-])(' + RID + r')(?![\w-])', d))):
                    out.setdefault(rid, []).append((str(f.relative_to(ROOT)), n.name, params))
    return out

# В3-15 (запуск 26, 07.12.2026): ручной разбор развилок, по которым автопривязка не нашла переключатель.
# 'sw': функция и параметр, которыми выбирается вариант; 'no': причина, почему переключателя нет.
MANUAL = {
    'Р-4': ('sw', [('nk/ipn/personal.py', 'total_income', 'rent_net'), ('nk/ipn/personal.py', 'taxable_self', 'rent_net'), ('nk/ipn/personal.py', 'ipn_due', 'rent_net')]),   # параметр rent_net теперь у четырёх функций (с _agent_included), редкий параметр (не более 3) больше не привязывается
    'Р-39': ('sw', [('nk/total.py', 'ip_general', 'contrib_loss'), ('nk/run.py', 'subject_burden', 'contrib_loss')]),   # I9, решение владельца 10.12.2026: было «без переключателя»
    'Р3.9-К166': ('no', 'nk/admin/audit_proc.py::barter_documents_ok закодирован только вариант А (ст. 166 п. 9: заём вещами вне ЕАЭС ValueError), вариант Б не закодирован; денежной разницы в расчётах модели нет'),
    'Р3.9-К529': ('no', 'nk/eaeu/vat_docs.py::commission_turnover вариант выбирает вызывающий признаком principal_nonresident_not_payer (по умолчанию False, вариант А ст. 529 п. 2); разница 9 500 000 тг оборота на примере записи'),
    'Р3.9-К682': ('sw', [('nk/nonres/rates.py', 'tax_at_source', 'treaty_reading')]),      # I11b: было «без переключателя» (вариант Б не закодирован)
    'Р3.9-140': ('sw', [('nk/nonres/individuals.py', 'individual_declaration_deadline', 'reading_140')]),
    'Р3.9-К454': ('no', 'nk/nds/turnover.py::nonresident_purchase_turnover (ст. 454 п. 1) берёт признак «приобретено плательщиком НДС» входом (buyer_vat_payer), относить ли к плательщикам импортёра без регистрации (ст. 447 п. 1 пп. 2)), решает вызывающий; разница вариантов 160 000 тг на 1 000 000 тг услуг на условном примере записи'),
    'Р3.9-К126': ('sw', [('nk/admin/vat_refund.py', 'refundable_excess', 'reading_k126')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-188': ('sw', [('nk/transition.py', 'real_estate_gain_taxable', 'reading_188')]),
    'Р3.9-44': ('no', 'оснований снятия с регистрационного учёта по ст. 94 п. 4 в ядре нет (nk/admin/registration.py ведёт сроки регистрации, порог и реестр бездействующих); на суммы налогов не влияет'),
    'Р3.9-52': ('no', 'nk/admin/registration.py::is_dormant принимает число полных месяцев после последней отчётности (ст. 108 п. 1), счёт конца срока оставлен вызывающему; разница вариантов один день, денежной разницы нет'),
    'Р3.9-95': ('sw', [('nk/ipn/asset_declaration.py', 'deadline', 'reading')]),
    'Р3.9-156': ('sw', [('nk/subsoil/excess_profit.py', 'gross_income', 'gap_reading')]),
    'Р3.9-133': ('sw', [('nk/fees/plata_eco.py', 'declaration_deadline', 'boundary')]),
    'Р3.9-165': ('sw', [('nk/subsoil/ant.py', 'tax_base', 'reading_165')]),
    'Р3.9-5': ('no', 'в nk/ статус взаимосвязанных сторон (ст. 14 п. 1 пп. 7)) не вычисляется, налог считается без него'),
    'Р3.9-13': ('no', 'процедурная норма о правах налогового органа (ст. 43 п. 1 пп. 2)), в налоговых расчётах модели не участвует'),
    'Р3.9-141': ('sw', [('nk/nonres/treaty_refund.py', 'assistance_request_allowed', 'reading')]),
    'Р3.9-21': ('no', 'процедурная норма об обязанностях кастодианов (ст. 54 п. 4), в налоговых расчётах модели не участвует'),
    'Р3.9-53': ('sw', [('nk/kpn/payment.py', 'advance_after_declaration', 'correction_deadline_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-61': ('sw', [('nk/admin/audit_basis.py', 'complex_audit_allowed', 'reading_61')]),
    'Р3.9-A36': ('sw', [('nk/kpn/payment.py', 'advance_after_declaration', 'correction_deadline_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-A76': ('no', 'в ядре нет вида налоговой отчётности (первоначальная, очередная; ст. 114 п. 3 пп. 1)), nk/ считает налог, не вид декларации; денежной разницы нет'),
    'Р3.9-A34': ('no', 'в модели нет постановки на регистрационный учёт по видам деятельности (ст. 104 п. 1 пп. 7)), nk/ считает налог, не учёт; денежной разницы нет'),
    'Р3.9-A50': ('no', 'в модели нет ликвидации с промежуточным балансом и датой признания дохода по ст. 242 п. 1 пп. 2); денежной разницы в расчётах нет'),
    'Р3.9-1': ('no', 'nk/admin/vat_refund.py::late_refund_penalty (ст. 125 п. 10, ст. 5 п. 2 пп. 2) абз. 3) считает пени по списку дней от вызывающего, случай чистого зачёта не различает, вариант не выбирает'),
    'Р3.9-17': ('no', 'процедурная норма об уведомлениях акимов (ст. 52 п. 3), налог на транспорт считается ядром независимо от уведомления'),
    'Р3.9-25': ('no', 'nk/admin/trust.py::founder_trust_income и manager_trust_income (ст. 70 п. 1, ст. 71 п. 1): основания вознаграждения во входах нет, вариант функции не выбирают; вознаграждение в расчёт дохода учредителя не входит'),
    'Р3.9-41': ('sw', [('nk/admin/obligation.py', 'emergency_suspension_end', 'reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-49': ('no', 'процедурная норма о снятии с учёта ИП (ст. 98 п. 1), в налоговых расчётах модели не участвует'),
    'Р3.9-57': ('no', 'процедура заключения к акту при возврате НДС (ст. 129 п. 9 пп. 1)), в модели нет сроков процедуры возврата'),
    'Р3.9-65': ('no', 'процедурная норма о запросах иностранным органам (ст. 160 п. 1 пп. 5)), в расчётах модели не участвует'),
    'Р3.9-81': ('no', 'срок переноса убытка по ПФИ (ст. 342 п. 2) в ядре задан числом периодов, разница лет и налоговых периодов только при коротких периодах'),
    'Р3.9-89': ('no', 'в ядре базу по ст. 411 для ИП считает nk/ipn/ip_income.py отдельно, пропущенная запятая государственного текста в расчётах не участвует'),
    'Р3.9-97': ('sw', [('nk/ipn/agent_source.py', 'reduction_unconditional', 'reading_97')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-145': ('sw', [('nk/regimes/rules.py', 'simplified_conditions', 'reading_145')]),
    'Р3.9-91': ('sw', [('nk/ipn/self_declared.py', 'tax_period', 'reading_91')]),
    'Р3.9-185': ('sw', [('nk/transition.py', 'real_estate_gain_taxable', 'reading_185')]),
    'Р3.9-73': ('sw', [('nk/kpn2/subsoil.py', 'misuse_income', 'reading_73')]),
    'Р3.9-137': ('sw', [('nk/nonres/withholding.py', 'report_deadlines_for_payment', 'reading_137')]),
    'Р3.9-129': ('no', 'процедурная норма о квартальных сведениях местных органов (ст. 625 п. 10), в налоговых расчётах модели не участвует'),
    'Р3.9-161': ('sw', [('nk/subsoil/excess_profit.py', 'tax_period', 'reading_161')]),
    'Р3.9-163': ('sw', [('nk/subsoil/ant.py', 'right_period_ok', 'reading_163')]),
    'Р3.9-155': ('no', 'роялти (ст. 791 п. 1) вне первой волны; ядро получает готовый признак территории, граница 31.12.2026 в нём не считается (Н2-4-22)'),
    'Р3.9-171': ('sw', [('nk/subsoil/in_kind.py', 'current_payments', 'reading')]),
    'Р3.9-169': ('sw', [('nk/subsoil/in_kind.py', 'current_payments', 'reading_169')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-A109': ('sw', [('nk/regimes/rules.py', 'recognition_date_725', 'reading_67')]),
    'Р3.9-A17': ('sw', [('nk/admin/trust.py', 'heir_debt', 'orphan_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-269-1': ('sw', [('nk/kpn2/subsoil.py', 'research_deduction', 'reading_269')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-335-3': ('sw', [('nk/kpn2/cfc_profit.py', 'total_cfc_profit', 'reading_335_3')]),
    'Р-36': ('sw', [('nk/social/contrib.py', 'employer_cost', 'zero_reading')]),
    'Р-37': ('sw', [('nk/social/contrib.py', 'ip_self_contrib', 'so_zero_reading')]),
    'Р3.9-84-1': ('sw', [('nk/admin/obligation.py', 'penalty_accrues', 'appeal_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р2-3-29': ('no', 'nk/nonres/pe.py::fixed_place_pe (ст. 227 п. 2) сравнивает с порогом 10 дней число дней exhibition_goods_sale_days, которое подаёт вызывающий (по каждой выставке или в сумме); вариант функция не выбирает'),
    'Р3.9-331-1': ('sw', [('nk/kpn/reduction_337.py', 'disabled_org_kpn_reduction', 'count_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-335-1': ('sw', [('nk/kpn2/cfc_reductions.py', 'period_adjustment', 'foreign_period_months_2')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-335-2': ('sw', [('nk/kpn2/cfc_reductions.py', 'direct_coefficient', 'control_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-A121': ('sw', [('nk/subsoil/ndpi_hc.py', 'split_volume', 'reading_a121')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-A79': ('sw', [('nk/nds/turnover_size.py', 'unreturned_container_size', 'reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-A23': ('no', 'ядро не ведёт календарь налогового органа и приём сведений об объёмах негативного воздействия (ст. 82 п. 1 пп. 3)); на сумму налога не влияет, разница 10 рабочих дней в сроке уведомления на условном примере'),
    'Р3.9-A95': ('sw', [('nk/gambling/tax.py', 'quarter_tax', 'same_month')]),
    'Р3.9-A56': ('sw', [('nk/kpn/fixed_assets.py', 'small_balance_deduction', 'reading_282')]),
    'Р3.9-A120': ('sw', [('nk/subsoil/ndpi_hc.py', 'split_volume', 'reading_a120')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-6': ('sw', [('nk/kpn/rates.py', 'kpn_by_activity', 'reading_r39_6'), ('nk/kpn/core.py', 'kpn_year', 'coop_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-102': ('sw', [('nk/nds/payers.py', 'turnover_class', 'reading_102')]),
    'Р3.9-118': ('no', 'nk/excise/tax.py::excise_place даёт место уплаты акциза по одному основанию (ст. 550 п. 2 или п. 3); операцию с двумя основаниями сразу функция не принимает, выбор оставлен вызывающему; денежной разницы в расчётах нет'),
    'Р3.9-134': ('sw', [('nk/fees/plata_misc.py', 'ad_is_payer', 'reading')]),
    'Р3.9-158': ('sw', [('nk/subsoil/excess_profit.py', 'kpn_on_contract', 'reading')]),
    'Р3.9-174': ('sw', [('nk/compare.py', 'worker_form_ep', 'ipn_share_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-190': ('no', 'доход от уступки права требования по ДДУ (ст. 843 п. 3) смешанного основания в ядре не моделируется; разница вариантов зависит от условных чисел'),
    'Р3.9-39': ('no', 'приостановление выписки ЭСФ при смерти или признании умершим (ст. 88 п. 1 пп. 9)) в ядре не моделируется; денежной разницы нет, разница 5 рабочих дней на условном примере'),
    'Р3.9-63': ('no', 'nk/admin/audit_basis.py::prescription_contents при хронометражном обследовании оставляет срок без проверяемых периодов (вариант Б, ст. 154 п. 1 пп. 5)); денежной разницы нет'),
    'Р3.9-71': ('no', 'ядро не различает сооружения общего пользования среди фиксированных активов (ст. 275 п. 2 пп. 3)); разница вариантов зависит от условных чисел'),
    'Р3.9-119': ('no', 'срок заявления о ввозе по ст. 551 п. 4 и п. 6 (процедурная норма) в ядре не моделируется; разница вариантов один месяц в сроке на условном примере'),
    'Р3.9-167': ('sw', [('nk/subsoil/ant.py', 'tax_period', 'reading')]),
    'Р3.9-175': ('sw', [('nk/ecom/foreign_vat.py', 'kz_buyer', 'reading')]),
    'Р3.9-191': ('sw', [('nk/transition.py', 'insurer_2026_adjustments', 'diff_reading')]),
    'Р3.9-151': ('sw', [('nk/subsoil/bonus.py', 'tax_period', 'reading')]),
    'Р3.9-166': ('no', 'ставки ст. 814 есть в nk/subsoil/ant.py::rate, признак сложного морского проекта (ст. 756 п. 4) один на всю базу года; деление года по дням вызывающий получает двумя вызовами с частями базы, отдельного переключателя нет'),
    'Р3.9-A54': ('sw', [('nk/kpn/fixed_assets.py', 'special_regime_return_cost', 'reading')]),
    'Р3.9-A143': ('sw', [('nk/transition.py', 'ipn_refund_deadline', 'reading')]),
    'Р3.9-A82': ('no', 'ядро считает зачёт НДС по налогу оборота, выбор между основаниями ст. 480 пп. 6 и 7 при равных датах не моделируется; денежной разницы нет'),
    'Р3.9-A44': ('sw', [('nk/admin/audit_proc.py', 'notification_served_date', 'reading_a44')]),
    'Р3.9-10': ('no', 'процедурная норма о корректировке без штрафов при отозванном разъяснении (ст. 30 п. 3), в налоговых расчётах модели не участвует'),
    'Р3.9-26': ('no', 'приостановление обязательства безвестно отсутствующего (ст. 72 п. 1 ч. 2 пп. 1)), в налоговых расчётах модели не участвует, ГК РК нет в sources'),
    'Р3.9-42': ('no', 'процедурная норма о доступе к имуществу при инвентаризации (ст. 92 п. 6 пп. 2)), в налоговых расчётах модели не участвует'),
    'Р3.9-66': ('no', 'процедурная норма о доступе к информационной системе банка при проверке (ст. 160 п. 1 пп. 6) ч. 2), в налоговых расчётах модели не участвует'),
    'Р3.9-74': ('no', 'исключение контрактов на общераспространённые ископаемые из режима параграфа недропользователей (ст. 303 п. 3 пп. 1)), в расчётах популяции не участвует, переключателя нет'),
    'Р3.9-82': ('sw', [('nk/kpn/losses.py', 'compensate', 'reading_82')]),
    'Р3.9-98': ('sw', [('nk/ipn/agent_source.py', 'reduction_vocational', 'reading_98')]),
    'Р3.9-106': ('no', 'комплект документов для нулевой ставки при поставке на территорию СЭЗ (ст. 470 п. 2 пп. 3), 4)): СЭЗ вне первой волны, переключателя нет'),
    'Р3.9-114': ('sw', [('nk/eaeu/vat.py', 'tolling_deadline_exceeded', 'reading_114')]),
    'Р3.9-130': ('no', 'освобождение «рекреации» от платы за пользование природными ресурсами (ст. 627 п. 2 пп. 1) и ст. 625 п. 5 пп. 5)): плата за лесные ресурсы в популяцию не входит, переключателя нет'),
    'Р3.9-170': ('sw', [('nk/subsoil/in_kind.py', 'year_settlement_due', 'reading_170')]),
    'Р3.9-A139': ('sw', [('nk/subsoil/ant.py', 'payment_due', 'reading_a139')]),
    'Р3.9-A35': ('sw', [('nk/admin/registration.py', 'registration_deadline', 'termination_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.9-A123': ('no', 'nk/subsoil/ndpi_min.py::value (ст. 780 п. 3 пп. 2), п. 7) берёт цену входом, цену для объёма, переданного внутри лица, задаёт вызывающий; переключатель не нужен'),
    'Р3.9-19': ('no', 'срок представления сведений уполномоченным органом в области охраны окружающей среды (ст. 52 п. 7 ч. 2): обязанность органа, не налогоплательщика, функции в nk/ нет, переключателя нет'),
    'Р3.9-75': ('no', 'nk/kpn2/subsoil.py::unproductive_well_costs (ст. 314) берёт суммы расходов до и после даты начала добычи входом, расходы самого дня относит вызывающий; переключатель не нужен'),
    'Р3.9-178': ('sw', [('nk/transition.py', 'vat_credit_car', 'reading_178')]),
    'Р3.9-16': ('sw', [('nk/admin/documents.py', 'delivery_date', 'reading_16')]),
    'Р3.9-40': ('no', 'процедурная норма об ограничении доступа к интернет-площадке (ст. 89 п. 2), в налоговых расчётах модели не участвует'),
    'Р3.9-64': ('no', 'процедурная норма о приложениях к акту налоговой проверки (ст. 159 п. 2, ст. 170 п. 1), в налоговых расчётах модели не участвует'),
    'Р3.9-72': ('sw', [('nk/kpn2/longterm.py', 'actual_method_income', 'reading_72')]),
    'Р3.9-80': ('sw', [('nk/kpn/losses.py', 'derivative_loss_carry_allowed', 'reading_80')]),
    'Р2-1': ('no', 'вариант Б отклонён в тексте развилки (п. 6 ст. 565 привязывает срок к году выпуска), не кодируется; nk/transport/tax.py::service_years'),
    'Р3.5-19': ('sw', [('nk/property/individual.py', 'payer_in_case', 'joint_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.5-20': ('no', 'акциз на топливо по акту № 1049 вне популяции (нет цены Цсрв); оба чтения порога «по цене выше 214584» разобраны цифрами в Н3.5-57 и сертификате N3_5_57'),
    'Р2-4': ('sw', [('nk/transport/tax.py', 'kfh_trucks_exempt_units', 'truck_power_kw'), ('nk/transport/tax.py', 'kfh_trucks_exempt_set', 'truck_powers_kw')]),  # вариант А выбирается функцией kfh_trucks_exempt_units, Б функцией kfh_trucks_exempt_set
    'Р2-4-1': ('sw', [('nk/prefs/sez.py', 'kpn_reduction', 'p10_boundary_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р2-4-3': ('sw', [('nk/prefs/invest.py', 'stable_rate', 'always_signing')]),
    'Р2-3-2': ('sw', [('nk/nonres/rates.py', 'tax_at_source', 'pe_exclusion_whole_article')]),
    'Р2.1-1': ('sw', [('nk/admin/obligation.py', 'penalty_amount', 'days_in_year')]),
    'Р2-4-6': ('sw', [('nk/subsoil/general.py', 'ant_available', 'top_at_least'), ('nk/subsoil/ant.py', 'eligible', 'top_at_least')]),
    'Р2-3-3': ('sw', [('nk/nonres/individuals.py', 'source_tax_individual', 'threshold_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было ytd_before
    'Р2-3-4': ('sw', [('nk/nonres/individuals.py', 'immigrant_tax', 'rate')]),
    'Р2-4-7': ('sw', [('nk/subsoil/bonus.py', 'license_bonus', 'upper_exclusive')]),
    'Р2-4-8': ('sw', [('nk/subsoil/bonus.py', 'start_hc_production', 'unapproved_pro_rata')]),
    'Р2-4-9': ('sw', [('nk/admin/audit_proc.py', 'prescription_delivery_deadline', 'is_workday')]),
    'Р2-4-13': ('no', 'формулы биржевой и мировой цены в sources изображениями (NEED_SOURCES.md); вариант Б (взвешивание) из текста не следует, кодировать нечего'),
    'Р2-3-6': ('no', 'формула ст. 316 п. 2 в тексте отсутствует (NEED_SOURCES.md); nk/kpn2/uranium.py::amortization реализует вариант А, переключателя на вариант Б нет'),
    'Р2-4-24': ('sw', [('nk/fees/gosposhlina_667.py', 'court_exempt', 'pp18_reading')]),
    'Р3.3-1': ('sw', [('nk/regimes/core.py', 'unified_payment', 'variant')]),  # 'A' без потолков, 'B' потолки СО 7, ВОСМС 20, ООСМС 40 МЗП, 'C' ещё ОПВ и ОПВР 50 МЗП (развилка Р-11); в indep/ single_payment и single_payment_capped
    'Р3.3-3': ('sw', [('nk/regimes/core.py', 'simplified_year', 'wage_reading'), ('nk/total.py', 'ip_simplified', 'wage_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.3-4': ('no', 'вариант только в indep/ (заявленный доход ИП): в nk доход для ОПВ и СО задаётся входом (ip_self_contrib, income_declared), развилка сводится к выбору входа'),
    'Р3.3-5': ('no', 'вариант только в indep/ (земля казино, графа 3 или 4 ст. 577): в nk график ставок один (nk/land/tax.py), переключателя нет'),
    'Р3.6-1': ('sw', [('nk/property/individual.py', 'statutory_value', 'k_mrp_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.7-1': ('sw', [('nk/kpn/core.py', 'kpn_year', 'credit_reading')]),      # правки ядра (docs/v5/yadro), 10.12.2026: было «без переключателя»
    'Р3.8-2': ('sw', [('nk/analysis/koap_sostavy.py', 'fine', 'variant')]),
    'Р3.3-6': ('no', 'развилка закрыта: nk верно (вариант Б, договор выше п. 2 по ст. 22 п. 5): в nk ставка договора (treaty_rate) всегда выше п. 2 (nk/nonres/rates.py:36-37), переключателя нет; tax_at_source(haven_priority) относится к другой развилке Р2-3-1 (п. 3 «Астана Хаб» против льготного государства п. 2); расхождение в indep/nonres.py (исполнитель 3)'),
    'Р3.4-3': ('sw', [('nk/analysis/admin_load.py', 'SELF_SOCIAL_READING', 'SELF_SOCIAL_READING')]),  # 'A' по умолчанию; тест обоих: tests/test_poisk.py:109-115
    'Р3.2-1': ('sw', [('nk/run2.py', 'housing_objects', 'base')]),
    'Р3.4-6': ('sw', [('nk/land/tax.py', 'base_rate', 'text'), ('nk/land/tax.py', 'annual_tax', 'text')]),
    'Р3.5-2': ('no', 'срок ответа профучастников (ст. 56 п. 13) в расчёте не участвует (администрирование), кодировать нечего'),
    'Р3.2-6': ('sw', [('nk/kpn/reduction_337.py', 'disabled_workers_reduction', 'variant')]),
    'Р3.7-6': ('no', 'принято А (развилка): в расчёте модели декларация об активах несовершеннолетнего не считается; nk/ipn/asset_declaration.py::who_files(True) возвращает «законный представитель» (вариант Б), по умолчанию действует А'),
    'Р3.7-7': ('sw', [('nk/kpn/payment.py', 'advance_after_declaration', 'zero_after_cfc_exclusion')]),
    'Р3.2-8': ('sw', [('nk/run.py', 'SCHOLAR_FULL_TIME', 'SCHOLAR_FULL_TIME')]),
    'Р3.5-12': ('sw', [('nk/nds/registration_window.py', 'turnover_before_registration', 'reading')]),
    'Р3.5-16': ('sw', [('nk/analysis/sroki.py', 'build', 'social_shift')]),
    'Р3.5-14': ('sw', [('nk/ipn/agent_source.py', 'dr_remit_deadline', 'reading')]),
    'Р3.5-13': ('no', 'вариант Б не закодирован: nk/regimes/core.py::farm_income (ст. 729) принимает уже посчитанные суммы; различие читается только по ссылке на ст. 237-256, расчёт сумм вне модели'),
    'Р3.2-12': ('no', 'норма Соцкодекса о коэффициенте стажа вне nk (выплаты не считаются); оба варианта разобраны цифрами в Н3.2-32'),
    'Р3.8-5': ('no', 'пособие по ст. 237 СК вне nk (выплаты не считаются); оба варианта разобраны цифрами в Н3.8-12'),
    'Р3.8-6': ('sw', [('nk/social/contrib.py', 'platform_executor_net', 'platform_burden')]),
    'Р3.8-7': ('no', 'пособие по ст. 236 СК вне nk (выплаты не считаются); оба варианта разобраны цифрами в Н3.8-14'),
}


def build():
    """Привязка только по модулю или функции, названным в тексте развилки: функция берётся, если её имя стоит в тексте как слово, либо
    если назван её модуль и в тексте есть имя её переключателя как `имя=`. Имя параметра само по себе привязки не даёт (В3-18 п. 5)."""
    sw = [t for t in switches() if not t[1].endswith('_3vl')]      # М-1: то же правило, что в all_params и doc_index
    ap = all_params()
    fns = all_functions()
    di = doc_index()
    rows = []
    for rid, f, text in blocks():
        mods = modules_named(text)
        found = []
        for mod, fn, p in sw:
            # В3-19: функция по имени берётся, если назван её модуль (когда модули названы) и в тексте стоит имя именно этого переключателя
            by_name = (re.search(r'(?<![\w.])' + re.escape(fn) + r'\b', text) and (not mods or mod in mods)
                       and re.search(r'(?<![\w])' + re.escape(p) + r'(?![\w])', text))
            # В3-28 п. 2: функция, названная в тексте вместе с переключателем (`fn(p=` или `fn(..., p=`), берётся независимо от названных модулей
            by_call = re.search(r'(?<![\w.])' + re.escape(fn) + r'\([^)]*?(?<![\w])' + re.escape(p) + r'\s*=', text)
            by_mod = mod in mods and re.search(r'\b' + re.escape(p) + r'\s*=', text)
            if by_name or by_mod or by_call:
                found.append((mod, fn, p))
        # переключатели с любыми именами: параметр назван как `имя=` и принадлежит функции названного модуля
        for pn in sorted(set(re.findall(r'\b(\w+)\s*=\s*(?:True|False|\d|[\'"])', text))):      # sorted: порядок множества строк меняется от запуска к запуску (PYTHONHASHSEED)
            for mod, fn in ap.get(pn, []):
                if mod in mods and (mod, fn, pn) not in found and (re.search(r'(?<![\w.])' + re.escape(fn) + r'\b', text) or len([1 for m2, f2 in ap[pn] if m2 == mod]) <= 4):
                    found.append((mod, fn, pn))
        # А3-104 п. 4: Р3.5-17 и Р3.5-18 лежат в одном модуле, но каждая относится к одной функции
        if rid in ONE_FUNCTION:
            found = [t for t in found if t[1] == ONE_FUNCTION[rid]]
        # редкий параметр (не более 3 функций в nk/), названный в тексте как `имя=`: однозначная привязка без модуля (В3-18 п. 5: общие имена reading, variant, boundary, mode, text не берутся)
        if not found:
            for pn in sorted(set(re.findall(r'(?<![\w.])(\w+)\s*=\s*(?:True|False|\d|[\'"])', text))):
                cands = ap.get(pn, [])
                if 1 <= len(cands) <= 3 and pn not in GENERIC:
                    found += [(m, fn, pn) for m, fn in cands if (m, fn, pn) not in found]
        # ручная привязка идёт раньше привязки по докстроке: та берёт первый параметр с reading, variant, mode или boundary в имени, а у функции с двумя развилками это может быть
        # переключатель другой развилки (Р2-4-6: в nk/subsoil/ant.py::eligible после К-3.5 появился individual_reading развилки Р3.9-К812, а переключатель Р2-4-6 это top_at_least)
        if rid in MANUAL and MANUAL[rid][0] == 'sw' and not found:
            found = list(MANUAL[rid][1])
        # I4b: развилка, у которой в MANUAL записано «без переключателя», по докстроке не привязывается: докстроки функций, только упоминающих номер
        # (Р3.9-К454 в nk/nds/credit.py::credit_period_date и nk/nds/payers.py::turnover_class), давали посторонний переключатель другой развилки
        if not found and not (rid in MANUAL and MANUAL[rid][0] == 'no'):
            for mod, fn, params in di.get(rid, []):
                sw_p = [q for q in params if q in GENERIC or q in OTHER_PARAMS or re.search(r'reading|variant|mode|boundary', q)]
                if sw_p and (mod, fn, sw_p[0]) not in found:
                    found.append((mod, fn, sw_p[0]))      # номер развилки назван в докстроке функции, у неё есть параметр-переключатель
        named = []
        if not found:
            for fn in sorted(set(re.findall(r'`(?:[\w./]+[.:]{1,2})?([a-z_]\w{3,})(?:\(|`|::)', text))):
                if fn in fns and fn not in {'tax', 'rate', 'fee'}:
                    named += [f'{m}::{fn}' for m in fns[fn]][:2]
        status = 'есть' if found else ('функция названа' if named else 'не найден')
        both = all(tested_both(fn, p) for _, fn, p in found) if found else ''
        head = text[:300]
        if rid in MANUAL and MANUAL[rid][0] == 'no':
            why = 'без переключателя: ' + MANUAL[rid][1]
        elif re.search(r'СНЯТА|закрыта', head):
            why = 'снята или закрыта'
        elif 'indep' in text and not mods:
            why = 'вариант только в indep/ (nk переключателя не имеет), проверить вручную'
        else:
            why = '' if found else ('функция названа в тексте, переключатель не определён: разобрать вручную' if named else 'переключатель не выделен или назван иначе: разобрать вручную')
        rows.append([rid, f, status, ('; '.join(f'{m}::{fn}({p})' for m, fn, p in found) or '; '.join(named)), both, why, ';'.join(sorted(mods))])
    return rows


def run(out_dir=None):
    """out_dir: куда писать оба файла (по умолчанию data/results); нужен тесту устойчивости порядка, чтобы не трогать файлы в git."""
    out_dir = Path(out_dir) if out_dir else ROOT / 'data' / 'results'
    rows = build()
    miss = [r for r in rows if r[2] != 'есть']
    with open(out_dir / 'v3_razvilki_bez_pereklyuchatelya.csv', 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['развилка', 'файл', 'причина'])
        w.writerows([[r[0], r[1], r[5]] for r in miss])
    path = out_dir / 'v3_razvilki_tablica.csv'
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(['развилка', 'файл', 'переключатель', 'функции', 'оба_варианта_в_тесте', 'причина', 'модули_в_тексте'])
        w.writerows(rows)
    return rows


if __name__ == '__main__':
    r = run()
    print(len(r), sum(1 for x in r if x[2] == 'есть'))
