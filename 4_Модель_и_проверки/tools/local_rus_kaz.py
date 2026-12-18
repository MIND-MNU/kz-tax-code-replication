"""Сверка смысла русского и казахского текстов локальной моделью (oMLX, Qwen4) на Mac владельца.

Модель только помечает места, где тексты могут расходиться по смыслу. Каждую пометку потом разбирает
исполнитель или аудитор по текстам источников; пометка сама по себе не находка.

Запуск: python3 tools/local_rus_kaz.py --code nk --articles 249,537 [--out docs/v3/llm_rus_kaz/nk.jsonl]
"""
import argparse
import subprocess
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nk.analysis.rus_kaz import split_articles  # noqa: E402

URL = "http://127.0.0.1:8004/v1/chat/completions"
MODEL = "Qwen4-35B-A3B-oQ8e-mtp"
FILES = {"nk": ("nk2025_rus.txt", "nk2025_kaz.txt"), "sk": ("social_rus.txt", "social_kaz.txt")}
MAX_CHARS = 9000

PROMPT = """Ниже один и тот же фрагмент закона Республики Казахстан на русском и казахском языках.
Найди места, где тексты расходятся ПО СМЫСЛУ: другое число, процент, срок, предел; условие или исключение есть
только в одном тексте; другой субъект или объект; другая отсылка (номер статьи, пункта, подпункта); «и» против «или»;
«не более» против «не менее». Разницу в стиле, порядке слов, падежах и синонимах НЕ отмечай. Сноски и примечания
публикатора («Примечание ИЗПИ», «Ескертпе», «действует до») не отмечай.

Ответь только JSON без пояснений:
{{"расхождения": [{{"пункт": "п. 1 пп. 2)", "рус": "точная цитата из русского", "каз": "точная цитата из казахского",
"вид": "число|условие|исключение|отсылка|срок|субъект|союз|иное", "влияет_на_сумму": true}}]}}
Если расхождений нет: {{"расхождения": []}}

РУССКИЙ ТЕКСТ:
{rus}

КАЗАХСКИЙ ТЕКСТ:
{kaz}"""

_PUNKT = re.compile(r"^\s*(\d+(?:-\d+)?)\.\s", re.M)


def chunks(rus: str, kaz: str):
    """Статья целиком, если короткая; иначе пары пунктов по номеру."""
    if len(rus) + len(kaz) <= MAX_CHARS:
        return [("вся статья", rus, kaz)]

    def by_p(t):
        ms = list(_PUNKT.finditer(t))
        if not ms:
            return {"вся статья": t}
        d = {"преамбула": t[: ms[0].start()]} if ms[0].start() > 0 else {}
        for i, m in enumerate(ms):
            d.setdefault("п. " + m.group(1), t[m.start(): ms[i + 1].start() if i + 1 < len(ms) else len(t)])
        return d

    r, k = by_p(rus), by_p(kaz)
    out = []
    for key in list(dict.fromkeys(list(r) + list(k))):
        out.append((key, r.get(key, ""), k.get(key, "")))
    return out


def ask(rus: str, kaz: str) -> dict:
    body = {"model": MODEL, "temperature": 0, "max_tokens": 2000,
            "chat_template_kwargs": {"enable_thinking": False},
            "messages": [{"role": "user", "content": PROMPT.format(rus=rus.strip(), kaz=kaz.strip())}]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    for attempt in range(60):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                txt = json.load(r)["choices"][0]["message"]["content"]
            break
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            # сервер oMLX перезапущен или занят: поднять и подождать
            print(f"  сервер недоступен ({e}), попытка {attempt + 1}", flush=True)
            subprocess.run([str(Path.home() / ".local/bin/omlx-server"), "start"], capture_output=True)
            time.sleep(30)
    else:
        return {"ошибка": "сервер oMLX недоступен 30 минут"}
    m = re.search(r"\{.*\}", txt, re.S)
    try:
        return json.loads(m.group(0)) if m else {"ошибка": txt[:300]}
    except json.JSONDecodeError:
        return {"ошибка": txt[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", choices=FILES, default="nk")
    ap.add_argument("--articles", default="", help="номера через запятую; пусто: все")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    fr, fk = FILES[a.code]
    rus = split_articles(ROOT / "sources" / fr, kaz=False)
    kaz = split_articles(ROOT / "sources" / fk, kaz=True)
    arts = [x.strip() for x in a.articles.split(",") if x.strip()] or list(rus)
    out = Path(a.out or ROOT / "docs/v3/llm_rus_kaz" / f"{a.code}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            done.add((d["статья"], d["часть"]))
    with out.open("a", encoding="utf-8") as f:
        for art in arts:
            if art not in rus or art not in kaz:
                continue
            for part, r, k in chunks(rus[art], kaz[art]):
                if (art, part) in done or not (r.strip() and k.strip()):
                    continue
                t0 = time.time()
                res = ask(r, k)
                rec = {"кодекс": a.code, "статья": art, "часть": part, "сек": round(time.time() - t0, 1), **res}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                n = len(res.get("расхождения", [])) if "расхождения" in res else "ошибка"
                print(f"{a.code} ст. {art} {part}: {n} ({rec['сек']} с)", flush=True)


if __name__ == "__main__":
    main()
