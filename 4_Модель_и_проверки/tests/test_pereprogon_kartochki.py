"""Карточки условий функций перепрогона (О-1, раздел 8.3 docs/v4/metodika_predlozheniya_2026-12-10.md).

По всем карточкам docs/v5/pereprogon/<исполнитель>/<модуль>__<функция>.csv и docs/v5/pereprogon/obrazec/: цитата входит в
названные строки sources (нормализация tests/test_sertifikaty.py::norm); оба вызова исполняются (ошибка вызова показывается);
«совпало»: каждый результат равен ожидаемому и два результата различны; «расхождение», «не закодировано», «на вызывающем»:
примечание непусто и хотя бы один вызов расходится с ожидаемым; «развилка», «без вызова»: примечание непусто; итог вне
списка: падение. Проверки: tools/pereprogon_lib.py::check_kartochka.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import pereprogon_lib as L  # noqa: E402

FILES = L.unit_files("kartochka")
# Карточки функций, исправленных правками ядра. Перечень docs/v5/pereprogon/POSLE_YADRA.csv (tools/pereprogon_posle_yadra.py)
# называет по каждой карточке запись правки (docs/v5/yadro/*.md) и статус. «Ждёт обновления»: карточка описывает прежний код
# (её строки «расхождение» теперь совпадают с нормой, новые параметры не покрыты), проверка по ней xfail. Остальные карточки
# («обновлена» узким перепрогоном, «не затронута») обязаны проходить проверку.
POSLE_PATH = ROOT / "docs" / "v5" / "pereprogon" / "POSLE_YADRA.csv"


def _posle():
    import csv
    if not POSLE_PATH.exists():
        return {}
    with open(POSLE_PATH, encoding="utf-8") as fh:
        return {r["карточка"]: r for r in csv.DictReader(fh)}


POSLE = _posle()


@pytest.mark.parametrize("path", FILES or [None], ids=[f"{p.parent.name}/{p.name}" for p in FILES] or ["net_kartochek"])
def test_kartochka(path):
    if path is None:
        pytest.skip("карточек пока нет")
    errs = L.check_kartochka(path)
    st = POSLE.get(str(path.relative_to(ROOT)), {})
    if errs and st.get("статус") == "ждёт обновления" and st.get("запись правки ядра"):
        pytest.xfail(f"функция исправлена правкой ядра ({st['запись правки ядра']}), карточка ждёт обновления")
    assert not errs, f"{path.relative_to(ROOT)}:\n  " + "\n  ".join(errs)


def test_perechen_posle_yadra():
    """Перечень статуса карточек после правки ядра: каждая карточка в перечне; у каждой «ждёт обновления» названа существующая
    запись правки ядра; статусы из списка."""
    if not FILES:
        pytest.skip("карточек пока нет")
    assert POSLE, "нет docs/v5/pereprogon/POSLE_YADRA.csv"
    net = [str(p.relative_to(ROOT)) for p in FILES if str(p.relative_to(ROOT)) not in POSLE]
    assert not net, "карточки вне перечня (пересобрать tools/pereprogon_posle_yadra.py): " + ", ".join(net[:10])
    for rel, r in POSLE.items():
        assert r["статус"] in ("обновлена", "не затронута", "ждёт обновления"), rel
        if r["статус"] == "ждёт обновления":
            zap = [z for z in r["запись правки ядра"].split("; ") if z]
            assert zap and all((ROOT / z).exists() for z in zap), f"{rel}: нет записи правки ядра"


def _tmp(tmp_path, rows, head=None):
    uid = "nk/kpn/deduct_general.py::general_deduction"
    p = tmp_path / L.unit_filename(uid)
    L.write_unit_file(p, head or [("единица", uid), ("прочитано", "sources/nk/st_0257.txt:6 (п. 4)")], L.KARTOCHKA_COLS, rows)
    return p


BASE = {"норма": "НК ст. 257 п. 4", "цитата": "при наличии документов, подтверждающих такие расходы",
        "sources": "sources/nk/st_0257.txt:6", "вид условия": "документ",
        "вызов выполнено": "f(100, True, True, False)", "ожидаемое выполнено": "100",
        "вызов не выполнено": "f(100, False, True, False)", "ожидаемое не выполнено": "0", "итог": "совпало", "примечание": ""}


def test_proverka_lovit_oshibki(tmp_path):
    """Сама проверка: верная строка проходит; неверная цитата, неверное ожидаемое, условие без влияния, итог вне списка,
    расхождение без примечания и упавший вызов дают ошибку."""
    errs0 = L.check_kartochka(_tmp(tmp_path, [BASE]))
    assert [e for e in errs0 if e.startswith("строка")] == [], errs0   # строчные проверки; покрытие версии 2 проверяют тесты ниже
    cases = [
        (dict(BASE, цитата="при наличии договора"), "не входит"),
        (dict(BASE, **{"ожидаемое выполнено": "99"}), "ожидалось"),
        (dict(BASE, **{"вызов не выполнено": "f(100, True, True, False)", "ожидаемое не выполнено": "100"}), "не влияет"),
        (dict(BASE, итог="подтверждено"), "вне списка"),
        (dict(BASE, итог="расхождение"), "без примечания"),
        (dict(BASE, итог="расхождение", примечание="x"), "не воспроизводится"),
        (dict(BASE, **{"вызов выполнено": "f(100)"}), "вызов упал"),
        (dict(BASE, **{"вызов выполнено": "open('x')"}), "запрещённое"),
        (dict(BASE, sources="sources/nk/st_0257.txt:999"), "вне файла"),
        (dict(BASE, итог="на вызывающем: "), "вне списка"),
    ]
    for row, frag in cases:
        errs = L.check_kartochka(_tmp(tmp_path, [row]))
        assert any(frag in e for e in errs), (row, errs)


# ---------- версия 2, изменение 1: мутанты (функция-игрушка в самом тесте) ----------
IGRUSHKA = """
def limit(x, cap=100):
    \"\"\"Игрушка: вычет разрешён, если расход не более cap, иначе 0.\"\"\"
    if x > cap:
        return 0
    return x
