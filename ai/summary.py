"""Зведення чотирьох варіантів та аналіз домінування за Парето."""
import csv,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p):
 with (ROOT/p).open(encoding='utf-8') as f:return list(csv.DictReader(f))
def dominates(a,b):
 x=(-a['acc'],a['p95_ms'],a['mem_mb'],a['cpu']);y=(-b['acc'],b['p95_ms'],b['mem_mb'],b['cpu'])
 return x!=y and all(i<=j for i,j in zip(x,y))
acc={r['model']:float(r['acc']) for r in read('results/accuracy.csv')}
groups={}
for r in read('results/inference.csv'):groups.setdefault((r['place'],r['model']),[]).append(r)
rows=[]
for (place,model),rs in groups.items():
 def vals(k):return [float(r[k]) for r in rs]
 rows.append({'variant':f'{place}_{model}','place':place,'model':model,'runs':len(rs),'acc':acc[model],
  'med_ms':round(statistics.mean(vals('med_ms')),2),'p95_ms':round(statistics.mean(vals('p95_ms')),2),
  'mem_mb':round(statistics.median(vals('mem_mb')),1),'cpu':round(statistics.median(vals('cpu')),2),
  'frame_kb':round(statistics.mean(vals('frame_kb')),1)})
for r in rows:r['dominated_by']=';'.join(o['variant'] for o in rows if dominates(o,r)) or '—'
out=ROOT/'results/placement.csv'
with out.open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print('| Варіант | A | Медіана, мс | p95, мс | Пам’ять, МБ | CPU, ядер | Домінує |')
print('|---|---:|---:|---:|---:|---:|---|')
for r in rows:print(f"| {r['variant']} | {r['acc']:.3f} | {r['med_ms']:.2f} | {r['p95_ms']:.2f} | {r['mem_mb']:.1f} | {r['cpu']:.2f} | {r['dominated_by']} |")
