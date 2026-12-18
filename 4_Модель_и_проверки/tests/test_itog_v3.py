"""Сводный отчёт этапа 11 (пункты 11.19, 11.50): существование, оформление, ссылки."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITOG = ROOT / "reports" / "v3" / "itog.md"


def _text():
    return ITOG.read_text(encoding="utf-8")


def test_itog_exists():
    assert ITOG.exists()


def test_itog_no_long_dash_and_no_stage_12_words():
    t = _text()
    assert "—" not in t
    for w in ("PLAN4", "reports/v4", "docs/v4", "nk/applied"):
        assert w not in t, w


def test_itog_paths_exist():
    t = _text()
    paths = set(re.findall(r"(?:reports/v3|docs/v3|data/results)/[A-Za-z0-9_./-]*[A-Za-z0-9_]", t))
    assert paths
    missing = sorted(p for p in paths if not (ROOT / p).exists())
    assert not missing, missing


def test_itog_yarlyki_counts_match_code():
    """Числа раздела 6 строятся кодом (А3-82 п. 5): допуск 5 на новые находки параллельных запусков."""
    from nk.analysis.itog_yarlyki import count

    c = count()
    t = _text()
    m = re.search(r"230 блоков|(\d+) блоков «Н3", t)
    stated = int(re.search(r"(\d+) блоков «Н3", t).group(1))
    assert 0 <= c["blocks"] - stated <= 5
    assert int(re.search(r"из них (\d+) без строки", t).group(1)) == c["without"] or abs(
        int(re.search(r"из них (\d+) без строки", t).group(1)) - c["without"]) <= 3
    for k in ("нелогичное", "несправедливое", "неадекватное", "несоразмерное"):
        n = int(re.search(rf"«{k}» (\d+)", t).group(1))
        assert 0 <= c["labels"][k] - n <= 5, k


def test_itog_yarlyki_blocks_equal_headings():
    """А4-51 п. 1: блоков столько же, сколько заголовков «## Н3.» (суффиксные номера не склеиваются); сводный заголовок «Н3.8-3 ... Н3.8-5» один раз вне счёта."""
    import re as _re
    from nk.analysis.itog_yarlyki import blocks

    text = (ROOT / "docs" / "v3" / "nahodki.md").read_text(encoding="utf-8")
    heads = _re.findall(r"(?m)^## Н3\.", text)
    group = _re.findall(r"(?m)^## Н3\.\d+-\d+ \.\.\. ", text)
    assert len(blocks()) == len(heads) - len(group)
    assert any(b.startswith("Н3.9-RK") for b in blocks())


def test_itog_yarlyki_outside_criteria_stated():
    """А4-51 п. 2: число находок с «Ярлыки» вне четырёх ярлыков указано в разделе 6."""
    from nk.analysis.itog_yarlyki import count

    c = count()
    t = _text()
    n = int(re.search(r"У (\d+) находок строка «Ярлыки» есть, но ни одного", t).group(1))
    assert 0 <= c["outside"] - n <= 5
