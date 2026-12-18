"""Второй проход определённости норм (11.40) локальной моделью (oMLX, Qwen4) на Mac владельца.

Таблица docs/v3/opredelennost.csv собрана по словам-признакам и видит не всё: оценочные понятия без признаков,
термины без определения, усмотрение без слова «вправе». Модель читает каждую статью НК, Соцкодекса и закона об ОСМС
и помечает такие места. Пометка не вывод: исполнитель разбирает каждую по тексту.

Запуск: python3 tools/local_opredelennost.py --act nk [--articles 400,401]
Результат: docs/v3/llm_opredelennost/<акт>.jsonl
"""
import argparse
import subprocess
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8004/v1/chat/completions"
MODEL = "Qwen4-35B-A3B-oQ8e-mtp"
DIRS = {"nk": "nk", "sk": "social", "osms": "osms"}
MAX_CHARS = 9000
THINK = True

PROMPT = """Ниже статья налогового или социального законодательства Республики Казахстан.
Найди места, где закон сам НЕ определяет права, обязанности или сумму платежа однозначно:
- оценочное понятие: «существенный», «разумный», «экономически обоснованный», «необходимый», «значительный»,
  «при наличии оснований», «в исключительных случаях» и подобные, без критерия в законе;
- усмотрение органа: орган «вправе», «может», «по решению» без условий, когда обязан, а когда нет;
- делегирование: порядок, форма, перечень, размер, ставка устанавливается не законом (уполномоченный орган,
  Правительство, маслихат, иной акт);
- пробел или противоречие внутри статьи: случай не урегулирован, части статьи расходятся.
Обычные отсылки к другим статьям этого же закона не отмечай. Термины закона (доход, имущество, ценные бумаги и т. п.)
определены в других статьях: их не отмечай.

Ответь только JSON без пояснений:
{{"места": [{{"пункт": "п. 2 пп. 3)", "цитата": "точная короткая цитата", "вид": "оценочное понятие|усмотрение органа|делегирование подзаконному акту|делегирование маслихату|пробел|противоречие",
"влияет_на_сумму": true, "почему": "одна фраза"}}]}}
Отмечай только то, что меняет определённость обязанности или суммы; перечни видов доходов и вычетов,
описанные законом полностью, не пробел. Сначала подумай, потом ответь.
Если таких мест нет: {{"места": []}}

СТАТЬЯ:
{text}"""

_PUNKT = re.compile(r"^\s*(\d+(?:-\d+)?)\.\s", re.M)


def parts(text: str):
    if len(text) <= MAX_CHARS:
        return [("вся статья", text)]
    ms = list(_PUNKT.finditer(text))
    if not ms:
        return [("вся статья", text[i: i + MAX_CHARS]) for i in range(0, len(text), MAX_CHARS)]
    out = [("преамбула", text[: ms[0].start()])] if ms[0].start() > 0 else []
    for i, m in enumerate(ms):
        out.append(("п. " + m.group(1), text[m.start(): ms[i + 1].start() if i + 1 < len(ms) else len(text)]))
    return out


def ask(text: str, think: bool = THINK) -> dict:
    body = {"model": MODEL, "temperature": 0, "max_tokens": 12000,
            "chat_template_kwargs": {"enable_thinking": think},
            "messages": [{"role": "user", "content": PROMPT.format(text=text.strip())}]}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    for attempt in range(60):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                txt = (json.load(r)["choices"][0]["message"].get("content") or "")
            break
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            # сервер oMLX перезапущен или занят: поднять и подождать
            print(f"  сервер недоступен ({e}), попытка {attempt + 1}", flush=True)
            subprocess.run([str(Path.home() / ".local/bin/omlx-server"), "start"], capture_output=True)
            time.sleep(30)
    else:
        return {"ошибка": "сервер oMLX недоступен 30 минут"}
    txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.S)
    m = re.search(r"\{.*\}", txt, re.S)
    if not m and think:
        # рассуждение съело весь предел токенов: переспросить без рассуждения
        res = ask(text, think=False)
        res["без_рассуждения"] = True
        return res
    try:
        return json.loads(m.group(0)) if m else {"ошибка": txt[:300]}
    except json.JSONDecodeError:
        return {"ошибка": txt[:300]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--act", choices=DIRS, default="nk")
    ap.add_argument("--articles", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    files = sorted((ROOT / "sources" / DIRS[a.act]).glob("st_*.txt"))
    want = {x.strip() for x in a.articles.split(",") if x.strip()}
    out = Path(a.out or ROOT / "docs/v3/llm_opredelennost" / f"{a.act}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            done.add((d["статья"], d["часть"]))
    with out.open("a", encoding="utf-8") as f:
        for p in files:
            art = p.stem.split("_")[1].lstrip("0")
            if want and art not in want:
                continue
            for part, t in parts(p.read_text(encoding="utf-8")):
                if (art, part) in done or not t.strip():
                    continue
                t0 = time.time()
                res = ask(t)
                rec = {"акт": a.act, "статья": art, "часть": part, "сек": round(time.time() - t0, 1), **res}
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                n = len(res.get("места", [])) if "места" in res else "ошибка"
                print(f"{a.act} ст. {art} {part}: {n} ({rec['сек']} с)", flush=True)


if __name__ == "__main__":
    main()
