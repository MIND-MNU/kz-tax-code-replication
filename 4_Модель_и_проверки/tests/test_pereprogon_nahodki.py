"""Файлы находок перепрогона (О-2, О-3, раздел 8.3 docs/v4/metodika_predlozheniya_2026-12-10.md).

По всем файлам docs/v5/pereprogon/<исполнитель>/<номер>.csv (и obrazec/): итог из закрытого списка; каждый вызов строки
«число» идёт через обёртку yavno (tools/pereprogon_yavno.py: падает, если параметр с умолчанием не передан явно); при
«держится» результат равен числу записи, числу сертификата и числу отчёта; числа «по записи» и «по сертификату» есть в тексте
записи и сертификата; цитаты входят в sources; протокол поиска равен выдаче tools/pereprogon_poisk.py; у записи со словами
«не определено», «не названо», «нет исключения» есть строка «поиск». Проверки: tools/pereprogon_lib.py::check_nahodka.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import pereprogon_lib as L  # noqa: E402
import pereprogon_yavno as Y  # noqa: E402

FILES = L.unit_files("nahodka") + L.unit_files("otchet")


@pytest.mark.parametrize("path", FILES or [None], ids=[f"{p.parent.name}/{p.name}" for p in FILES] or ["net_faylov"])
def test_nahodka(path):
    if path is None:
        pytest.skip("файлов находок пока нет")
    errs = L.check_nahodka(path)
    if f"{path.parent.name}/{path.name}" in CHISLO_POLEY_ISKLYUCHENIYA:     # ждёт доработки исполнителем
        errs = [e for e in errs if "поле с запятой возьми в двойные кавычки" not in e]
    assert not errs, f"{path.relative_to(ROOT)}:\n  " + "\n  ".join(errs)


def test_yavno():
    import nk.kpn2.cfc_profit as m
    f = m.single_cfc_profit
    with pytest.raises(Y.NeYavno) as e:
        Y.yavno(f, 10_000_000, "reductions_and_losses", loss_prev_two_periods=6_000_000, haven_registered=True)
    assert "не переданы явно" in str(e.value)
    miss = Y.ne_peredany(f, (10_000_000, "reductions_and_losses"), {})
    # было: список из четырёх параметров; правка ядра p21 (НК ст. 334, 335 п. 2, 5, 11) добавила параметры-факты с умолчаниями
    NOVYE = {"loss_in_two_prior_periods": True, "loss_not_used_before": True, "loss_statements_available": True, "loss_own_cfc": True,
             "reductions_documented": True, "passive_share_documented": True, "reading_335_3": "A", "resident_has_haven_cfc": False,
             "exempt_334": False, "exemption_documents": True}
    assert miss == ["reductions_u", "loss_prev_two_periods", "passive_share", "haven_registered"] + list(NOVYE)
    assert Y.yavno(f, 10_000_000, "reductions_and_losses", reductions_u=0, loss_prev_two_periods=6_000_000,
                   passive_share=None, haven_registered=False, **NOVYE) == f(10_000_000, "reductions_and_losses", loss_prev_two_periods=6_000_000)


def test_poisk_protokol():
    s = __import__("pereprogon_poisk").stroka("льготным налогообложением | ")
    assert s.startswith("рус «льготным налогообложением»:") and "статьи:" in s


CALL = "(yavno(nk.subsoil.in_kind.year_settlement_due, 2026, reading_170='A') - date(2027, 2, 25)).days"


def _nah(tmp_path, head, rows):
    p = tmp_path / L.unit_filename(dict(head).get("находка") or dict(head)["отчёт"])
    L.write_unit_file(p, head, L.NAHODKA_COLS, rows)
    return p


HEAD = [("находка", "Н2-4-32"), ("реестр", "docs/v2/nahodki.md:310"), ("сертификат", "lean/Certificates/nahodki/N2_4_32.lean"),
        ("прочитано", "sources/nk/st_0818.txt:30"), ("переходные", "поиск «статьи 818» по ст. 828-848: 0 мест"), ("итог", "держится")]
ROW = {"вид": "число", "что": "дни", "вызов": CALL, "по записи": "46", "по сертификату": "46"}
READ = {"вид": "прочитано", "источник": "sources/nk/st_0818.txt:30"}


def test_proverka_nahodki_lovit_oshibki(tmp_path):
    assert L.check_nahodka(_nah(tmp_path, HEAD, [ROW, READ, KAZ] + READ_ALL)) == []
    cases = [
        ([dict(ROW, вызов="nk.subsoil.in_kind.year_settlement_due(2026)")], "не через обёртку"),
        ([dict(ROW, вызов="(yavno(nk.subsoil.in_kind.year_settlement_due, 2026) - date(2027, 2, 25)).days")], "не переданы явно"),
        ([dict(ROW, **{"по записи": "47"})], "нет в записи"),
        ([dict(ROW, **{"по сертификату": "45"})], "нет в числовых литералах кода сертификата"),
        ([ROW], "прочитано"),
        ([dict(ROW, вид="пример")], "вне списка"),
        ([READ], "нет ни одной строки «число»"),
        ([ROW, READ, {"вид": "поиск", "что": "льготным налогообложением | ", "примечание": "рус: 0"}], "не равен выдаче"),
    ]
    for rows, frag in cases:
        errs = L.check_nahodka(_nah(tmp_path, HEAD, rows))
        assert any(frag in e for e in errs), (rows, errs)
    errs = L.check_nahodka(_nah(tmp_path, [h if h[0] != "итог" else ("итог", "подтверждено") for h in HEAD], [ROW, READ]))
    assert any("вне списка" in e for e in errs)
    errs = L.check_nahodka(_nah(tmp_path, [h if h[0] != "итог" else ("итог", "число не воспроизводится") for h in HEAD]
                                + [("примечание", "x")], [ROW, READ]))
    assert any("не воспроизводится" in e for e in errs)


def test_rashozhdenie_s_sertifikatom(tmp_path):
    """«По записи» сходится (46), «по сертификату» нет (44 есть в литералах сертификата): итог «число не воспроизводится»
    проходит, «держится» нет."""
    row = dict(ROW, **{"по сертификату": "44"})
    ne_vosp = [h if h[0] != "итог" else ("итог", "число не воспроизводится") for h in HEAD] + [("примечание", "сертификат 44")]
    assert L.check_nahodka(_nah(tmp_path, ne_vosp, [row, READ, KAZ] + READ_ALL)) == []
    errs = L.check_nahodka(_nah(tmp_path, HEAD, [row, READ, KAZ] + READ_ALL))
    assert any("итог «держится», но вызов дал 46, по сертификату 44" in e for e in errs), errs


def test_chislo_poley_v_kazhdoi_stroke(tmp_path):
    """Запятая без кавычек во второй строке данных (не в первой): проверка ловит строку с её номером в файле; поле с
    переносом строки в кавычках и пустая строка ошибкой не считаются."""
    p = _nah(tmp_path, HEAD, [ROW, READ, KAZ] + READ_ALL)
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    perv = len(HEAD) + 1                                   # индекс первой строки данных (после шапки и заголовка CSV)
    lines.insert(perv + 1, "прочитано,,,,,,sources/nk/st_0818.txt:30,,целиком, без кавычек\n")
    lines.insert(perv + 3, '\nпрочитано,,,,,,sources/nk/st_0818.txt:30,,"две\nстроки, в кавычках"\n')
    p.write_text("".join(lines), encoding="utf-8")
    nomer = perv + 2
    ozhid = f"строка {nomer}: полей 10, должно быть 9: поле с запятой возьми в двойные кавычки"
    assert L.check_chislo_poley(p) == [ozhid]
    assert ozhid in L.check_nahodka(p)
    lines.insert(perv + 1, "прочитано,,sources/nk/st_0818.txt:30\n")
    p.write_text("".join(lines), encoding="utf-8")
    assert L.check_chislo_poley(p) == [f"строка {nomer}: полей 3, должно быть 9: поле с запятой возьми в двойные кавычки",
                                       ozhid.replace(f"строка {nomer}", f"строка {nomer + 1}")]


# Файлы с битыми строками, которые не починены программой (ждёт доработки исполнителем).
CHISLO_POLEY_ISKLYUCHENIYA = set()


def test_chislo_poley_vo_vseh_failah():
    """Во всех файлах исполнителей docs/v5/pereprogon/[1-8]/*.csv (кроме vremya.csv) у каждой строки данных столько полей,
    сколько в заголовке. Файлы аудиторов audit*/ не проверяются: в них только строки шапки «# ключ: значение», без CSV."""
    plohie = {}
    for f in sorted(L.PP.glob("[1-8]/*.csv")):
        if f.name == "vremya.csv" or f"{f.parent.name}/{f.name}" in CHISLO_POLEY_ISKLYUCHENIYA:
            continue
        errs = L.check_chislo_poley(f)
        if errs:
            plohie[f"{f.parent.name}/{f.name}"] = errs
    assert not plohie, "\n".join(f"{k}: {'; '.join(v)}" for k, v in plohie.items())


