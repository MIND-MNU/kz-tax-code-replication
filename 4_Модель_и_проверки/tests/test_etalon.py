"""Прогон эталонных случаев tests/etalon/*.yaml (12.T10а): вход -> ожидаемые строки формы через ядро nk/."""
import importlib
import pathlib

import pytest
import yaml

DIR = pathlib.Path(__file__).parent / "etalon"
REQUIRED = ("id", "форма", "период", "редакция_нк", "источник", "функция", "вход", "ожидаемо")
FORMS = {"100", "200", "220", "300", "910", "913", "920"}


def load_cases(directory=DIR):
    cases = []
    for f in sorted(pathlib.Path(directory).glob("*.yaml")):
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or []
        for c in (data if isinstance(data, list) else [data]):
            c["_файл"] = f.name
            cases.append(c)
    return cases


def check_case(c):
    """Проверка полей случая; возвращает список ошибок."""
    errs = [f"нет поля {k}" for k in REQUIRED if k not in c]
    if errs:
        return errs
    src = c["источник"] or {}
    if not (isinstance(src, dict) and src.get("url") and src.get("дата_обращения")):
        errs.append("источник без url или даты обращения")
    if str(c["форма"]).replace("ФНО", "").strip() not in FORMS:
        errs.append("форма не из списка")
    if str(c["редакция_нк"]) not in ("2025", "2017"):
        errs.append("редакция_нк не 2025 и не 2017")
    if ":" not in str(c["функция"]):
        errs.append("функция не вида модуль:имя")
    return errs


def _build(spec):
    """Объект для входа: {"сборка": "модуль:Фабрика", "арг": {...}} -> Фабрика(**арг); вложенные сборки собираются рекурсивно."""
    if isinstance(spec, dict) and "сборка" in spec:
        mod, _, name = spec["сборка"].partition(":")
        kwargs = {k: _build(v) for k, v in (spec.get("арг") or {}).items()}
        return getattr(importlib.import_module(mod), name)(**kwargs)
    return spec


def run_case(c):
    mod, _, name = c["функция"].partition(":")
    kwargs = {k: _build(v) for k, v in c["вход"].items()}
    res = getattr(importlib.import_module(mod), name)(**kwargs)
    if c.get("поле"):
        res = res[c["поле"]] if isinstance(res, dict) else getattr(res, c["поле"])
    return res


def compare(c):
    got, exp = run_case(c), c["ожидаемо"]
    if isinstance(exp, (int, float)):
        if not isinstance(got, (int, float)):
            return False, got
        return abs(got - exp) <= c.get("допуск", 0.5), got
    return got == exp, got


CASES = load_cases()
CASES_2025 = [c for c in CASES if str(c.get("редакция_нк")) != "2017"]
CASES_2017 = [c for c in CASES if str(c.get("редакция_нк")) == "2017"]


def test_unique_ids_and_sources():
    ids = [c.get("id") for c in CASES]
    assert len(ids) == len(set(ids))
    for c in CASES:
        assert not check_case(c), (c.get("id"), check_case(c))


@pytest.mark.parametrize("c", CASES_2025, ids=[str(c.get("id")) for c in CASES_2025])
def test_case(c):
    ok, got = compare(c)
    assert ok, f"{c['id']}: модель {got}, пример {c['ожидаемо']} ({c['источник']['url']})"


@pytest.mark.parametrize("c", CASES_2017, ids=[str(c.get("id")) for c in CASES_2017])
def test_case_2017_mechanics(c):
    """Случаи по НК 2017: отдельный счёт, в сводный счёт модели (редакция 2025) не входят; релевантны после сверки норм (12.T10б)."""
    ok, got = compare(c)
    assert ok, f"{c['id']}: модель {got}, пример {c['ожидаемо']} ({c['источник']['url']})"


def test_object_input_and_nonnumeric_result():
    """kpn_year требует LossBook: задаётся полем сборка; нечисловой результат даёт расхождение, не TypeError."""
    c = {"функция": "nk.kpn.core:kpn_year", "поле": "kpn", "ожидаемо": 20,
         "вход": {"cgd": 100, "deductions": 0, "reduction_337": 0, "book": {"сборка": "nk.kpn.core:LossBook"}}}
    assert compare(c)[0]
    c2 = dict(c, функция="nk.kpn.core:rate", вход={"activity": "other", "year": 2026}, ожидаемо="a")
    c2.pop("поле")
    assert compare(c2)[0] is False
    c3 = dict(c2, ожидаемо=5)
    c3["функция"] = "tests.test_etalon:_none"
    assert compare(c3) == (False, None)


def _none(**kw):
    return None


def test_runner_on_synthetic_case(tmp_path):
    """Сам прогон проверяется на синтетическом случае (не пример КГД, в README не входит)."""
    case = {"id": "synt-1", "форма": "100", "период": "2026", "редакция_нк": "2025",
            "источник": {"url": "https://example.invalid/", "дата_обращения": "2026-12-07"},
            "функция": "nk.kpn.core:kpn_at_source", "вход": {"income": 10000000}, "ожидаемо": 1500000}
    (tmp_path / "a.yaml").write_text(yaml.safe_dump([case], allow_unicode=True), encoding="utf-8")
    loaded = load_cases(tmp_path)
    assert len(loaded) == 1 and not check_case(loaded[0]) and compare(loaded[0])[0]
    bad = dict(case, источник={"url": ""}, ожидаемо=1)
    assert check_case(bad) and not compare(bad)[0]
