"""В3-30 (11.42): все отсылки «главой N Налогового кодекса» в приказе с формами и предмет главы по оглавлению (sources/nk/_оглавление.md).
Результат: список (строка файла форм, текст, номера глав, названия глав). Смысловой вывод по каждому месту ручной: KNOWN_WRONG (Н3.7-30)."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "sources"
REF = re.compile(r"глав(?:ой|ами|ы|е|у|а)?\s+(\d+(?:\s*(?:,|и|-|–)\s*\d+)*)\s+(?:раздела\s+\d+\s*,?\s*)?(?:настоящего\s+)?(?:Налогового\s+)?(?:кодекса|Кодекса)", re.I)
# В3-32 п. 1: «главой N раздела M Налогового кодекса», «глав N - M раздела K» (строки 2701, 2995, 3068)
REF2 = re.compile(r"глав(?:ой|ами|ы|е|у|а)?\s+(\d+(?:\s*(?:,|и|-|–)\s*\d+)*)\s+раздела\s+(\d+)", re.I)
# строка файла форм: (глава в приказе, верная глава по предмету)
KNOWN_WRONG = {3383: ("27", "31"), 9757: ("64, 65", "66, 67"), 8823: ("81", "80"), 8827: ("80", "81")}


def chapters():
    t = (SRC / "nk" / "_оглавление.md").read_text(encoding="utf-8")
    ch = {}
    for m in re.finditer(r"Глава (\d+)\. ([^\n]+)", t):
        ch.setdefault(int(m.group(1)), m.group(2))
    return ch


def refs():
    ch = chapters()
    out = []
    for i, line in enumerate((SRC / "forms" / "formy_nalogovoy_otchetnosti_rus.txt").read_text(encoding="utf-8").split("\n"), 1):
        seen = set()
        for rx in (REF, REF2):
            for m in rx.finditer(line):
                if m.start() in seen:
                    continue
                seen.add(m.start())
                nums = [int(x) for x in re.findall(r"\d+", m.group(1))]
                if len(nums) == 2 and re.search(r"\d\s*[-–]\s*\d", m.group(1)):
                    nums = list(range(nums[0], nums[1] + 1))
                out.append((i, m.group(0), nums, [ch.get(n, "?") for n in nums]))
    return out