def test_proverka_otcheta(tmp_path):
    head = [("отчёт", "reports/v3/itog.md"), ("прочитано", "sources/nk/st_0818.txt:30"), ("итог", "держится")]
    ok = dict(ROW, **{"по сертификату": "", "по отчёту": "46 docs/v2/nahodki.md:311"})
    assert L.check_nahodka(_nah(tmp_path, head, [ok, READ])) == []
    errs = L.check_nahodka(_nah(tmp_path, head, [dict(ok, **{"по отчёту": "46 docs/v2/nahodki.md:310"}), READ]))
    assert any("нет в docs/v2/nahodki.md:310" in e for e in errs), errs


# ---------- версия 2, изменение 4: условия, казахский текст, поиск, вес строк ----------
READ_ALL = [{"вид": "прочитано", "источник": "sources/nk/st_0818.txt:2-38", "примечание": "целиком"},
            {"вид": "прочитано", "источник": "sources/nk/st_0755.txt:2-9", "примечание": "отсылка из п. 8"}]
KAZ = {"вид": "каз", "что": "п. 8", "источник": "sources/nk2025_kaz.txt:17675",
       "цитата": "күнтізбелік он күннен кешіктірілмейтін мерзімде"}


def test_nahodka_v2_chtenie_kaz(tmp_path):
    """Полный файл находки проходит; без «каз», без чтения статьи целиком, с казахской цитатой мимо строки: ошибки."""
    assert L.check_nahodka(_nah(tmp_path, HEAD, [ROW, READ, KAZ] + READ_ALL)) == []
    errs = L.check_nahodka(_nah(tmp_path, HEAD, [ROW, READ] + READ_ALL))
    assert any("нет строки «каз»" in e for e in errs)
    errs = L.check_nahodka(_nah(tmp_path, HEAD, [ROW, READ, KAZ]))
    assert any("не прочитан целиком файл статьи sources/nk/st_0818.txt" in e and "нет строк 2-29, 31-38" in e for e in errs), errs
    assert not any("st_0755" in e for e in errs), errs          # п. 8 со ссылкой на ст. 755 не цитируется: отсылка не нужна
    cit = {"вид": "цитата", "что": "п. 8", "источник": "sources/nk/st_0818.txt:35",
           "цитата": "предусмотренными статьей 755 настоящего Кодекса"}
    errs = L.check_nahodka(_nah(tmp_path, HEAD, [ROW, READ, KAZ, cit, READ_ALL[0]]))
    assert any("st_0755.txt (отсылка из НК ст. 818, строки 35-35" in e for e in errs), errs
    assert L.check_nahodka(_nah(tmp_path, HEAD, [ROW, READ, KAZ, cit] + READ_ALL)) == []
    errs = L.check_nahodka(_nah(tmp_path, HEAD, [ROW, READ, dict(KAZ, источник="sources/nk2025_kaz.txt:17674")] + READ_ALL))
    assert any("«каз»: цитата не входит" in e for e in errs)


