"""Н3.4-14, Е3-23: суммы льгот физлиц по имуществу и транспорту (с льготами и без) и индекс Суитса, 2000 исходных домохозяйств. Запуск: python scripts/lgoty_fiz_h3414.py"""
import sys; sys.path.insert(0,'.')
import pandas as pd, numpy as np
from nk.analysis import nagruzka as N
from nk import run2
from nk.analysis.raspredelenie import suits
h0 = N.households(); 
rows=[]; 
lone = set()
def build(benefit):
    out=[]
    for hid,g in h0.groupby('hh_id',sort=True):
        if benefit:
            r=N.household_row(hid,g)
        else:
            orig_d, orig_l = run2.is_disabled, run2.lonely_pensioner_hh_ids
            run2.is_disabled=lambda row: False
            run2.lonely_pensioner_hh_ids=lambda df: set()
            try: r=N.household_row(hid,g)
            finally: run2.is_disabled, run2.lonely_pensioner_hh_ids = orig_d, orig_l
        out.append(r)
    return pd.DataFrame(out)
a=build(True); b=build(False)
print(len(a))
d=b.set_index('id'); e=a.set_index('id')
cols=['w2:Транспорт физлица','w2:Имущество физлица','w2:Земля при жилье']
for c in cols: print(c, round(d[c].fillna(0).sum()-e[c].fillna(0).sum(),2))
tot=(b.total_direct-a.total_direct); print('hh изменено', int((tot.abs()>1e-9).sum()), 'всего', round(tot.sum(),2))
for name,df in (('с льготами',a),('без',b)):
    print(name, 'прямые налоги всего', round(df.total_direct.sum()))
    m=df.econ_income>0
    print(name, 'суитс прямые', round(suits(df.econ_income[m],df.total_direct[m]),5),'с НДС', round(suits(df.econ_income[m],df.total_with_vat[m]),5))