"""
IGRUSHKA2 = """
LIMIT = 100


def g(x):
    a = x + 10
    b = a * 3
    if x > LIMIT:
        return 0
    return b
"""


def _igrushka(tmp_path, monkeypatch, src=IGRUSHKA, name="limit"):
    """Модуль-игрушка во временной папке (в sys.path); uid в форме «<файл>::<функция>»."""
    import importlib
    import uuid
    mod = "igrushka_" + uuid.uuid4().hex[:8]
    (tmp_path / f"{mod}.py").write_text(src, encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(L, "ROOT", tmp_path)
    importlib.invalidate_caches()
    return f"{mod}.py::{name}"


def _rows(*calls, itog="совпало"):
    return [{"итог": itog, "вызов выполнено": c1, "ожидаемое выполнено": e1, "вызов не выполнено": c2, "ожидаемое не выполнено": e2}
            for c1, e1, c2, e2 in calls]


def test_mutanty_igrushka(tmp_path, monkeypatch):
    """Строка вдали от границы: выживает мутант «> на >=» (граница «не более» не проверена); строка ровно на пределе
    его убивает; оправдание «# мутант выжил» снимает его из счёта."""
    import pereprogon_mutanty as M
    uid = _igrushka(tmp_path, monkeypatch)
    far = _rows(("f(50)", "50", "f(150)", "0"))
    r = M.prigon(uid, far)
    assert r["vsego"] == 4 and r["propusk"] == ""      # > на >=, if на True и на False, константа 0 (умолчание cap=100 не мутируется)
    assert [n for n, _ in r["vyzhili"]] == ["4:7 > на >="]
    r2 = M.prigon(uid, far + _rows(("f(100)", "100", "f(101)", "0")))
    assert r2["vyzhili"] == [] and r2["dolya"] == 1.0
    r3 = M.prigon(uid, far, {"мутант выжил": ["4:7 > на >=: пример"]})
    assert r3["opravdano"] == 1 and r3["vyzhili"] == []
    r4 = M.prigon(uid, _rows(("f(50)", "50", "f(150)", "0"), itog="не закодировано"))
    assert r4["ubito"] == 0, "строки «не закодировано» мутантов не убивают"