def test_nahodka_v2_soderzhatelnost(tmp_path):
    """«Держится» без содержательной строки «число»: X - X, X * False, «X and 46», «вне ядра»: ошибка."""
    for bad in ["(yavno(nk.subsoil.in_kind.year_settlement_due, 2026, reading_170='A') - "
                "yavno(nk.subsoil.in_kind.year_settlement_due, 2026, reading_170='A')).days + 46",
                "46 + 0 * yavno(nk.subsoil.in_kind.year_settlement_due, 2026, reading_170='A').day",
                "yavno(nk.subsoil.in_kind.year_settlement_due, 2026, reading_170='A') and 46",
                "46 if yavno(nk.subsoil.in_kind.year_settlement_due, 2026, reading_170='A') else 46"]:
        errs = L.check_nahodka(_nah(tmp_path, HEAD, [dict(ROW, вызов=bad), READ, KAZ] + READ_ALL))
        assert any("нет ни одной содержательной строки" in e for e in errs), (bad, errs)
    errs = L.check_nahodka(_nah(tmp_path, HEAD, [dict(ROW, вызов="вне ядра: 46 дней"), READ, KAZ] + READ_ALL))
    assert any("нет ни одной содержательной строки" in e for e in errs)
    assert L.soderzhatelnyi(CALL, 46) and not L.soderzhatelnyi("yavno(max, 1, 2)", 2)


