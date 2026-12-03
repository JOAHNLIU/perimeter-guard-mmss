"""Оцінювання точності підрахунку людей за ручною розміткою results/labels.csv."""
import csv
from pathlib import Path
import cv2
from detect import MODELS,Detector,sample
ROOT=Path(__file__).resolve().parents[1]; LABELS=ROOT/'results/labels.csv'; OUT=ROOT/'results/accuracy.csv'; TOLERANCE=1
truth={r['frame']:int(r['people']) for r in csv.DictReader(LABELS.open(encoding='utf-8'))}
frames=sample(len(truth)); keys=list(truth)
eval_dir=ROOT/'data/eval'; eval_dir.mkdir(parents=True,exist_ok=True)
for i,frame in enumerate(frames): cv2.imwrite(str(eval_dir/f'{i:02d}.jpg'),frame)
if len(frames)!=len(keys): raise SystemExit('Кількість кадрів не збігається з labels.csv')
rows=[]; counts={}
for variant in MODELS:
 det=Detector(variant,1); found=[len(det(f)) for f in frames]; counts[variant]=found
 err=[abs(a-truth[k]) for a,k in zip(found,keys)]
 rows.append({'model':variant,'frames':len(truth),'acc':round(sum(e<=TOLERANCE for e in err)/len(err),3),'mae':round(sum(err)/len(err),2),'agree':round(sum(a==b for a,b in zip(found,counts.get('float32',found)))/len(found),3)})
 print(rows[-1])
with OUT.open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
