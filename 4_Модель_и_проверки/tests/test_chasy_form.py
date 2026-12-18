from nk.analysis import chasy_form as C


def test_indicator_counts_from_forms_text():
    ind = C.indicators()
    assert ind['100'] == 123 and ind['910'] == 11 and ind['220'] == 93 and ind['300'] == 67 and ind['920'] == 24


def test_s1_hours_formula_and_ratio_fix():
    h = C.h_decl_s1(C.indicators())
    assert abs(h['упрощённая'] - (1 + 2 / 60 * 11)) < 1e-9
    assert h['КПН годовая'] / h['упрощённая'] > 3.5     # аудит п. 21: соотношение часов следует составу форм, а не 4 к 1 наугад


def test_share_excludes_zero_tax_subjects():
    import numpy as np
    import pandas as pd
    x = pd.Series([0.2, 0.05, np.nan, np.nan])
    assert C.share(x, 0.1) == 0.5        # Д3-12: знаменатель только субъекты с налогом


def test_report_table_matches_csv():
    """Таблица чувствительности reports/v3/chasy_form.md равна data/results/v3_chasy_form.csv (узкий перепрогон 10.12.2026:
    было КФХ 30.5 / 25.2 / 64.1 % по верхней оценке, после R1 0 / 0 / 0 %, после I11a (docs/v5/yadro/i11a.md раздел 12) 0 / 0 / 6.1 % с платежами
    работодателя и 30.5 / 25.2 / 64.1 % без них: обе мерки в таблице)."""
    import pathlib
    import pandas as pd
    root = pathlib.Path(__file__).resolve().parents[1]
    d = pd.read_csv(root / 'data/results/v3_chasy_form.csv')
    txt = (root / 'reports/v3/chasy_form.md').read_text(encoding='utf-8')
    for t, name in (('farm', 'КФХ'), ('ip_general', 'ИП на ОУР'), ('too_general_small', 'малое ТОО на ОУР')):
        g = []
        for col in ('ratio_low', 'ratio_low_no_employer'):
            for k in (1, 3):
                g.append(' / '.join(f'{C.share(d[(d.type == t) & (d.scenario == s)][col] * k, 0.1) * 100:.1f}%' for s in ('S0', 'S1', 'S2')))
        row = '| ' + ' | '.join(g) + ' |'
        assert any(l.startswith(f'| {name} |') and l.endswith(row) for l in txt.splitlines()), (name, row)