def test_nahodka_v2_uslovie_poisk_itogi(tmp_path):
    """Строка «условие» с весом «меняет вывод» и «названо в записи: нет» требует итога «условие не названо»; «меняет число»
    и «общее условие» это уточнения (итог «держится», счётчик в шапке); поиск с пустой казахской основой: ошибка;
    «опровергается частично» без цитаты: ошибка."""
    usl = {"вид": "условие", "что": "названо в записи: нет; вес: меняет вывод: передача в 2027 году",
           "источник": "sources/nk/st_0818.txt:30", "цитата": "В срок не позднее десяти календарных дней",
           "вызов": "(yavno(nk.subsoil.in_kind.year_settlement_due, 2027, reading_170='A') - date(2027, 2, 25)).days", "по записи": "46",
           "примечание": "утверждение «срок 46 дней» в 2027 году неверно"}
    base = [ROW, READ, KAZ] + READ_ALL
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [usl]))
    assert any("итог может быть только «условие не названо»" in e for e in errs), errs
    head2 = [h if h[0] != "итог" else ("итог", "условие не названо") for h in HEAD] + [("примечание", "x")]
    assert not any("условие не названо" in e and "может быть" in e for e in L.check_nahodka(_nah(tmp_path, head2, base + [usl])))
    assert L.check_nahodka(_nah(tmp_path, HEAD, base + [dict(usl, что="названо в записи: да; вес: меняет вывод")])) == []
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [dict(usl, что="есть условие")]))
    assert any("названо в записи: да" in e for e in errs)
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [dict(usl, что="названо в записи: нет: передача в 2027 году")]))
    assert any("нет признака «вес" in e for e in errs), errs
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [dict(usl, примечание="")]))
    assert any("«меняет вывод» без примечания" in e for e in errs), errs
    # уточнения: итог «держится», счётчик в шапке обязателен
    for ves in ("меняет число", "общее условие"):
        u = dict(usl, что=f"названо в записи: нет; вес: {ves}: передача в 2027 году")
        errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [u]))
        assert errs and all("# уточнений: 1" in e for e in errs), errs
        assert L.check_nahodka(_nah(tmp_path, HEAD + [("уточнений", "1")], base + [u])) == []
        errs = L.check_nahodka(_nah(tmp_path, head2 + [("уточнений", "1")], base + [u]))
        assert any("без строки «условие» с весом «меняет вывод»" in e for e in errs), errs
    # «названо в записи: да» (в том числе ссылкой на пункт) в счётчик уточнений не идёт
    u = dict(usl, что="названо в записи: да, ссылкой на п. 8; вес: меняет число: передача в 2027 году")
    assert L.check_nahodka(_nah(tmp_path, HEAD, base + [u])) == []
    assert any("# уточнений: 0" in e for e in L.check_nahodka(_nah(tmp_path, HEAD + [("уточнений", "1")], base + [u])))
    p = {"вид": "поиск", "что": "льготным налогообложением | "}
    p["примечание"] = __import__("pereprogon_poisk").stroka(p["что"])
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [p]))
    assert any("нужны обе основы" in e for e in errs)
    head3 = [h if h[0] != "итог" else ("итог", "опровергается частично: фраза о сроке") for h in HEAD] + [("примечание", "x")]
    errs = L.check_nahodka(_nah(tmp_path, head3, base))
    assert any("нет строки «цитата»" in e for e in errs)
    assert not any("вне списка" in e for e in errs)