def test_mutanty_nol_i_beskonechnyi_cikl(tmp_path, monkeypatch):
    """Функция без сравнений и чисел: 0 мутантов, пропуск с пометкой. Мутант с вечным циклом убивается тайм-аутом."""
    import pereprogon_mutanty as M
    uid = _igrushka(tmp_path, monkeypatch, "def ident(x):\n    return x\n", "ident")
    assert M.prigon(uid, _rows(("f(1)", "1", "f(2)", "2")))["propusk"].startswith("0 мутантов")
    src = "def steps(n):\n    k = 0\n    i = 0\n    while k < n:\n        i += 1\n        if i % 2:\n            k += 1\n    return i\n"
    uid2 = _igrushka(tmp_path, monkeypatch, src, "steps")
    monkeypatch.setattr(M, "TIMEOUT", 0.3)
    r = M.prigon(uid2, _rows(("f(2)", "3", "f(0)", "0")))
    assert r["vsego"] > 0 and not any(n.startswith("6:") and "на False" in n for n, _ in r["vyzhili"])


def test_mutanty_v_proverke_kartochki(tmp_path, monkeypatch):
    """check_mutanty: доля ниже порога даёт ошибку с номером мутанта и строкой кода; при доле не ниже 80 % выживший
    мутант сравнения всё равно ошибка; все убиты: пометка с долей."""
    uid = _igrushka(tmp_path, monkeypatch)
    errs, info = [], []
    L.check_mutanty(uid, {}, _rows(("f(50)", "50", "f(150)", "0")), errs, info)
    assert errs and "убито 3 из 4" in errs[0] and "4:7 > на >=" in errs[0] and "if x > cap" in errs[0]
    errs, info = [], []
    L.check_mutanty(uid, {}, _rows(("f(50)", "50", "f(150)", "0"), ("f(100)", "100", "f(101)", "0")), errs, info)
    assert errs == [] and "убито 4 из 4" in info[0]
    uid2 = _igrushka(tmp_path, monkeypatch, IGRUSHKA2, "g")
    errs, info = [], []
    L.check_mutanty(uid2, {}, _rows(("f(50)", "180", "f(150)", "0")), errs, info)
    assert len(errs) == 1 and "убито 5 из 6" in errs[0] and "выжил мутант сравнения" in errs[0] and "> на >=" in errs[0]


# ---------- версия 2, изменение 2: покрытие параметров, сочетаний и чтения ----------
IGRUSHKA3 = '''
def vychet(x, doc, kind='general'):
    """Игрушка по НК ст. 206 п. 3: вычет не более 100 при документе; вид 'special' без вычета."""
    if kind == 'special':
        return 0
    if doc and x <= 100:
        return x
    return 0
'''


def _uzel(uid):
    import pereprogon_mutanty as M
    return M._uzel(uid)[3]


def test_pokrytie_parametrov_igrushka(tmp_path, monkeypatch):
    """Карточка меняет только x: ошибки по doc и kind, нет сочетания, нет значения kind вне перечня. Полная карточка: чисто.
    «# параметр не условие» снимает параметр."""
    uid = _igrushka(tmp_path, monkeypatch, IGRUSHKA3, "vychet")
    node = _uzel(uid)
    errs = []
    L.check_pokrytie_parametrov(uid, node, {}, _rows(("f(50, True)", "50", "f(150, True)", "0")), errs)
    txt = "\n".join(errs)
    assert "параметр doc:" in txt and "параметр kind:" in txt and "параметр x:" not in txt
    assert "сразу двумя" in txt and "строковый параметр kind" in txt and "'general', 'special'" in txt
    full = _rows(("f(50, True)", "50", "f(150, True)", "0"), ("f(50, True)", "50", "f(50, False)", "0"),
                 ("f(50, True, 'general')", "50", "f(50, True, 'special')", "0"),
                 ("f(50, True)", "50", "f(150, False)", "0"), ("f(50, True, 'general')", "50", "f(50, True, 'other')", "50"))
    errs = []
    L.check_pokrytie_parametrov(uid, node, {}, full, errs)
    assert errs == []
    errs = []
    L.check_pokrytie_parametrov(uid, node, {"параметр не условие": ["kind: вид задаёт вызывающий"]}, full[:2] + full[3:4], errs)
    assert errs == []


