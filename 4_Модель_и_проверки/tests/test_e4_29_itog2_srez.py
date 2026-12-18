"""Е4-29 п. 2 и 3: таблица находок reports/itog2.md равна действующим записям docs/v2/nahodki.md (признак снятия один:
nk/analysis/nahodki_status.py::is_snyata); снятые находки не входят ни в конституционный срез, ни в карты."""
import collections
import importlib.util
import pathlib
import re

from nk.analysis.nahodki_status import is_snyata

ROOT = pathlib.Path(__file__).resolve().parents[1]
REESTRY = ("docs/nahodki.md", "docs/v2/nahodki.md", "docs/v3/nahodki.md", "docs/v4/nahodki.md")


def _headers(path):
    return [line[3:].strip() for line in (ROOT / path).read_text(encoding="utf-8").splitlines() if line.startswith("## Н")]


def _deystvuyushchie_v2():
    res = {}
    for b in re.split(r"\n(?=## )", (ROOT / "docs/v2/nahodki.md").read_text(encoding="utf-8")):
        m = re.match(r"## (\S+?)\. (.*)", b)
        if m and not is_snyata(m.group(2)):
            res[m.group(1)] = (m.group(2).strip(), re.search(r"Тип: ([^.;(]*)", b).group(1).split(",")[0].strip())
    return res


def test_snyatye_vse_formy():
    """Все снятые заголовки реестров (формы «СНЯТА», «Снято», «- снята», «- снята по ...», «(находка снята)», «ДУБЛЬ»), и только они."""
    snyatye = {h.split(". ", 1)[0] for p in REESTRY for h in _headers(p) if is_snyata(h)}
    assert snyatye == {"Н-4", "Н2-13", "Н2-4-21", "Н2-4-39", "Н2.3-20", "Н2-2-17", "Н2.1-8",
                       "Н3.5-10", "Н3.3-2", "Н3.7-29", "Н3.8-11", "Н3.5-44", "Н3.9-623-1",
                       "Н2-4-38", "Н2-4-47", "Н3.7-48",  # сняты при перепроверке 10.12.2026
                       "Н3.2-30",  # 11.12.2026: метка «ДУБЛЬ» записи второй волны о ст. 700 п. 8 (Б3-91 п. 5)
                       # 11.12.2026, решение владельца: 13 записей этапа 11 повторяют более ранние, метка «ДУБЛЬ»
                       "Н3.1-1", "Н3.1-3", "Н3.2-5", "Н3.2-6", "Н3.2-9", "Н3.2-11", "Н3.2-12", "Н3.4-1", "Н3.4-9",
                       "Н3.4-24", "Н3.6-4", "Н3.7-18", "Н3.9-RK133-1",
                       # 13.12.2026, решение владельца: 3 записи этапа 12 повторяют дефекты части I, метка «ДУБЛЬ»
                       "Н4.8-1", "Н4.8-4", "Н4.9-1"}
    # не снятие: часть снята, находка действует; «снятие с учёта» как предмет нормы
    for h in ("Н3.5-24. НК ст. 241 п. 1: кредиты (редакционное замечание; как дефект суммы снята по А3-52 п. 1)",
              "Н3.2-15. Частная практика (прежнее утверждение «9% с первого тенге без вычетов» СНЯТО нормой)",
              "Н3.5-52. Оценочные понятия (место 2 снято по А4-61)", "Н-28. Ст. 510 п. 3: списание превышения НДС при снятии с учёта"):
        assert not is_snyata(h), h


def test_itog2_tablica_ravna_reestru():
    act = _deystvuyushchie_v2()
    md = (ROOT / "reports/itog2.md").read_text(encoding="utf-8")
    rows = [[c.strip() for c in line.strip().strip("|").split(" | ")] for line in md.splitlines() if line.startswith("| Н2")]
    assert len(rows) == len(act) == 141
    assert [r[0] for r in rows] == list(act)                      # порядок реестра, без пропусков и лишних
    for i, title, typ in rows:
        assert (title, typ) == act[i], i                          # заголовок и первый тип из реестра
    assert f"Находок: {len(act)} (" in md
    types = dict(re.findall(r"(?m)^\| ([а-яё ]+) \| (\d+) \|$", md))
    assert {k: int(v) for k, v in types.items()} == dict(collections.Counter(r[2] for r in rows))

def test_srez_bez_snyatyh():
    from nk.analysis.konst_srez import srez
    f, s = srez()
    snyatye = {r.номер for r in f.itertuples() if is_snyata(r.заголовок)}
    assert "Н2-13" in snyatye and not snyatye & set(s["номер"])
    assert (s["этап"] == "2 волна").sum() == 141


def test_karty_bez_snyatyh():
    spec = importlib.util.spec_from_file_location("make_karta", ROOT / "tools" / "make_karta.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    ids = {f[0] for f in m.load_findings()}
    assert not ids & {"Н2-2-17", "Н2-13", "Н-4", "Н3.9-623-1", "Н3.2-30"}
    svg = (ROOT / "reports/v3/karta.svg").read_text(encoding="utf-8")
    assert "Н2-2-17" not in svg
