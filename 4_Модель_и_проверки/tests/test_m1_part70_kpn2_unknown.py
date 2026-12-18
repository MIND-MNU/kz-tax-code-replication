"""М-1 часть 70 (исполнитель 1): модуль kpn2, кандидаты в обязательные из таблицы обоснований (docs/v4/m1_neizvestno.md, раздел kpn2).
Варианты _3vl через by_cases3, полный перебор доопределений незаданных фактов против исходной функции."""
from itertools import product

from nk.core.tri import UNKNOWN
from nk.kpn2 import cfc_profit as P, cfc_reductions as R

TF = (True, False)


def _check(fn3, fn, fixed: dict, facts: dict):
    """Каждый факт задан одним из своих значений, None или UNKNOWN. Вариант _3vl обязан дать число тогда и только тогда, когда основная функция даёт
    один исход на всех доопределениях незаданных фактов, и это число обязано совпасть."""
    names = list(facts)
    n = 0
    for vals in product(*[facts[k] + (UNKNOWN, None) for k in names]):
        given = dict(zip(names, vals))
        unknown = [k for k in names if given[k] is UNKNOWN or given[k] is None]
        outs = set()
        for comp in product(*[facts[k] for k in unknown]):
            outs.add(fn(**fixed, **dict(given, **dict(zip(unknown, comp)))))
        got = fn3(**fixed, **given)
        if len(outs) == 1:
            assert got is not UNKNOWN and got == next(iter(outs)), (fixed, given, got, outs)
        else:
            assert got is UNKNOWN, (fixed, given, got, outs)
        n += 1
    return n


def test_335_p2_single_cfc_profit_unknown_part70():
    """НК ст. 335 п. 2 (sources/nk/st_0335.txt строки 4-21), п. 5 последняя часть (строка 72), ст. 332 п. 3 пп. 17) ч. 2: у КИК из государства с льготным
    налогообложением уменьшения и убытки не применяются, доля пассивных доходов не определяется."""
    shares = (0.0, 0.25, 0.4, 1.0)
    n = 0
    for pdn, formula, u, ub in product((10_000_000.0, 0.0, -5_000_000.0), ('reductions_and_losses', 'passive_share'), (0.0, 3_000_000.0), (0.0, 1_000_000.0)):
        fixed = {'financial_profit_before_tax': pdn, 'formula': formula, 'reductions_u': u, 'loss_prev_two_periods': ub}
        n += _check(P.single_cfc_profit_3vl, P.single_cfc_profit, fixed, {'haven_registered': TF, 'passive_share': shares})
    assert n == 3 * 2 * 2 * 2 * 4 * 6
    # умолчание: ни один факт не подставлен
    assert P.single_cfc_profit_3vl(10_000_000.0, 'reductions_and_losses', reductions_u=3_000_000.0) is UNKNOWN          # 7 000 000 или 10 000 000 (пример Н2.3-35)
    assert P.single_cfc_profit_3vl(10_000_000.0, 'reductions_and_losses', reductions_u=3_000_000.0, haven_registered=False) == 7_000_000.0
    assert P.single_cfc_profit_3vl(10_000_000.0, 'reductions_and_losses', reductions_u=3_000_000.0, haven_registered=True) == 10_000_000.0
    assert P.single_cfc_profit_3vl(10_000_000.0, 'reductions_and_losses') == 10_000_000.0                               # уменьшений и убытков нет: регистрация не важна
    assert P.single_cfc_profit_3vl(10_000_000.0, 'passive_share') is UNKNOWN
    assert P.single_cfc_profit_3vl(10_000_000.0, 'passive_share', passive_share=0.4) is UNKNOWN                         # 4 000 000 или 10 000 000 (пример Н3.7-21)
    assert P.single_cfc_profit_3vl(10_000_000.0, 'passive_share', passive_share=0.4, haven_registered=False) == 4_000_000.0
    assert P.single_cfc_profit_3vl(10_000_000.0, 'passive_share', haven_registered=True) == 10_000_000.0                # доля не определяется, считается 1
    assert P.single_cfc_profit_3vl(0.0, 'passive_share') == 0.0


def test_335_p5_total_reduction_unknown_part70():
    """НК ст. 335 п. 5 последняя часть (sources/nk/st_0335.txt строка 72): уменьшения не применяются к зарегистрированным в государствах с льготным налогообложением."""
    n = 0
    for profit, share_items, amount_items in product((10_000_000.0, 0.0, -1.0), ([], [(2_000_000.0, 10_000_000.0)]), ([], [3_000_000.0], [3_000_000.0, 9_000_000.0])):
        fixed = {'positive_profit': profit, 'share_items': share_items, 'amount_items': amount_items}
        n += _check(R.total_reduction_3vl, R.total_reduction, fixed, {'haven_registered': TF})
    assert n == 3 * 2 * 3 * 4
    assert R.total_reduction_3vl(10_000_000.0, [], [3_000_000.0]) is UNKNOWN
    assert R.total_reduction_3vl(10_000_000.0, [], [3_000_000.0], haven_registered=False) == 3_000_000.0
    assert R.total_reduction_3vl(10_000_000.0, [], [3_000_000.0], haven_registered=True) == 0.0
    assert R.total_reduction_3vl(10_000_000.0, [], []) == 0.0


def test_m1_tablica_kpn2_polna():
    """Правило закрытия М-1, часть (2): каждая функция верхнего уровня nk/kpn2/ с умолчанием True, False или None без пары _3vl стоит в таблице
    обоснований docs/v4/m1_neizvestno.md (раздел kpn2), и в таблице нет функций, которых нет в коде."""
    import ast
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    need = set()
    for f in sorted((root / 'nk' / 'kpn2').glob('*.py')):
        tree = ast.parse(f.read_text(encoding='utf-8'))
        names = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
        for n in tree.body:
            if not isinstance(n, ast.FunctionDef) or n.name.startswith('_') or n.name.endswith('_3vl') or n.name + '_3vl' in names:
                continue
            a = n.args
            defaults = list(a.defaults) + [d for d in a.kw_defaults if d is not None]
            if any(isinstance(d, ast.Constant) and (d.value is None or isinstance(d.value, bool)) for d in defaults):
                need.add((f'nk/kpn2/{f.name}', n.name))
    text = (root / 'docs' / 'v4' / 'm1_neizvestno.md').read_text(encoding='utf-8')
    have = set(re.findall(r'^\| (nk/kpn2/\w+\.py) \| (\w+) \| \d+ \|', text, flags=re.M))
    assert need - have == set(), sorted(need - have)
    assert have - need == set(), sorted(have - need)
    # было 47; правки ядра пачки p22 (docs/v5/yadro/p22.md) дали параметры с умолчанием ещё восьми функциям (cfc_reductions: direct_coefficient,
    # period_adjustment; provisions: former_bank_forgiveness_not_income, former_bank_forgiveness_amounts; subsoil: balance_adjustment_income,
    # in_kind_tax_payment, misuse_income; subsoil_balances: closing_balance): строки добавлены, в таблице 55
    assert len(have) == 55