def test_f_args_i_otsylki():
    import inspect

    def g(a, b, c=1):
        return a
    ps = list(inspect.signature(g).parameters.values())
    assert L.f_args("f(1, b=2)['x']", ps) == {"a": "1", "b": "2", "c": "=1"}
    assert L.f_args("nk.x.y(1)", ps) is None
    assert L.otsylki("установленного статьей 65 настоящего Кодекса; статьями 273 –285 настоящего Кодекса") == ["65"]
    assert L.otsylki("статьями 440 и 441 настоящего Кодекса") == ["440", "441"]
    assert L.rasshirit_punkty("3-5") == ["3", "4", "5"]


def test_chtenie_celikom(tmp_path):
    """Нормы НК ст. 206 п. 3: нужно прочитать целиком st_0206 и статью-отсылку st_0065 (п. 3 ссылается на ст. 65)."""
    n206 = len((ROOT / "sources/nk/st_0206.txt").read_text(encoding="utf-8").splitlines())
    n65 = len((ROOT / "sources/nk/st_0065.txt").read_text(encoding="utf-8").splitlines())
    norms = [("НК", "206", "3", "")]
    errs = []
    L.check_chtenie(norms, L.prochitano_po_failam(["sources/nk/st_0206.txt:5-6 (п. 3)", "sources/nk/st_0065.txt:8-20 (п. 2)"]), errs)
    assert len(errs) == 2 and "st_0206.txt (НК ст. 206)" in errs[0] and "отсылка из НК ст. 206 п. 3" in errs[1]
    assert "нет строк" in errs[1] and "21-" in errs[1]
    errs = []
    L.check_chtenie(norms, L.prochitano_po_failam([f"sources/nk/st_0206.txt:2-{n206}", f"sources/nk/st_0065.txt:1-{n65}"]), errs)
    assert errs == []


def test_isklyuchenie_ozhidaemoe(tmp_path, monkeypatch):
    """Ожидаемое «исключение: ValueError»: вызов, упавший с этим исключением, равен ожидаемому; не упавший: нет."""
    uid = _igrushka(tmp_path, monkeypatch, "def h(m):\n    if m not in ('a', 'b'):\n        raise ValueError(m)\n    return m\n", "h")
    exp = L.parse_expected("исключение: ValueError")
    assert L.same(L.run_call_exp("f('c')", uid, exp), exp)
    assert not L.same(L.run_call_exp("f('a')", uid, exp), exp)


# ---------- версия 2, изменение 3: запрет пустой «служебной» ----------
IGRUSHKA4 = '''"""Игрушка: счёт рабочих дней по закону о праздниках."""


def shift(d, reading='two'):
    """Сдвиг дня: при 'one' на один, при 'two' на два."""
    return d + (1 if reading == 'one' else 2)


def helper(x):
    return x + 1
'''


def _check_sl(uid, rows, head=None):
    import pereprogon_mutanty as M
    mod, _, _, node = M._uzel(uid)
    errs = []
    L.check_sluzhebnaya(uid, node, mod.__doc__ or "", rows, errs, L.ne_usloviya(head or {}))
    return errs


