"""Сертификаты находок (lean/Certificates/nahodki): шапка, связь с реестром, дословность выписок.

Выписка в сертификате это строка Lean `def vypiska... : String := "..."`; она должна дословно (с точностью до пробелов
и вида кавычек) входить в официальный файл, названный в шапке строкой «Официальный текст: sources/...».
"""
import csv
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "lean/Certificates/nahodki"
SPISOK = ROOT / "docs/v3/sertifikaty_spisok.csv"
SPISOK_V4 = ROOT / "docs/v4/sertifikaty_spisok.csv"  # находки этапа 12 (Н4), 43 шт.


def spisok_vse():
    """Строки обоих реестров: этап 11 (docs/v3) и этап 12 (docs/v4)."""
    rows = list(csv.DictReader(open(SPISOK, encoding="utf-8")))
    if SPISOK_V4.exists():
        rows += list(csv.DictReader(open(SPISOK_V4, encoding="utf-8")))
    return rows


def norm(s):
    s = s.replace("ё", "е").replace("Ё", "Е").replace(" ", " ").replace('\\"', '"')
    s = re.sub(r"[«»\"“”„]", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()


_VSE = []


def vse_istochniki():
    """Все тексты sources/ (для выписок forma_*, sk_*, nk_*, koap_*, tablica_*, когда файл не назван в шапке)."""
    if not _VSE:
        _VSE.append(" ".join(norm(x.read_text(encoding="utf-8", errors="ignore")) for x in sorted((ROOT / "sources").rglob("*.txt"))))
    return _VSE[0]


def files():
    return sorted(DIR.glob("*.lean")) if DIR.exists() else []


def test_spisok_est():
    rows = list(csv.DictReader(open(SPISOK, encoding="utf-8")))
    assert len(rows) >= 300
    assert {r["исполнитель"] for r in rows} <= {str(i) for i in range(1, 21)} and {"1", "2", "3", "4", "5", "6", "7", "8", "14"} <= {r["исполнитель"] for r in rows}


def test_spisok_v4_est():
    """Реестр этапа 12: все находки docs/v4/nahodki.md (43 этапа 12 и 15 исследований 9.6-9.10 от 10.12.2026), каждая названа
    в реестре ровно один раз, исполнители 1-14."""
    rows = list(csv.DictReader(open(SPISOK_V4, encoding="utf-8")))
    assert len(rows) == 58
    nah = (ROOT / "docs/v4/nahodki.md").read_text(encoding="utf-8")
    ids = re.findall(r"^## (Н4\.\S+?)\.? ", nah, re.M)
    assert sorted(ids) == sorted(r["находка"] for r in rows)
    assert len({r["файл сертификата"] for r in rows}) == 58
    assert {r["исполнитель"] for r in rows} <= {str(i) for i in range(1, 15)}


def test_sertifikat_v4_status_ok():
    """Строки «готово» реестра этапа 12 должны иметь файл; пока файлов нет, статус «не написан»."""
    if not SPISOK_V4.exists():
        pytest.skip("нет docs/v4/sertifikaty_spisok.csv")
    for r in csv.DictReader(open(SPISOK_V4, encoding="utf-8")):
        if r["статус"] == "готово":
            assert (ROOT / r["файл сертификата"]).exists(), f"{r['находка']}: статус «готово», файла нет"


@pytest.mark.parametrize("f", files(), ids=lambda p: p.name)
def test_sertifikat(f):
    t = f.read_text(encoding="utf-8")
    head = re.search(r"/-!(.*?)-/", t, re.S)
    assert head, "нет шапки /-! ... -/"
    h = head.group(1)
    m = re.search(r"Сертификат находки (Н[^\s(]+)", h)
    assert m, "в шапке нет «Сертификат находки Н...»"
    fid = m.group(1).rstrip(".,")
    reg = [r for r in spisok_vse() if r["находка"] == fid]
    assert reg, f"{fid} нет в sertifikaty_spisok.csv (docs/v3 или docs/v4)"
    assert reg[0]["файл сертификата"].endswith(f.name)
    for field in ("Норма:", "Официальный текст:", "Утверждение:", "Данные:"):
        assert field in h, f"в шапке нет поля {field}"
    lines = re.findall(r"Официальный текст:[^\n]*", h)
    line = lines[0]
    paths = [ROOT / x.rstrip(".,;)") for ln in lines for x in re.findall(r"(?:sources|vendor)/[^\s,;()]+", ln)]
    assert paths and line.split(":", 1)[1].strip().startswith(("sources/", "vendor/")), "Официальный текст: должен начинаться с пути sources/... (для методик этапа 12 допустим vendor/...)"
    paths = [x for x in paths if x.suffix]
    for path in paths:
        assert path.exists(), f"нет файла {path}"
    text = " ".join(norm(path.read_text(encoding="utf-8")) for path in paths)
    # прочие выписки (forma_*, sk_*, nk_*, koap_*, tablica_*) могут быть из любого файла sources/, названного в шапке или в файле
    extra = {ROOT / x.rstrip(".,;)") for x in re.findall(r"(?:sources|vendor)/[^\s,;()]+", h + t)} - set(paths)
    extra = [x for x in extra if x.suffix and x.exists()]
    text_all = text + " " + " ".join(norm(x.read_text(encoding="utf-8")) for x in extra)
    src = re.search(r"(?:sources|vendor)/\S+", line)
    vyp = re.findall(r'def vypiska\w*\s*:\s*String\s*:=\s*"((?:[^"\\]|\\.)*)"', t)
    assert vyp, "нет ни одной выписки def vypiska... : String"
    prochie = re.findall(r'def (?:forma|sk|nk|koap|tablica)\w*\s*:\s*String\s*:=\s*"((?:[^"\\]|\\.)*)"', t)
    for v in prochie:
        assert norm(v) in text_all or norm(v) in vse_istochniki(), f"выписка forma_/sk_/nk_/koap_/tablica_ не найдена дословно в sources/: {v[:80]}"
    for v in vyp:
        assert norm(v) in text, f"выписка не найдена дословно в {src.group(0)}: {v[:80]}"
    assert re.search(r"(?m)^theorem ", t), "нет ни одной теоремы"
    assert "sorry" not in t
