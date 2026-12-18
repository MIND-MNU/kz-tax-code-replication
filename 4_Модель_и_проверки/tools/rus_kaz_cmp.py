"""Пересверка рус/каз (С-8): вывод статьи на двух языках и сверка чисел по пунктам."""
import re, sys
KK = open('sources/nk2025_kaz.txt', encoding='utf-8').read().split('\n')
HEAD = re.compile(r'^(\d+(?:-\d+)?)-бап\.')
idx = {}
for i, l in enumerate(KK):
    m = HEAD.match(l.strip())
    if m and m.group(1) not in idx:
        idx[m.group(1)] = i
order = sorted(idx.items(), key=lambda x: x[1])
def kaz(n):
    n = str(n)
    if n not in idx: return None
    s = idx[n]
    e = min([i for _, i in order if i > s] or [len(KK)])
    return '\n'.join(KK[s:e])
def rus(n):
    try: return open(f'sources/nk/st_{int(n):04d}.txt', encoding='utf-8').read()
    except FileNotFoundError: return None
NUM = re.compile(r'\d[\d\s]*(?:,\d+)?')
def nums(t): return sorted(x.replace(' ', '') .replace(' ','') for x in re.findall(r'\d+(?:[  ]\d{3})*(?:,\d+)?', t))
if __name__ == '__main__':
    for n in sys.argv[1:]:
        r, k = rus(n), kaz(n)
        print('=' * 30, n, 'RU' if r else 'нет RU', 'KK' if k else 'нет KK')
        if r and k:
            a, b = nums(r), nums(k)
            from collections import Counter
            ca, cb = Counter(a), Counter(b)
            print('числа только в RU:', dict(ca - cb), '| только в KK:', dict(cb - ca))

PAIRS = [('не позднее', 'кешіктірмей'), ('не ранее', 'ерте емес'), ('не менее', 'кем емес'), ('не более', 'артық емес'),
         ('после', 'кейін'), ('до ', 'дейін'), ('полностью', 'толық'), ('в части', 'бөлігінде'), ('не ', 'емес'),
         ('и (или)', 'және (немесе)'), (' или ', ' немесе '), (' и ', ' және '), ('за исключением', 'қоспағанда'),
         ('включительно', 'қоса'), ('календарных', 'күнтізбелік'), ('рабочих', 'жұмыс күн')]
def items(t):
    return len(re.findall(r'(?m)^\s*\d+\)', t)), len(re.findall(r'(?m)^\s*\d+\.', t))
def flags(n):
    r, k = rus(n), kaz(n)
    out = []
    if not r or not k: return ['нет текста']
    if items(r) != items(k): out.append(f'структура RU {items(r)} KK {items(k)}')
    rl, kl = r.lower(), k.lower()
    for a, b in PAIRS:
        ca, cb = rl.count(a), kl.count(b)
        if abs(ca - cb) >= 2 or (a in ('не позднее','не ранее','не менее','не более','после','полностью','в части','включительно') and ca != cb):
            out.append(f'{a!r} RU {ca} / {b!r} KK {cb}')
    return out