def test_nahodka_v2_poisk_slova_i_chislo_slovami():
    assert L.POISK_RE.search("ст. 99 не содержит правила объединения")
    assert L.POISK_RE.search("исключений для них нет")
    assert L.POISK_RE.search("проверить, есть ли оно в ст. 14")
    assert not L.POISK_RE.search("налог уплачивается в срок")
    assert L.normy_zapisi("## Н-1. x\nНорма: НК ст. 99 п. 4 пп. 2), ст. 101 п. 1 (порог), ст. 503 п. 1.") == [
        ("НК", "99", "4", "2"), ("НК", "101", "1", ""), ("НК", "503", "1", "")]
    assert L.normy_zapisi("## Н2-4-32. Срок (НК ст. 818 п. 7, 8)\nТип: иное.") == [("НК", "818", "7", ""), ("НК", "818", "8", "")]


def test_v21_ispravleniya_proverki():
    """Версия 2.1, исправления проверки: акт «ст. 26 закона об ОСМС»; слово поиска только в предложении о норме и строка
    «# поиск не нужен»; числа сертификата только из кода .lean; ожидаемое-исключение в «условии»."""
    t = "Норма: НК ст. 822 п. 1 (лица по пп. 8) п. 1 ст. 26 закона об ОСМС); закон об ОСМС ст. 27 п. 1; ст. 5 закона о праздниках."
    nb = L.norms_bare(t)
    assert ("ОСМС", "26", "", "") in nb and not any(a == "НК" and s == "26" for a, s, _, _ in nb) and ("ОСМС", "27", "1", "") in nb
    assert not any(s == "5" for _, s, _, _ in nb)
    assert L.poisk_nuzhen("Ст. 99 не содержит правила объединения.", {}) == "не содерж"
    assert L.poisk_nuzhen("Пятый абзац не охвачен счётом примера.", {}) is None
    assert L.poisk_nuzhen("Норма не охвачена.", {"поиск не нужен": ["не охвач: речь о счёте абзацев"]}) is None
    kod = L.lean_kod('/-! 570 900 -/\n-- 123\ndef v : String := "777"\ntheorem t : f 2 = 570900 := by decide\n')
    assert 570900.0 in L.digits_in(kod) and 123.0 not in L.digits_in(kod) and 777.0 not in L.digits_in(kod)
    assert isinstance(L.parse_expected("исключение: ValueError"), L.Isklyuchenie)


def test_v21_pilot2_chislo_v_zagolovke():
    """Н2-10: число 450 000 000 стоит только в заголовке записи: строка «число» его находит (номер находки не считается)."""
    rec = {n: t for n, f, ln, t in L.findings(with_snyatye=True)}["Н2-10"]
    body = __import__("re").sub(r"^\s*#+\s*[\w.\-]+\.?\s*", "", rec, count=1)
    assert 450000000.0 in L.digits_in(body) and 2.0 not in L.digits_in(body.split("\n")[0][:12])


