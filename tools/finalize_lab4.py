"""Заповнює звіт ЛР4 та ADR фактичними CSV після локальних вимірювань."""
from pathlib import Path
import csv
ROOT=Path(__file__).resolve().parents[1]
def rows(name):
 with (ROOT/'results'/name).open(encoding='utf-8') as f:return list(csv.DictReader(f))
inf=rows('inference.csv'); acc=rows('accuracy.csv'); place=rows('placement.csv')
if len(inf)<12: raise SystemExit(f'Потрібно щонайменше 12 прогонів, знайдено {len(inf)}')
if len(acc)<2 or len(place)<4: raise SystemExit('Не вистачає accuracy.csv або placement.csv')
md=['# Інтелектуальне оброблення відео (ЛР4, заняття 1)','','## Модель','',
'Використано SSD-MobileNet v1 у форматі ONNX з ONNX Model Zoo. Модель виявляє об’єкти COCO; для PerimeterGuard використовується клас `person` (ID 1), поріг 0,30, вхід RGB 300×300. Походження, ліцензійні відомості та SHA-256 наведено в `ai/models/README.md`. Float32 завантажується `ai/download_model.py`; int8 створюється статичним QDQ-квантуванням на 100 кадрах відео. Модель не навчалася заново.','','## Інтеграція','',
'`ai/detect.py` розділяє `pre()`, `infer()` та `post()`. `pipeline/pipeline.py` виконує інференс із частотою 2 Гц, маскує приватну зону до аналізу, накладає рамки та записує час, кількість людей і тривалість інференсу до `results/people.csv`. Конвеєр ЛР2, кодування H.264/AV1 та HLS збережені.','','## Вимірювання','',
'Середовище: '+__import__('platform').platform()+', Python '+__import__('platform').python_version()+'. ONNX Runtime CPUExecutionProvider; edge — 1 потік; server — усі доступні фізичні ядра. Кожен прогін: 20 прогрівальних та 200 вимірювальних кадрів; виконано 3 прогони на кожну конфігурацію. Канал server змодельовано як 1 Мбіт/с і RTT 20 мс; кадр JPEG передається HTTP на localhost, а до виміряного серверного часу додається `8·S/C + RTT`. Це не є вимірюванням фізичного WAN.','','| Місце | Модель | Прогони | Медіана, мс | p95, мс | Пам’ять, МБ | CPU, ядер |','|---|---|---:|---:|---:|---:|---:|']
for r in place:md.append(f"| {r['place']} | {r['model']} | {r['runs']} | {float(r['med_ms']):.2f} | {float(r['p95_ms']):.2f} | {float(r['mem_mb']):.1f} | {float(r['cpu']):.2f} |")
md += ['','## Точність','','Розмітка: 30 рівномірно вибраних кадрів, ручна кількість людей у `results/labels.csv`; допуск — одна особа. A — частка кадрів із похибкою не більше однієї особи; MAE — середня абсолютна похибка; agree — узгодженість int8 із float32.','','| Модель | Кадрів | A | MAE | agree |','|---|---:|---:|---:|---:|']
for r in acc:md.append(f"| {r['model']} | {r['frames']} | {float(r['acc']):.3f} | {float(r['mae']):.2f} | {float(r['agree']):.3f} |")
md += ['','Обмеження: вибірка складається з 30 кадрів одного синтетичного відео; результат не доводить точність на реальних камерах, уночі, за опадів, перекриттів та різних ракурсів.','','## Компроміс і рекомендація','','| Варіант | A | Медіана, мс | p95, мс | Пам’ять, МБ | CPU | Домінує |','|---|---:|---:|---:|---:|---:|---|']
for r in place:md.append(f"| {r['variant']} | {float(r['acc']):.3f} | {float(r['med_ms']):.2f} | {float(r['p95_ms']):.2f} | {float(r['mem_mb']):.1f} | {float(r['cpu']):.2f} | {r['dominated_by']} |")
e=next((r for r in place if r['variant']=='edge_float32'),None);sv=next((r for r in place if r['variant']=='server_float32'),None)
if e and sv:
 edge=float(e['med_ms']); server_rows=[r for r in inf if r['place']=='server' and r['model']=='float32']; server_stages=sum(sum(float(r[k]) for k in ('pre_ms','model_ms','post_ms')) for r in server_rows)/len(server_rows); rtt=20; frame_kb=float(sv['frame_kb']); denom=edge-server_stages-rtt
 if denom>0: cstar=8*frame_kb*1000/(denom/1000)/1e6; ctext=f"За медіанами прогонів C* ≈ {cstar:.2f} Мбіт/с (S={frame_kb:.1f} кБ, RTT=20 мс)."
 else: ctext=f"За виміряними медіанами t_edge={edge:.2f} мс, t_server_compute≈{server_stages:.2f} мс і RTT=20 мс знаменник формули C* від’ємний: сервер не виграє за жодної пропускної здатності за цих параметрів."
else:ctext='C* не обчислено: відсутні edge_float32 або server_float32.'
md += ['',ctext,'','Рекомендація: обирати серед недомінованих варіантів. Периферійний float32 є базовим вибором, якщо A ≥ 0,8 та p95 ≤ 500 мс; це додатковий критерій приймання ЛР4. Якщо ці умови не виконані, рішення не вважається підтвердженим і потрібно переглянути модель/поріг/ресурси. Серверне розміщення доцільне лише за достатньої пропускної здатності та низького RTT.']
(ROOT/'docs/inference.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
# ADR status from measured edge float32
edgeacc=next((float(r['acc']) for r in acc if r['model']=='float32'),0); edgep=float(e['p95_ms']) if e else 1e9
status='Прийнято' if edgeacc>=.8 and edgep<=500 else 'Не підтверджено вимірюваннями'
adr=ROOT/'docs/adr/0007-edge-inference-ssd-mobilenet.md'; text=adr.read_text(encoding='utf-8')
text=text.replace('Пропозиція до підтвердження фактичними локальними вимірюваннями ЛР4.',f'{status}. Локальні результати: A={edgeacc:.3f}, p95={edgep:.2f} мс для edge_float32.')
adr.write_text(text,encoding='utf-8')
print('Оновлено docs/inference.md та ADR-0007 за фактичними CSV.')
