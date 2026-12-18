"""Строит docs/scope.md из sources/nk/_оглавление.md и текстов статей.
Классификация по заголовку статьи предварительная (эвристика), уточняется при кодировании."""
import re, pathlib, sys
WAVE = 2 if '--wave' in sys.argv and sys.argv[sys.argv.index('--wave')+1] == '2' else 1
root = pathlib.Path(__file__).resolve().parent.parent
toc = (root/'sources/nk/_оглавление.md').read_text(encoding='utf-8').splitlines()
IN = set([1])|set(range(22,27))|{32}|set(range(34,42))|{43}|set(range(44,52))|{56,57,58}|{76,77,78,79}|{94}
chap=None; arts=[]
for l in toc:
    m=re.match(r'## (.*?) / Глава (\d+)\.\s*(.*)',l)
    if m: chap=(int(m.group(2)),m.group(3).strip(),m.group(1)); continue
    m=re.match(r'## РАЗДЕЛ (\d+)\. (.*?) / $',l)          # раздел без глав (волна 2): псевдоглава 1000+N
    if m: chap=(1000+int(m.group(1)),m.group(2).strip(),'РАЗДЕЛ '+m.group(1)); continue
    m=re.match(r'- ст\. (\d+) (.*) \((st_\d+\.txt)\)',l)
    if m and chap and ((chap[0] in IN) if WAVE==1 else (chap[0] not in IN)):
        arts.append((chap,int(m.group(1)),m.group(2),m.group(3)))
def kind(ch,n,t):
    tl=t.lower()
    if ch==1 and WAVE==1: return 'определение' if 2<=n<=21 else None
    if re.search(r'порядок (исчисления|уплаты|представления|подачи|выписки)|срок|декларац|отчетност|форм[аы] |регистрац|документ',tl) and not re.search(r'ставк|размер',tl): return 'процедура'
    if re.search(r'понят|общие положения|сфера|определен|налогоплательщик|объект|принцип|термин',tl): return 'определение'
    return 'расчётное правило'
thr=[]
pat=re.compile(r'(\d+(?:[.,]\d+)?\s*(?:процент\w*|%)|\d[\d\s]*\s*(?:месячных расчетных показател\w+|МРП|минимальн\w+ заработн\w+ плат\w+|МЗП))',re.I)
out=['# Карта первой волны','',
'Сгенерировано `tools/make_scope.py` из оглавления НК и текстов статей. Тип статьи определён по заголовку (предварительно),',
'уточняется при кодировании. Процедуры не кодируем. Вне волны: главы 27-31, 33, 42, 52, акцизы, недропользование,',
'нерезиденты, СЭЗ, инвестконтракты, имущественные налоги.','']
cnt={}
cur=None
for chap_,n,t,f in arts:
    k=kind(chap_[0],n,t)
    if k is None: continue
    if chap_[0]!=cur:
        cur=chap_[0]; out+=['',(f'## Глава {chap_[0]}. {chap_[1]}  ({chap_[2]})' if chap_[0]<1000 else f'## Раздел {chap_[0]-1000}. {chap_[1]}  ({chap_[2]})'),'','| Статья | Заголовок | Тип | Файл |','|---|---|---|---|']
    out.append(f'| {n} | {t} | {k} | sources/nk/{f} |'); cnt[k]=cnt.get(k,0)+1
    if k=='расчётное правило':
        txt=(root/'sources/nk'/f).read_text(encoding='utf-8')
        for mm in pat.finditer(txt):
            s=max(0,mm.start()-60); thr.append((n,chap_[0],' '.join(txt[s:mm.end()+40].split())))
out+=['','## Итого','']+[f'- {k}: {v}' for k,v in cnt.items()]
out+=['','## Пороги и ставки (кандидаты в прицельные наборы)','',
'Автоматический отбор по маске «число + процент/МРП/МЗП» в расчётных статьях. Это список для ручной проверки, не готовая таблица.','',
'| Ст. | Гл. | Фрагмент |','|---|---|---|']
seen=set()
for n,c,s in thr:
    if s in seen: continue
    seen.add(s); out.append(f'| {n} | {c} | {s.replace("|","/")} |')
OUTP=root/('docs/v2/scope.md' if WAVE==2 else 'docs/scope.md'); OUTP.parent.mkdir(exist_ok=True)
if WAVE==2: out[0]='# Карта второй волны (весь остальной НК)'; out[3]='уточняется при кодировании. Вне второй волны только то, что вошло в первую (docs/scope.md).'; del out[4]
OUTP.write_text('\n'.join(out)+'\n',encoding='utf-8')
print(cnt,len(thr))