def test_v22_varianty(tmp_path, monkeypatch):
    """Версия 2.2: запись с вариантами прочтения требует строк «вариант» на каждый; вариант с числом записи, не выводимый из
    текста, даёт итог «вариант не выводится из текста»."""
    assert L.varianty_zapisi("по варианту А 0, по варианту Б 5") == ["А", "Б"]
    assert L.varianty_zapisi("развилка Р4.Б28-1") == ["А", "Б"] and L.varianty_zapisi("См. Р-16.") == ["А", "Б"]
    assert L.varianty_zapisi("Рост налога 5%") == [] and L.varianty_zapisi("вариант В тоже") == ["А", "Б", "В"]
    fnd = [(n, f, ln, t) for n, f, ln, t in L.findings(with_snyatye=True)]
    rec = [x for x in fnd if x[0] == "Н2-4-32"][0]
    monkeypatch.setattr(L, "findings", lambda with_snyatye=False: [x if x[0] != "Н2-4-32" else
                                                                   (x[0], x[1], x[2], x[3] + "\nПо варианту Б срок другой.") for x in fnd])
    base = [ROW, READ, KAZ] + READ_ALL
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base))
    assert any("нужна строка «вариант» на каждый, нет А, Б" in e for e in errs), errs
    va = {"вид": "вариант", "что": "А; число записи: да; выводится из текста: да", "источник": "sources/nk/st_0818.txt:30",
          "цитата": "В срок не позднее десяти календарных дней", "примечание": "срок п. 8 по букве"}
    vb = dict(va, что="Б; число записи: нет; выводится из текста: только частично: без переноса")
    assert L.check_nahodka(_nah(tmp_path, HEAD, base + [va, vb])) == []
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [dict(va, что="А; число записи: да; выводится из текста: нет"), vb]))
    assert any("итог «вариант не выводится из текста»" in e for e in errs), errs
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [dict(va, примечание=""), dict(vb, что="Б: да")]))
    assert any("без примечания" in e for e in errs) and any("столбец «что» = «<буква>" in e for e in errs), errs
    assert rec


def test_v22_stati_vne_zapisi(tmp_path, monkeypatch):
    """Версия 2.2: статья из «источника» строки «число» или «условие» читается целиком; экономическая фраза записи требует
    строки «число» со «сравнение:»."""
    base = [ROW, READ, KAZ] + READ_ALL
    st = {"вид": "условие", "что": "названо в записи: да; вес: меняет число: перенос срока", "источник": "sources/nk/st_0064.txt:7",
          "цитата": "ближайший следующий за таким днем рабочий день", "вызов": "вне ядра: перенос", "по записи": "46"}
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [st]))
    assert any("st_0064.txt (источник строки «число» или «условие»" in e for e in errs), errs
    n64 = len((ROOT / "sources/nk/st_0064.txt").read_text(encoding="utf-8").splitlines())
    assert L.check_nahodka(_nah(tmp_path, HEAD, base + [st, {"вид": "прочитано", "источник": f"sources/nk/st_0064.txt:2-{n64}"}])) == []
    fnd = list(L.findings(with_snyatye=True))
    monkeypatch.setattr(L, "findings", lambda with_snyatye=False: [x if x[0] != "Н2-4-32" else
                                                                   (x[0], x[1], x[2], x[3] + "\nСтимул платить позже.") for x in fnd])
    errs = L.check_nahodka(_nah(tmp_path, HEAD, base))
    assert any("экономическое утверждение («Стимул»)" in e for e in errs), errs
    assert L.check_nahodka(_nah(tmp_path, HEAD, base + [dict(ROW, что="сравнение: срок п. 7 против п. 8")])) == []


