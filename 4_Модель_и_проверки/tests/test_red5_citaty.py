"""Каждая цитата статьи ред5 в «ёлочках» длиной от четырёх слов есть дословно в текстах sources/
(без учёта регистра, вида кавычек, тире, пробелов и ё/е; пропуск внутри цитаты обозначается «...»).
Исключения перечислены ниже с причиной. Тест введён 13.12.2026 после того, как в 7.14 нашлась
цитата постановления КС № 3, которой в его тексте нет."""
import re
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
F = ROOT / "publikaciya1" / "red5" / "statya_red5.md"
pytestmark = pytest.mark.skipif(not F.exists(), reason="статья ред5 ещё не собрана")

# не цитаты из актов либо цитаты внешних страниц, сверенные вручную
ISKLYUCHENIYA = {
    "общее правило и исключения из него": "название подхода модели",
    "на границе нет разрыва": "свойство расчёта, не цитата",
    "НК ст. 363 пп. 1)": "образец пометки в коде",
    "тот же доход, другая форма": "название рисунка",
    "иностранная лицензия облагается тяжелее отечественной": "формулировка вывода",
    "передачей прав на использование": "понятие НДС в рассуждении",
    "за исключением судов, арендуемых с экипажем": "предлагаемая редакция нормы",
    "только в случае подтверждения нарушений у прямых поставщиков суммы дебетового сальдо возврату не подтверждаются":
        "gov.kz, ДГД по Кызылординской области, 31.03.2026, сверено дословно 13.12.2026",
}


def _n(s):
    s = unicodedata.normalize("NFC", s).replace(" ", " ").replace("ё", "е").replace("Ё", "Е")
    s = re.sub(r"[«»„“”\"]", "", s)
    s = re.sub(r"[–—-]", "-", s)
    return re.sub(r"\s+", " ", s).lower().strip()


def _istochniki():
    return "\n".join(_n(p.read_text(encoding="utf-8", errors="ignore")) for p in (ROOT / "sources").rglob("*.txt"))


def test_citaty_doslovno():
    t = F.read_text(encoding="utf-8")
    body = t[: t.index("## Список литературы")]
    src = _istochniki()
    net = []
    for q in re.findall(r"«([^«»]*(?:«[^«»]*»[^«»]*)*)»", body):
        if len(q.split()) < 4 or q in ISKLYUCHENIYA:
            continue
        chasti = [c for c in (_n(x) for x in q.split("...")) if c]
        if not all(c in src for c in chasti):
            net.append(q[:150])
    assert not net, "цитаты нет в sources/: " + " | ".join(net)