def test_sluzhebnaya_zapret_igrushka(tmp_path, monkeypatch):
    """«Служебная» у функции с переключателем и законом в докстринге модуля: ошибка; нужна «развилка» по reading с разными
    результатами. Функция без нормы, но с вызывающим с нормой: тоже ошибка и не меньше трёх строк с вызовами."""
    uid = _igrushka(tmp_path, monkeypatch, IGRUSHKA4, "shift")
    sl = [{"итог": "служебная: сдвиг дня", "примечание": "x"}]
    errs = _check_sl(uid, sl)
    assert any("«служебная» нельзя" in e and "закон" in e and "переключатель reading" in e for e in errs)
    assert any("переключатель reading: нет строки «развилка»" in e for e in errs)
    razv = _rows(("f(1, 'one')", "2", "f(1, 'two')", "3"), itog="развилка")
    ok = _rows(("f(1, 'one')", "2", "f(2, 'one')", "3"), ("f(1, 'two')", "3", "f(5, 'two')", "7")) + razv
    assert _check_sl(uid, ok) == []
    same_res = _rows(("f(1, 'one')", "2", "f(1, 'one')", "2"), itog="развилка")
    assert any("переключатель reading" in e for e in _check_sl(uid, _rows(("f(1)", "3", "f(2)", "4")) * 3 + same_res))
    uid2 = _igrushka(tmp_path, monkeypatch, "def helper(x):\n    return x + 1\n", "helper")
    monkeypatch.setattr(L, "_vyzyvayushchie", lambda: {"helper": ["nk/x.py::main"]})
    assert _check_sl(uid2, [{"итог": "служебная: +1", "примечание": "x"}])
    errs = _check_sl(uid2, _rows(("f(1)", "2", "f(2)", "3")))
    assert any("не меньше трёх строк с вызовами, есть 1" in e for e in errs)
    monkeypatch.setattr(L, "_vyzyvayushchie", lambda: {})
    assert _check_sl(uid2, [{"итог": "служебная: +1", "примечание": "x"}]) == []


# ---------- версия 2, прочие правки ----------
def test_posledniaya_stroka_i_punkty():
    """Последняя часть статьи: без примечания ИЗПИ (st_0091) и заголовка следующего параграфа (st_0443); «п. 3-5»
    раскладывается на пункты; нормы, названные в докстринге не в начале («ст. 357» после «НК ст. 15»), попадают в список."""
    f, parts = L.punkt_lines("НК", "91", "1")
    assert parts[-1][2] == 14, parts
    f, parts = L.punkt_lines("НК", "443", "1")
    assert parts[-1][2] == 15, parts
    assert L.norms_bare("(НК ст. 15 п. 1: ...) КПН 5% (ст. 357 п. 2 пп. 3); с 2027 года") == [("НК", "15", "1", ""), ("НК", "357", "2", "3")]


def test_proverit_propuskaet_ne_edinicy(tmp_path, capsys):
    """--proverit не разбирает файлы без шапки единицы (pilot_vremya.csv и т. п.); лишний столбец от запятой без кавычек: ошибка."""
    import pereprogon_kartochka as K
    (tmp_path / "pilot_vremya.csv").write_text("единица,слой\nН-2,А0\n", encoding="utf-8")
    assert K.proverit(str(tmp_path)) == 0
    assert "пропуск" in capsys.readouterr().out
    p = _tmp(tmp_path, [BASE])
    txt = p.read_text(encoding="utf-8").splitlines()
    txt[-1] = txt[-1] + ",лишнее"
    p.write_text("\n".join(txt) + "\n", encoding="utf-8")
    assert any("полей 11, должно быть 10: поле с запятой возьми в двойные кавычки" in e for e in L.check_kartochka(p))


def test_v21_and_or_itog_srok(tmp_path, monkeypatch):
    """Версия 2.1: выживший мутант «and на or» ошибка, как у сравнений; общий итог карточки: худший итог строк; отсылки только
    из цитируемых пунктов; хвостовые заголовки файла статьи читать не нужно."""
    uid = _igrushka(tmp_path, monkeypatch, "def both(a, b):\n    if a > 0 and b > 0:\n        return 1\n    return 0\n", "both")
    errs, info = [], []
    L.check_mutanty(uid, {}, _rows(("f(1, 1)", "1", "f(0, 0)", "0"), ("f(1, 1)", "1", "f(1, 0)", "0"),
                                   ("f(1, 1)", "1", "f(0, 1)", "0")), errs, info)
    assert errs == [], errs
    import pereprogon_mutanty as M
    monkeypatch.setattr(M, "prigon", lambda *a: {"propusk": "", "vyzhili": [("2:7 and на or", "x.py:2 «if a and b»")], "ubito": 9,
                                                 "vsego": 10, "opravdano": 0, "dolya": 0.9, "sekund": 0.0})
    errs, info = [], []
    L.check_mutanty(uid, {}, _rows(("f(1, 1)", "1", "f(0, 0)", "0")), errs, info)
    assert errs and "and на or" in errs[0] and "and/or" in errs[0], errs
    it = lambda *xs: L.itog_kartochki([{"итог": x} for x in xs])
    assert it("совпало", "развилка") == "развилка" and it("совпало", "не закодировано", "развилка") == "не закодировано"
    assert it("не закодировано", "расхождение", "совпало") == "расхождение" and it("совпало", "на вызывающем: x") == "совпало"


