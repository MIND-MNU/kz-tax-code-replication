import csv,sys
p='docs/v3/sertifikaty_spisok.csv'
rows=list(csv.reader(open(p,encoding='utf-8',newline='')))
st=sys.argv[1]
for r in rows[1:]:
    if r[1] in sys.argv[2:]: r[5]=st
w=csv.writer(open(p,'w',encoding='utf-8',newline=''),lineterminator='\r\n'); w.writerows(rows)
