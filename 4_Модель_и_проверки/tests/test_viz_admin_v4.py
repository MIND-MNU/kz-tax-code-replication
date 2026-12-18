"""12.V7: рисунок административной нагрузки сверяется с таблицей reports/v3/chasy_form.md."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("make_viz_admin", ROOT / "tools" / "make_viz_admin.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_matches_chasy_form_report(tmp_path):
    m = _load()
    m.OUT = tmp_path
    types, st = m.load()
    assert sum(s["n"] for s in st.values()) == 1800 and len(types) == 8
    # таблица chasy_form.md: КФХ 21.5 / 18.7 / 36.5 ч; верхняя оценка 0 / 0 / 6.1 %; нижняя 0 / 0 / 0 % (после I11a, docs/v5/yadro/i11a.md раздел 12)
    k = st["farm"]
    assert [round(k["hours"][s], 1) for s in ("S0", "S1", "S2")] == [21.5, 18.7, 36.5]
    # было: верхняя оценка 30.5 / 25.2 / 64.1 %, нижняя 0 / 0 / 2.3 % (как в тексте chasy_form.md); после правок ядра (docs/v5/yadro/w1d_kfh.md:
    # взносы главы КФХ в v3_poisk.csv; w1b_platezhi_rabotodatelya.md) и R1 (admin_load без двойного счёта, docs/v5/yadro/r1_peresborka.md)
    # знаменатель КФХ вырос, ни одно КФХ не выше 10 % налога: 0 / 0 / 0 % (текст chasy_form.md приведён к этим данным узким перепрогоном 10.12.2026)
    # после I11a (минимальная база взносов главы, без ОПВ за себя): 0 / 0 / 6.1 % (8 из 131 при S2); было 0 / 0 / 0 %
    assert [round(100 * k["share_high"][s], 1) for s in ("S0", "S1", "S2")] == [0.0, 0.0, 6.1]
    assert [round(100 * k["share_low"][s], 1) for s in ("S0", "S1", "S2")] == [0.0, 0.0, 0.0]
    m.build(types, st)
    assert (tmp_path / "admin_nagruzka.svg").read_text(encoding="utf-8").startswith("<svg")