def test_v21_otsylki_iz_citiruemyh_punktov():
    """Отсылка ст. 65 нужна, только если строка цитирует п. 3 ст. 206; хвостовые заголовки файла статьи читать не нужно."""
    n206 = len((ROOT / "sources/nk/st_0206.txt").read_text(encoding="utf-8").splitlines())
    have = L.prochitano_po_failam([f"sources/nk/st_0206.txt:2-{n206}"])
    errs = []
    L.check_chtenie([("НК", "206", "3", "")], have, errs, citaty=["sources/nk/st_0206.txt:2"])
    assert errs == [], errs
    stroka_p3 = next(i + 1 for i, l in enumerate((ROOT / "sources/nk/st_0206.txt").read_text(encoding="utf-8").splitlines())
                     if l.startswith("3. "))
    L.check_chtenie([("НК", "206", "3", "")], have, errs, citaty=[f"sources/nk/st_0206.txt:{stroka_p3}"])
    assert len(errs) == 1 and "st_0065" in errs[0]
    # st_0604: строки 7-8 заголовки следующего раздела, читать не нужно
    lines = (ROOT / "sources/nk/st_0604.txt").read_text(encoding="utf-8").splitlines()
    assert L.nepokrytye("sources/nk/st_0604.txt", set(range(2, L.posledniaya_stroka(lines) + 1))) == ""


def test_v22_podpunkty():
    """Версия 2.2: подпункты названного пункта требуют строк (или «# не условие» со списком подпунктов); пункты статьи вне
    функции требуют строки или «# пункт вне функции»; обещание «строки карточки» в «# прочитано» без строк: ошибка."""
    norms = [("НК", "258", "8", "")]
    rows = [{"норма": "НК ст. 258 п. 8"}]
    errs = []
    L.check_podpunkty(norms, {}, rows, errs)
    assert any("НК ст. 258 п. 8: подпунктов (частей) 2" in e for e in errs) and any("ст. 258 п. 1 (вне пунктов функции)" in e for e in errs)
    head = {"не условие": ["НК ст. 258 п. 8 пп. 2) (вид выплаты без признака)"],
            "пункт вне функции": ["ст. 258 п. 1-7, 9-14: другие виды вычетов"],
            "прочитано": ["sources/nk/st_0258.txt:2-50 (ст. 258 целиком: п. 8 и п. 9 строки карточки)"]}
    errs = []
    L.check_podpunkty(norms, head, rows, errs)
    assert errs == ["«# прочитано» обещает строки карточки по НК ст. 258 п. 9, а строк с этим пунктом нет"], errs


def test_v22_punkt_so_strokami_vne_dokstringa():
    """Пункт вне докстринга, по которому есть строки (он меняет результат): строка на каждый его подпункт."""
    errs = []
    L.check_podpunkty([("НК", "258", "8", "")], {"пункт вне функции": ["ст. 258 п. 1, 3-7, 9-14: другие виды"]},
                      [{"норма": "НК ст. 258 п. 8 пп. 1)"}, {"норма": "НК ст. 258 п. 8 пп. 2)"}, {"норма": "НК ст. 258 п. 2 пп. 1)"}], errs)
    assert len(errs) == 1 and "НК ст. 258 п. 2 (пункт вне докстринга, но со строками): подпунктов (частей) 6" in errs[0], errs
