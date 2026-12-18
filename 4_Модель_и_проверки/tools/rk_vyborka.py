import re,sys,os
kk=open('sources/nk2025_kaz.txt',encoding='utf-8').read().split('\n')
idx={}
for i,l in enumerate(kk):
    m=re.match(r'^(\d+)-бап[\.\s]',l)
    if m:
        n=int(m.group(1))
        if n not in idx or True: idx.setdefault(n,[]).append(i)
def kaz(n):
    # take last occurrence region? choose occurrence with longest text before next article
    best=''
    for s in idx.get(n,[]):
        e=len(kk)
        for j in range(s+1,len(kk)):
            if re.match(r'^(\d+)-бап[\.\s]',kk[j]) and int(re.match(r'^(\d+)',kk[j]).group(1))==n+1: e=j;break
        t='\n'.join(kk[s:e])
        if len(t)>len(best): best=t
    return best
def rus(n): return open(f'sources/nk/st_{n:04d}.txt',encoding='utf-8').read()
def toks(t):
    t=t.replace('\xa0',' ')
    r=re.findall(r'\d+(?:[,.]\d+)?\s?%?',t)
    return sorted(x.strip() for x in r)
if __name__=='__main__':
    ns=[int(x) for x in sys.argv[1:]]
    for n in ns:
        r,k=rus(n),kaz(n)
        print('=====',n,len(r),len(k))
