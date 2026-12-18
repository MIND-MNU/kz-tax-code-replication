"""Карта модели (PLAN3.md, 11.51): reports/v3/karta.svg, karta_glavy.svg (+ PNG).

Чистый Python, SVG руками, без сети. Все числа берутся из файлов репозитория:
- нормы: строки docs/pokrytie.csv (волна 1) и docs/v2/pokrytie.csv (волна 2);
- функции модели: AST всех nk/**/*.py (def и async def);
- связи: строки docs/svyazi.csv и docs/v2/svyazi.csv плюс вызовы функций модели друг другом (AST);
- теоремы Lean: theorem/lemma в lean/**/*.lean; проверки Z3: тестовые функции tests/test_z3*.py;
- находки: заголовки «## Н...» в docs/nahodki.md, docs/v2/nahodki.md, docs/v3/nahodki.md;
- глубина точки: самая длинная цепь отсылок под нормой (по связям, циклы рвутся поиском в глубину);
- размер точки: число входящих отсылок.
Третий столбец (этап 11): нормы, на которые ссылаются сертификаты Lean, тесты Z3 и находки docs/v3/nahodki.md
(строка «Норма:»); точка стоит там, куда ведёт ссылка, и берёт глубину и размер из реестра.
Запуск: python3 tools/make_karta.py [--png]
"""
import ast
import collections
import csv
import hashlib
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from nk.analysis.nahodki_status import is_snyata  # noqa: E402  (Е4-29 п. 3: один признак снятия с конституционным срезом)
OUT = ROOT / "reports" / "v3"

BG = "#0d1117"
FG = "#c9d1d9"
MUTED = "#8b949e"
COLS = [
    ("волна 1: ИПН, КПН, НДС, соцплатежи, спецрежимы", "#58a6ff"),
    ("волна 2: остальной НК", "#3fb950"),
    ("этап 11: Lean, Z3, поиски лазеек", "#d29922"),
]
DEFECT_COLORS = {
    "противоречие": "#ff5555",
    "пробел": "#ff9f43",
    "отсылка по кругу": "#e056fd",
    "неопределённость": "#f1c40f",
    "обрыв у порога": "#ff6b81",
    "неравенство форм": "#00d2d3",
    "стимул к дроблению": "#2ed573",
    "иное": "#dfe6e9",
}