def test_v22_melochi(tmp_path):
    """Версия 2.2: число записи сравнивается с точностью записи; «# переходные» обязательна при годе в записи; статья из
    таблиц засчитывается строкой «таблица, строки по поиску»."""
    assert L.same_tochnost(9002.4, 9002, "9002") and not L.same_tochnost(9002.6, 9002, "9002")
    assert L.same_tochnost(0.14, 0.1, "0,1") and not L.same_tochnost(0.16, 0.1, "0,1")
    errs = L.check_nahodka(_nah(tmp_path, [h for h in HEAD if h[0] != "переходные"], [ROW, READ, KAZ] + READ_ALL))
    assert any("строка шапки «# переходные" in e for e in errs), errs
    have = L.prochitano_po_failam(["sources/nk/st_0639.txt:464-470: таблица, строки по поиску «зола»"])
    assert L.nepokrytye("sources/nk/st_0639.txt", have["sources/nk/st_0639.txt"]) == ""
    have = L.prochitano_po_failam(["sources/nk/st_0818.txt:2-5: таблица, строки по поиску «нефть»"])
    assert L.nepokrytye("sources/nk/st_0818.txt", have["sources/nk/st_0818.txt"]) != ""


def test_obnovlenie_ne_trebuet_strok(tmp_path, monkeypatch):
    """Абзац «Обновление (перепроверка ...)», вставленный в реестр после перепрогона, пересказывает итог самого файла находки:
    слова отсутствия, даты, варианты и экономические слова в нём строк «поиск», «вариант», «сравнение» и шапки не требуют;
    тот же текст в теле записи требует. Число из абзаца «Обновление» засчитывается как число записи."""
    fnd = list(L.findings(with_snyatye=True))
    abz = "Стимул платить позже, норма о переносе не названа, по варианту Б срок другой (01.01.2027), прежде 47 дней."
    base = [ROW, READ, KAZ] + READ_ALL
    for prefix, ok in (("Обновление (перепроверка 10.12.2026, docs/v5/pereprogon/1/Н2-4-32.csv): ", True), ("", False)):
        monkeypatch.setattr(L, "findings", lambda with_snyatye=False, prefix=prefix: [
            x if x[0] != "Н2-4-32" else (x[0], x[1], x[2], x[3] + "\n" + prefix + abz) for x in fnd])
        errs = L.check_nahodka(_nah(tmp_path, HEAD, base))
        assert (errs == []) == ok, (prefix, errs)
        if ok:
            errs = L.check_nahodka(_nah(tmp_path, HEAD, base + [dict(ROW, **{"по записи": "47", "по сертификату": ""})]))
            assert not any("числа 47 нет в записи" in e for e in errs), errs


def test_svereno_na_kommite(tmp_path):
    """«# сверено на коммите»: число «по сертификату», которого после правки сертификата по итогу файла в коде уже нет,
    сверяется с кодом сертификата на названном коммите; выдуманное число и неизвестный коммит дают ошибку."""
    src = ROOT / "docs/v5/pereprogon/2/Н3.2-9.csv"
    text = src.read_text(encoding="utf-8")
    assert "# сверено на коммите: 029115b3" in text and ",18480000," in text
    p = tmp_path / src.name
    p.write_text(text, encoding="utf-8")
    assert L.check_nahodka(p) == []
    p.write_text(text.replace(",18480000,", ",18480001,"), encoding="utf-8")
    assert any("числа 18480001 нет в числовых литералах кода сертификата" in e for e in L.check_nahodka(p))
    p.write_text("\n".join(ln for ln in text.split("\n") if not ln.startswith("# сверено на коммите")), encoding="utf-8")
    assert any("числа 18480000 нет в числовых литералах кода сертификата" in e for e in L.check_nahodka(p))
    p.write_text(text.replace("# сверено на коммите: 029115b3", "# сверено на коммите: 0123456789abc"), encoding="utf-8")
    assert any("коммита нет в репозитории" in e for e in L.check_nahodka(p))
