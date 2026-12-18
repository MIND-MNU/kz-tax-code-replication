"""Реестр полного покрытия docs/v2/pokrytie.csv: статусы допустимы, у закодированного указано где,
в главах из docs/v2/pokrytie_gotovo.txt нет ни одной строки без статуса."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OK = {"", "код", "определение", "процедура", "отсылка", "вне модели"}


def _rows():
    with open(ROOT / "docs" / "v2" / "pokrytie.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_statuses_valid():
    bad = [(r["статья"], r["пункт"], r["подпункт"], r["статус"]) for r in _rows() if r["статус"] not in OK]
    assert not bad, f"недопустимые статусы: {bad[:10]}"


def test_coded_has_place():
    bad = [(r["статья"], r["пункт"], r["подпункт"]) for r in _rows()
           if r["статус"] in ("код", "определение", "отсылка", "вне модели") and not r["где"].strip()]
    assert not bad, f"не указано «где»: {bad[:10]}"


def test_done_chapters_complete():
    done = {l.strip() for l in (ROOT / "docs" / "v2" / "pokrytie_gotovo.txt").read_text(encoding="utf-8").splitlines()
            if l.strip()}
    gaps = [(r["глава"], r["статья"], r["пункт"], r["подпункт"]) for r in _rows()
            if r["глава"] in done and not r["статус"]]
    assert not gaps, f"в готовых главах есть строки без статуса: {gaps[:10]}"


LINK_OK = {"", "учтено", "не влияет", "битая", "другой акт", "круговая"}
INST_OK = {"", "учтено", "не влияет", "расхождение", "не используется"}


def _csv(name):
    with open(ROOT / "docs" / "v2" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _done():
    return {l.strip() for l in (ROOT / "docs" / "v2" / "pokrytie_gotovo.txt").read_text(encoding="utf-8").splitlines()
            if l.strip()}


def test_links_valid_and_complete():
    rows, done = _csv("svyazi.csv"), _done()
    bad = [(r["статья"], r["статус"]) for r in rows if r["статус"] not in LINK_OK]
    assert not bad, f"недопустимые статусы связей: {bad[:10]}"
    noplace = [(r["статья"], r["упоминание"]) for r in rows if r["статус"] and not r["где"].strip()]
    assert not noplace, f"у связи со статусом не указано «где»: {noplace[:10]}"
    gaps = [(r["статья"], r["пункт"], r["упоминание"]) for r in rows if r["глава"] in done and not r["статус"]]
    assert not gaps, f"в готовых главах есть связи без статуса: {gaps[:10]}"


def test_institutes_valid_and_complete():
    rows, done = _csv("instituty.csv"), _done()
    chap = {r["статья"]: r["глава"] for r in _rows()}
    bad = [(r["понятие"], r["статус"]) for r in rows if r["статус"] not in INST_OK]
    assert not bad, f"недопустимые статусы понятий: {bad[:10]}"
    gaps = []
    for r in rows:
        art = r["определено"].split("ст. ")[1].split()[0] if "ст. " in r["определено"] else ""
        if chap.get(art) in done and not r["статус"]:
            gaps.append(r["понятие"])
    assert not gaps, f"понятия из готовых глав без статуса: {gaps[:10]}"