def rows(path):
    with open(ROOT / path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def to_int(s):
    s = (s or "").strip()
    return int(s) if s.isdigit() else None


# ---------- данные ----------
def load_norms():
    norms = []  # (wave, chapter, art, para, sub)
    for wave, path in ((1, "docs/pokrytie.csv"), (2, "docs/v2/pokrytie.csv")):
        for r in rows(path):
            a = to_int(r["статья"])
            if a is None:
                continue
            norms.append((wave, r["глава"].strip(), a, (r["пункт"] or "").strip(), (r["подпункт"] or "").strip()))
    return norms


def build_graph(norms):
    """узлы: индексы норм; рёбра: из строки связей в ближайшую по точности норму-цель."""
    by_art_para_sub = {}
    by_art_para = {}
    by_art = collections.defaultdict(list)
    for i, (w, ch, a, p, s) in enumerate(norms):
        by_art_para_sub.setdefault((a, p, s), i)
        by_art_para.setdefault((a, p), i)
        by_art[a].append(i)

    def find(a, p, s):
        if (a, p, s) in by_art_para_sub:
            return by_art_para_sub[(a, p, s)]
        if (a, p) in by_art_para:
            return by_art_para[(a, p)]
        return by_art[a][0] if by_art.get(a) else None

    edges = set()
    nlinks = 0
    nk_acts = ("настоящего Кодекса", "настоящая статья", "не указан", "Налоговый кодекс")
    for path in ("docs/svyazi.csv", "docs/v2/svyazi.csv"):
        for r in rows(path):
            nlinks += 1
            if not any(r["акт"].startswith(x) for x in nk_acts):
                continue
            sa, ta = to_int(r["статья"]), to_int(r["цель статья"])
            if sa is None or ta is None:
                continue
            src = find(sa, (r["пункт"] or "").strip(), (r["подпункт"] or "").strip())
            dst = find(ta, (r["цель пункт"] or "").strip(), (r["цель подпункт"] or "").strip())
            if src is None or dst is None or src == dst:
                continue
            edges.add((src, dst))
    return edges, nlinks


def depths(n, edges):
    """глубина = длина самой длинной цепи отсылок из нормы; циклы рвутся (обратное ребро в DFS отбрасывается)."""
    adj = collections.defaultdict(list)
    for s, d in edges:
        adj[s].append(d)
    sys.setrecursionlimit(100000)
    state = {}
    depth = {}
    removed = 0

    def dfs(u):
        nonlocal removed
        state[u] = 1
        best = 0
        for v in adj[u]:
            if state.get(v) == 1:
                removed += 1
                continue
            if v not in state:
                dfs(v)
            best = max(best, depth[v] + 1)
        state[u] = 2
        depth[u] = best

    for u in range(n):
        if u not in state:
            dfs(u)
    return [depth.get(i, 0) for i in range(n)], removed


def count_functions_and_calls():
    funcs = 0
    names = set()
    trees = []
    for p in sorted((ROOT / "nk").rglob("*.py")):
        try:
            t = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        trees.append(t)
        for node in ast.walk(t):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs += 1
                names.add(node.name)
    calls = 0
    for t in trees:
        for node in ast.walk(t):
            if isinstance(node, ast.Call):
                f = node.func
                nm = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
                if nm in names:
                    calls += 1
    return funcs, calls


def count_lean():
    n = 0
    for p in (ROOT / "lean").rglob("*.lean"):
        for line in p.read_text(encoding="utf-8").splitlines():
            if re.match(r"\s*(private\s+)?(theorem|lemma)\s", line):
                n += 1
    return n


def count_z3():
    n = 0
    for p in (ROOT / "tests").glob("test_z3*.py"):
        n += len(re.findall(r"^\s*def test_", p.read_text(encoding="utf-8"), re.M))
    return n


FINDING_FILES = ("docs/nahodki.md", "docs/v2/nahodki.md", "docs/v3/nahodki.md")
# Номер находки в заголовке «## Н...»: «Н», цифры этапа через точку, затем части через дефис из цифр и букв
# (Н-1, Н2-4-В12, Н2-Б2-7, Н3.8-3, Н3.9-144, Н3.9-A58, Н3.9-RK460-1). Точка после номера в номер не входит.
# К-4: прежний разбор r"(Н[\d.\-]+)" брал точку после номера («Н3.9-144.») и обрывал буквенные номера на дефисе
# («Н3.9-» у всех Н3.9-RK... и Н3.9-A..., «Н2-» у Н2-Б2-..., «Н2-4-» у Н2-4-В12): разные находки получали один номер.
FINDING_ID = re.compile(r"(Н\d*(?:\.\d+)*(?:-[0-9A-Za-zА-Яа-яЁё]+)+)")


def load_findings(with_snyatye: bool = False):
    """[(id, [(ст, п, пп)], вид)] из блоков «## Н...», кроме снятых (признак nk/analysis/nahodki_status.py::is_snyata, Е4-29 п. 3).
    with_snyatye=True: и снятые (атлас обрывов берёт нормы по номерам переписи data/results/v3_karta_obryvov_perepis.csv, в ней есть снятая Н3.5-10)."""
    res = []
    for path in FINDING_FILES:
        text = (ROOT / path).read_text(encoding="utf-8")
        blocks = re.split(r"(?m)^## ", text)[1:]
        for b in blocks:
            head = b.split("\n", 1)[0]
            m = FINDING_ID.match(head)
            if not m or (not with_snyatye and is_snyata(head)):   # Е4-29 п. 3: снятые находки (Н2-2-17, Н2-13 и др.) на карты не идут
                continue
            refs = []
            for line in b.splitlines():
                if line.startswith("Норма:"):
                    for a in re.finditer(r"ст\.\s*(\d+)(?:\s*п\.\s*(\d+))?", line):
                        refs.append((int(a.group(1)), a.group(2) or ""))
                    break
            if not refs:
                for a in re.finditer(r"НК ст\.\s*(\d+)(?:\s*п\.\s*(\d+))?", head + "\n" + b[:600]):
                    refs.append((int(a.group(1)), a.group(2) or ""))
                    break
            low = b.lower()
            kind = "иное"
            tm = re.search(r"тип:\s*([^.\n;]+)", low)
            seg = tm.group(1) if tm else low
            for k in DEFECT_COLORS:
                if k in seg:
                    kind = k
                    break
            else:
                if tm is None:
                    for k in DEFECT_COLORS:
                        if k != "иное" and k in low:
                            kind = k
                            break
            res.append((m.group(1), refs, kind, path))
    return res


def stage11_refs():
    """нормы (ст., п.) этапа 11: Lean, Z3, находки docs/v3/nahodki.md."""
    refs = set()
    for p in (ROOT / "lean").rglob("*.lean"):
        for m in re.finditer(r"ст\.\s*(\d+)(?:\s*п\.\s*(\d+))?", p.read_text(encoding="utf-8")):
            refs.add((int(m.group(1)), m.group(2) or ""))
    for p in (ROOT / "tests").glob("test_z3*.py"):
        for m in re.finditer(r"ст\.\s*(\d+)(?:\s*п\.\s*(\d+))?", p.read_text(encoding="utf-8")):
            refs.add((int(m.group(1)), m.group(2) or ""))
    for fid, rr, kind, path in load_findings():
        if path.endswith("v3/nahodki.md"):
            refs.update(rr)
    return refs


# ---------- рисование ----------
def jitter(key, span):
    h = int(hashlib.md5(key.encode()).hexdigest()[:8], 16)
    return (h % 10000) / 10000 * span


def esc(s):
    return html.escape(str(s), quote=True)


def make_karta():
    norms = load_norms()
    n = len(norms)
    edges, nlinks = build_graph(norms)
    depth, cut = depths(n, edges)
    indeg = collections.Counter(d for _, d in edges)
    funcs, fcalls = count_functions_and_calls()
    lean = count_lean()
    z3 = count_z3()
    finds = load_findings()
    maxd = max(depth) if depth else 0

    art_idx = collections.defaultdict(list)
    for i, (w, ch, a, p, s) in enumerate(norms):
        art_idx[a].append(i)

    def point_for(a, p):
        c = art_idx.get(a)
        if not c:
            return None
        for i in c:
            if norms[i][3] == p and p:
                return i
        return max(c, key=lambda i: (indeg[i], depth[i]))

    s11 = sorted(stage11_refs())
    s11_pts = []
    for a, p in s11:
        i = point_for(a, p)
        if i is not None:
            s11_pts.append(i)
    s11_pts = sorted(set(s11_pts))

    W, H = 1800, 1200
    top, bot = 190, 1090
    colx = [(150, 650), (700, 1200), (1250, 1700)]

    def ypos(d):
        return bot - (d / max(maxd, 1)) * (bot - top)

    def xpos(col, i):
        lo, hi = colx[col]
        a = norms[i][2]
        # порядок статей по оси x плюс малое смещение по пункту
        amax = 900.0
        base = lo + (min(a, amax) / amax) * (hi - lo - 20)
        return base + jitter("%d|%s|%s" % (a, norms[i][3], norms[i][4]), 18)

    pos = {}
    for i, (w, ch, a, p, s) in enumerate(norms):
        pos[i] = (xpos(w - 1, i), ypos(depth[i]))
    pos3 = {i: (xpos(2, i), ypos(depth[i])) for i in s11_pts}

    out = []
    A = out.append
    A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="DejaVu Sans, Arial, sans-serif">' % (W, H, W, H))
    A('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    A('<text x="40" y="48" font-size="26" fill="%s" font-weight="bold">Карта модели Налогового кодекса РК 2025</text>' % FG)
    cnt = [("норм", n), ("функций модели", funcs), ("связей", nlinks + fcalls), ("теорем Lean", lean),
           ("проверок Z3", z3), ("находок", len(finds)), ("макс. глубина", maxd)]
    cw = (W - 80) / len(cnt)
    for k, (lab, val) in enumerate(cnt):
        x = 40 + k * cw
        A('<text x="%.0f" y="108" font-size="34" fill="%s" font-weight="bold">%s</text>' % (x, FG, esc("{:,}".format(val).replace(",", " "))))
        A('<text x="%.0f" y="132" font-size="14" fill="%s">%s</text>' % (x, MUTED, esc(lab)))
    # заголовки столбцов
    for c, (name, color) in enumerate(COLS):
        lo, hi = colx[c]
        A('<text x="%d" y="170" font-size="15" fill="%s" font-weight="bold">%s</text>' % (lo, color, esc(name)))
        A('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#30363d"/>' % (lo, bot + 8, hi, bot + 8))
    # ось глубины
    for d in range(0, maxd + 1):
        y = ypos(d)
        A('<line x1="100" y1="%.1f" x2="%d" y2="%.1f" stroke="#21262d" stroke-width="0.5"/>' % (y, W - 100, y))
        A('<text x="60" y="%.1f" font-size="12" fill="%s">%d</text>' % (y + 4, MUTED, d))
    A('<text x="40" y="%d" font-size="12" fill="%s" transform="rotate(-90 40 %d)">глубина</text>' % (bot - 380, MUTED, bot - 380))
    # линии
    A('<g stroke-width="0.35" fill="none" opacity="0.18">')
    for s, d in sorted(edges):
        x1, y1 = pos[s]
        x2, y2 = pos[d]
        col = COLS[norms[s][0] - 1][1]
        A('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s"/>' % (x1, y1, x2, y2, col))
    A('</g>')
    # точки
    def rad(i):
        return 1.3 + min(indeg[i], 25) ** 0.5 * 1.2

    for col in (0, 1):
        A('<g fill="%s" fill-opacity="0.7">' % COLS[col][1])
        for i in range(n):
            if norms[i][0] - 1 == col:
                x, y = pos[i]
                A('<circle cx="%.1f" cy="%.1f" r="%.2f"/>' % (x, y, rad(i)))
        A('</g>')
    A('<g fill="%s" fill-opacity="0.85">' % COLS[2][1])
    for i in s11_pts:
        x, y = pos3[i]
        A('<circle cx="%.1f" cy="%.1f" r="%.2f"/>' % (x, y, rad(i) + 0.6))
    A('</g>')
    # находки: кольцо цвета вида дефекта вокруг точки нормы
    ringed = collections.Counter()
    for fid, refs, kind, path in finds:
        for a, p in refs:
            i = point_for(a, p)
            if i is None:
                continue
            ringed[kind] += 1
            col = norms[i][0] - 1
            x, y = pos[i]
            A('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-width="1.3"><title>%s: ст. %d</title></circle>'
              % (x, y, rad(i) + 3.2, DEFECT_COLORS[kind], esc(fid), a))
    # подписи
    y0 = H - 70
    A('<text x="40" y="%d" font-size="13" fill="%s">Точка: норма (статья, пункт, подпункт) из реестра покрытия. Размер: число входящих отсылок. '
      'Высота: глубина, самая длинная цепь отсылок под нормой (циклы рвутся: %d обратных рёбер).</text>' % (y0, MUTED, cut))
    A('<text x="40" y="%d" font-size="13" fill="%s">Линия: отсылка нормы к другой норме (полупрозрачная, цвет по волне источника; рёбер %d). '
      'Кольцо: на норму есть находка, цвет кольца: вид дефекта.</text>' % (y0 + 20, MUTED, len(edges)))
    lx = 40
    for k, color in DEFECT_COLORS.items():
        A('<circle cx="%d" cy="%d" r="5" fill="none" stroke="%s" stroke-width="1.5"/>' % (lx + 5, y0 + 42, color))
        A('<text x="%d" y="%d" font-size="12" fill="%s">%s (%d)</text>' % (lx + 14, y0 + 46, MUTED, esc(k), ringed[k]))
        lx += 20 + 8 * (len(k) + 5)
    A('</svg>')
    (OUT / "karta.svg").write_text("\n".join(out), encoding="utf-8")
    return dict(norms=n, funcs=funcs, links=nlinks + fcalls, calls=fcalls, lean=lean, z3=z3, finds=len(finds),
                maxd=maxd, edges=len(edges), cut=cut, stage11=len(s11_pts), ringed=dict(ringed)), norms, edges


def make_glavy(norms, edges):
    first = {}
    for w, ch, a, p, s in norms:
        first.setdefault(ch, (a, w))
    chs = sorted(first, key=lambda c: first[c][0])  # по номеру первой статьи главы
    k = len(chs)
    ix = {c: i for i, c in enumerate(chs)}
    m = collections.Counter()
    for s, d in edges:
        m[(ix[norms[s][1]], ix[norms[d][1]])] += 1
    mx = max(m.values()) if m else 1
    held = collections.Counter()
    for (i, j), v in m.items():
        if i != j:
            held[j] += v
    cell = 10
    left, topm = 110, 120
    W = max(left + k * cell + 60, 1100)
    H = topm + k * cell + 150
    L = []
    A = L.append
    A('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="DejaVu Sans, Arial, sans-serif">' % (W, H, W, H))
    A('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
    A('<text x="20" y="34" font-size="22" fill="%s" font-weight="bold">Матрица отсылок: глава (строка) ссылается на главу (столбец)</text>' % FG)
    A('<text x="20" y="58" font-size="13" fill="%s">Яркость: число отсылок (максимум %d). Диагональ: отсылки внутри главы. Главы по номеру первой статьи.</text>' % (MUTED, mx))
    for (i, j), v in sorted(m.items()):
        t = (v / mx) ** 0.5
        r = int(30 + 225 * t)
        g = int(60 + 120 * t)
        b = int(40 + 20 * (1 - t))
        col = "#%02x%02x%02x" % (r, g, b) if i != j else "#%02x%02x%02x" % (40, int(80 + 150 * t), int(120 + 135 * t))
        A('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"><title>%s -> %s: %d</title></rect>'
          % (left + j * cell, topm + i * cell, cell - 1, cell - 1, col, esc(chs[i]), esc(chs[j]), v))
    for i, c in enumerate(chs):
        short = c.replace("Глава ", "гл. ").replace("Раздел ", "р. ")
        A('<text x="%d" y="%d" font-size="8" fill="%s" text-anchor="end">%s</text>' % (left - 4, topm + i * cell + 8, MUTED, esc(short)))
        A('<text x="%d" y="%d" font-size="8" fill="%s" transform="rotate(-90 %d %d)">%s</text>'
          % (left + i * cell + 7, topm - 4, MUTED, left + i * cell + 7, topm - 4, esc(short)))
    top5 = held.most_common(8)
    y = topm + k * cell + 28
    A('<text x="20" y="%d" font-size="13" fill="%s">Главы, которые держат кодекс (входящие отсылки из других глав):</text>' % (y, FG))
    A('<text x="20" y="%d" font-size="13" fill="%s">%s.</text>' % (y + 20, FG, esc("; ".join("%s: %d" % (chs[j], v) for j, v in top5))))
    A('<text x="20" y="%d" font-size="11" fill="%s">Скрипт tools/make_karta.py; рёбра те же, что на карте karta.svg (docs/svyazi.csv, docs/v2/svyazi.csv).</text>' % (y + 44, MUTED))
    A('</svg>')
    (OUT / "karta_glavy.svg").write_text("\n".join(L), encoding="utf-8")
    return held.most_common(8), chs


def to_png():
    """PNG через Chromium (node + playwright из окружения); без него остаются только SVG."""
    import subprocess
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
        "for(const n of ['karta','karta_glavy']){const fs=require('fs');const p=process.argv[1]+'/'+n+'.svg';"
        "const m=/viewBox=\"0 0 (\\d+) (\\d+)\"/.exec(fs.readFileSync(p,'utf8'));"
        "const pg=await b.newPage({viewport:{width:+m[1],height:+m[2]},deviceScaleFactor:1});"
        "await pg.goto('file://'+p);await pg.screenshot({path:process.argv[1]+'/'+n+'.png'});await pg.close();}"
        "await b.close();})()"
    )
    subprocess.run(["node", "-e", js, str(OUT)], check=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stats, norms, edges = make_karta()
    top, chs = make_glavy(norms, edges)
    stats["top_glavy"] = [(chs[j], v) for j, v in top]
    for k, v in stats.items():
        print(k, v)
    if "--png" in sys.argv:
        to_png()


if __name__ == "__main__":
    main()
