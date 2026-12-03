from pathlib import Path
import csv, sys
from docx import Document
from docx.shared import Cm, Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import cv2
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'docs/reports/Zvit_LR4_PerimeterGuard.docx'; IMG=ROOT/'docs/reports/assets'; IMG.mkdir(parents=True,exist_ok=True)
def read_csv(p):
 try:
  with (ROOT/p).open(encoding='utf-8') as f:return list(csv.DictReader(f))
 except:return []
def shade(cell,fill):
 tcPr=cell._tc.get_or_add_tcPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),fill); tcPr.append(shd)
def table(doc,headers,rows,widths=None):
 t=doc.add_table(rows=1,cols=len(headers)); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
 for i,h in enumerate(headers):
  c=t.rows[0].cells[i]; c.text=str(h); shade(c,'D9EAF7')
  for r in c.paragraphs[0].runs:r.bold=True
 for row in rows:
  cells=t.add_row().cells
  for i,v in enumerate(row): cells[i].text=str(v); cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
 return t
def p(doc,text='',boldlead=None):
 para=doc.add_paragraph()
 if boldlead and text.startswith(boldlead): para.add_run(boldlead).bold=True; para.add_run(text[len(boldlead):])
 else: para.add_run(text)
 return para
def heading(doc,text,level=1): doc.add_heading(text,level=level)
# figures
# architecture diagram
fig,ax=plt.subplots(figsize=(10,4)); ax.axis('off')
boxes=[('Камера / source.mp4',.02,.58),('OpenCV\npre-process',.22,.58),('ONNX Runtime\nSSD-MobileNet',.43,.58),('Post-process\nperson',.64,.58),('Подія / people.csv',.83,.58),('MQTT sensors',.02,.12),('Edge broker +\nSQLite outbox',.28,.12),('Cloud broker +\ncollector',.56,.12),('SQLite / stats',.83,.12)]
for label,x,y in boxes:
 ax.text(x,y,label,ha='center',va='center',fontsize=9,bbox=dict(boxstyle='round,pad=.6',fc='#eaf2f8',ec='#365f91',lw=1.4),transform=ax.transAxes)
for a,b in [((.09,.58),(.15,.58)),((.29,.58),(.36,.58)),((.50,.58),(.57,.58)),((.71,.58),(.77,.58)),((.10,.12),(.19,.12)),((.37,.12),(.47,.12)),((.66,.12),(.76,.12))]:ax.annotate('',xy=b,xytext=a,xycoords=ax.transAxes,arrowprops=dict(arrowstyle='->',lw=1.4))
ax.text(.5,.92,'Відеоаналітика та окремий канал сенсорної телеметрії',ha='center',fontsize=12,weight='bold',transform=ax.transAxes)
fig.savefig(IMG/'architecture.png',dpi=180,bbox_inches='tight');plt.close(fig)
# sample frame contact sheet
cap=cv2.VideoCapture(str(ROOT/'data/source.mp4')); total=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); thumbs=[]
for i in range(30):
 cap.set(cv2.CAP_PROP_POS_FRAMES,int(i*total/30)); ok,fr=cap.read()
 if ok:
  fr=cv2.resize(fr,(320,180)); cv2.putText(fr,f'#{i:02d}',(8,24),cv2.FONT_HERSHEY_SIMPLEX,.7,(0,0,255),2); thumbs.append(cv2.cvtColor(fr,cv2.COLOR_BGR2RGB))
cap.release()
if thumbs:
 fig,axs=plt.subplots(5,6,figsize=(12,7))
 for ax,im in zip(axs.flat,thumbs):ax.imshow(im);ax.axis('off')
 fig.suptitle('30 рівномірно вибраних кадрів для оцінювання',fontsize=13);fig.tight_layout();fig.savefig(IMG/'eval_frames.png',dpi=150);plt.close(fig)
# inference chart if data available
inf=read_csv('results/inference.csv'); acc=read_csv('results/accuracy.csv'); place=read_csv('results/placement.csv'); labels=read_csv('results/labels.csv'); people=read_csv('results/people.csv')
if place:
 fig,ax=plt.subplots(figsize=(8,4)); names=[r['variant'] for r in place]; vals=[float(r['p95_ms']) for r in place]
 ax.bar(names,vals);ax.set_ylabel('p95, ms');ax.set_title('Порівняння p95 часу кадру');ax.tick_params(axis='x',rotation=15);fig.tight_layout();fig.savefig(IMG/'placement.png',dpi=160);plt.close(fig)
else:
 fig,ax=plt.subplots(figsize=(8,3));ax.axis('off');ax.text(.5,.6,'Після локального запуску run_lab4.bat\nграфік буде побудовано за results/placement.csv',ha='center',va='center',fontsize=13);fig.savefig(IMG/'placement.png',dpi=160,bbox_inches='tight');plt.close(fig)
# doc setup
doc=Document(); sec=doc.sections[0]; sec.top_margin=Cm(1.8);sec.bottom_margin=Cm(1.8);sec.left_margin=Cm(2.2);sec.right_margin=Cm(1.5)
styles=doc.styles; styles['Normal'].font.name='Times New Roman';styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman');styles['Normal'].font.size=Pt(12)
for sn in ['Heading 1','Heading 2','Heading 3']:
 styles[sn].font.name='Times New Roman';styles[sn]._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman')
# cover
for line in ['МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ','НАЦІОНАЛЬНИЙ ТЕХНІЧНИЙ УНІВЕРСИТЕТ УКРАЇНИ','«КИЇВСЬКИЙ ПОЛІТЕХНІЧНИЙ ІНСТИТУТ ІМЕНІ ІГОРЯ СІКОРСЬКОГО»','Факультет програмних систем та прикладної математики','Кафедра програмного забезпечення комп’ютерних систем']:
 para=doc.add_paragraph(line);para.alignment=WD_ALIGN_PARAGRAPH.CENTER
 if line.startswith('НАЦІОНАЛЬНИЙ'): para.runs[0].bold=True
for _ in range(3):doc.add_paragraph('')
para=doc.add_paragraph('ЗВІТ');para.alignment=WD_ALIGN_PARAGRAPH.CENTER;para.runs[0].bold=True;para.runs[0].font.size=Pt(18)
para=doc.add_paragraph('до лабораторної роботи № 4');para.alignment=WD_ALIGN_PARAGRAPH.CENTER;para.runs[0].bold=True;para.runs[0].font.size=Pt(16)
para=doc.add_paragraph('з дисципліни «Архітектури мультимедійних та смартсистем»');para.alignment=WD_ALIGN_PARAGRAPH.CENTER
para=doc.add_paragraph('Тема: «Інтелектуальне оброблення медіаданих на периферії та захист комплексної роботи»');para.alignment=WD_ALIGN_PARAGRAPH.CENTER
for _ in range(4):doc.add_paragraph('')
for line in ['Виконав студент 1 курсу магістратури групи КП-61мп','Любченко Іоанн Миколайович','','КИЇВ 2026']:
 para=doc.add_paragraph(line);para.alignment=WD_ALIGN_PARAGRAPH.RIGHT
# page 2

doc.add_page_break();heading(doc,'Мета та завдання роботи')
p(doc,'Мета роботи — інтегрувати інтелектуальне оброблення відео в конвеєр PerimeterGuard та обґрунтувати місце виконання моделі вимірюваннями точності, затримки, пам’яті й процесора. ЛР4 завершує комплекс лабораторних робіт №1–4 у тій самій предметній області — відеоспостереження за периметром.')
table(doc,['Напрям','Реалізація'],[['Модель','SSD-MobileNet v1 у форматі ONNX, клас COCO person'],['Інтеграція','ONNX Runtime у pipeline/pipeline.py, аналіз 2 кадри/с'],['Квантування','Статичне float32 → int8, формат QDQ'],['Порівняння','Edge/server × float32/int8, три прогони кожної конфігурації'],['Точність','30 кадрів, ручна розмітка, допуск ±1 особа'],['Архітектура','ADR-0007 та підсумковий опис ЛР1–ЛР4']])
heading(doc,'1. Місце ЛР4 у комплексній системі')
p(doc,'ЛР1 визначила контекст, вимоги та архітектурні рішення. ЛР2 реалізувала відеоконвеєр, кодування та HLS. ЛР3 додала MQTT-телеметрію, edge–cloud розгортання та буферизацію. ЛР4 додає модель комп’ютерного зору та завершує архітектурний опис.')
doc.add_picture(str(IMG/'architecture.png'),width=Inches(6.3));doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
p(doc,'Рисунок 1 — Узагальнене подання відеоаналітики та каналу телеметрії.')
# page3

doc.add_page_break();heading(doc,'2. Вибір та інтеграція моделі')
p(doc,'Для виявлення людей використано готову модель SSD-MobileNet v1 з ONNX Model Zoo. Модель не навчалася заново. Використовується клас COCO person (ID 1), вхідний тензор 300×300 у форматі RGB та поріг упевненості 0,30. Походження, SHA-256, ліцензійні відомості та спосіб завантаження наведено в ai/models/README.md.')
table(doc,['Етап','Опис'],[['Pre-processing','Зміна розміру кадру до 300×300, BGR → RGB, формування batch'],['Inference','Виконання ONNX-моделі через ONNX Runtime CPUExecutionProvider'],['Post-processing','Відбір детекцій класу person з confidence ≥ 0,30'],['Вихід','Рамки об’єктів і кількість людей у кадрі']])
p(doc,'У pipeline/pipeline.py модель викликається з частотою 2 Гц. Між кадрами аналізу відображається останній результат. Результати записуються у results/people.csv з часом, кількістю людей і тривалістю інференсу. Наявне в ЛР2 маскування приватної зони та кодування відео збережені.')
heading(doc,'3. Конвеєр оброблення',2)
doc.add_picture(str(IMG/'eval_frames.png'),width=Inches(6.4));doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
p(doc,'Рисунок 2 — Рівномірна вибірка з 30 кадрів вихідного відео, використана для контрольної розмітки.')
# page4

doc.add_page_break();heading(doc,'4. Протокол вимірювань')
p(doc,'Порівнюються чотири варіанти: edge_float32, edge_int8, server_float32 та server_int8. Для кожного передбачено 20 прогрівальних запусків і 200 вимірювань; виконуються три незалежні прогони. Усі результати додаються до results/inference.csv.')
table(doc,['Параметр','Значення / спосіб'],[['Edge threads','1 потік (EDGE_THREADS=1)'],['Канал server','1 Мбіт/с (UPLINK_KBPS=1000)'],['RTT','20 мс'],['Передавання кадру','JPEG через HTTP до localhost; мережевий доданок 8·S/C + RTT'],['Латентність','медіана етапів, медіана та p95 повного часу кадру'],['Ресурси','RSS приріст у МБ та CPU у ядрах'],['Рушій','ONNX Runtime CPUExecutionProvider']])
p(doc,'Важливе обмеження: серверний варіант виконується окремим процесом на тому самому комп’ютері. Час каналу додається розрахунково, тому це контрольоване порівняння, а не вимірювання фізичної мережі. Фактичні числа залежать від процесора, ОС і фонових процесів.')
heading(doc,'5. Результати вимірювань',2)
if inf:
 rows=[[r.get(k,'') for k in ['place','model','threads','med_ms','p95_ms','mem_mb','cpu']] for r in inf]
 table(doc,['Місце','Модель','Потоки','Медіана, мс','p95, мс','RSS, МБ','CPU'],rows[:12])
else:
 p(doc,'Локальні вимірювання ще не виконані в середовищі автора звіту. Після запуску run_lab4.bat ця таблиця автоматично заповнюється з results/inference.csv. У звіт не підставляються чужі контрольні значення з методички як власні вимірювання.')
doc.add_picture(str(IMG/'placement.png'),width=Inches(5.8));doc.paragraphs[-1].alignment=WD_ALIGN_PARAGRAPH.CENTER
p(doc,'Рисунок 3 — p95 часу кадру для чотирьох конфігурацій (після локального запуску).')
# page5

doc.add_page_break();heading(doc,'6. Оцінювання точності')
p(doc,'Для оцінювання створено 30 рівномірно вибраних кадрів з data/source.mp4 та еталонну кількість людей у results/labels.csv. Метрика A — частка кадрів, на яких похибка підрахунку не перевищує одну особу. Додатково розраховується MAE — середня абсолютна похибка, а agree — частка кадрів, у яких int8 дає той самий результат, що float32.')
table(doc,['Метрика','Визначення'],[['A','N кадрів з |prediction − ground truth| ≤ 1 / 30'],['MAE','Середнє значення |prediction − ground truth|'],['agree','Частка однакових підрахунків int8 і float32']])
if acc:
 table(doc,['Модель','Кадрів','A','MAE','Збіг з float32'],[[r['model'],r['frames'],r['acc'],r['mae'],r['agree']] for r in acc])
else:p(doc,'Результат accuracy.csv формується командою python ai/accuracy.py після локального встановлення ONNX Runtime і завантаження моделі.')
p(doc,'Обмеження: оцінка виконується лише на 30 кадрах одного синтетичного відео. Вона не гарантує точності на реальних камерах, за складного освітлення, опадів, перекриттів та різних відстаней. Еталонні значення у labels.csv потрібно звірити з кадрами у data/eval/ перед захистом.')
# page6

doc.add_page_break();heading(doc,'7. Порівняння розміщень і архітектурна рекомендація')
if place:
 table(doc,['Варіант','A','Медіана, мс','p95, мс','Пам’ять, МБ','CPU','Домінує'],[[r['variant'],r['acc'],r['med_ms'],r['p95_ms'],r['mem_mb'],r['cpu'],r['dominated_by']] for r in place])
else:p(doc,'Порівняльна таблиця формується ai/summary.py у results/placement.csv після трьох прогонів кожного з чотирьох варіантів та оцінювання точності.')
p(doc,'Варіант A домінує B, якщо він не гірший за точністю, p95, пам’яттю та CPU і кращий хоча б за одним показником. Остаточний вибір робиться з недомінованих варіантів з урахуванням вимоги точності та бюджету кадру 500 мс. Для серверного розміщення враховується передавання JPEG: C* = 8·S / (t_edge − t_server − RTT), якщо знаменник додатний.')
p(doc,'ADR-0007 рекомендує периферійне виконання як базовий варіант, оскільки воно не передає відеокадри мережею та зменшує залежність від WAN. Остаточний статус рішення слід підтвердити локальними результатами accuracy.csv та placement.csv; якщо точність не досягає цілі, потрібно переглянути модель або поріг.')
# page7

doc.add_page_break();heading(doc,'8. Підсумкова архітектура ЛР1–ЛР4')
table(doc,['Лабораторна','Внесок у комплексну систему','Докази'],[['ЛР1','Контекст, вимоги, зацікавлені сторони, ADR-0001…0003','docs/requirements.md, docs/diagrams/'],['ЛР2','Відеоконвеєр, кодування, HLS та QoE','pipeline/, stream/, results/encoding.csv, results/qoe.csv'],['ЛР3','MQTT, сенсори, edge–cloud, SQLite outbox, навантаження','smart/, docs/telemetry.md, docs/deployment.md'],['ЛР4','ONNX-детекція, квантування, вимірювання, ADR-0007','ai/, results/people.csv, inference.csv, accuracy.csv, placement.csv']])
heading(doc,'Основні компроміси',2)
p(doc,'1. ЛР2: параметри кодування впливають на якість зображення, розмір потоку та час кодування. 2. ЛР3: буферизація підвищує стійкість до розриву зв’язку, але збільшує час доставки накопичених повідомлень. 3. ЛР4: квантування int8 може зменшити час інференсу й пам’ять, але погіршити точність; серверне виконання додає час передавання JPEG.')
heading(doc,'Обмеження прототипу',2)
p(doc,'Не перевірено реальний NPU, фізичний WAN, повну наскрізну затримку від камери до тривоги, 30-денне зберігання та промислову точність на різних сценах. Модель SSD-MobileNet виявляє клас person, але сама по собі не визначає факт проникнення в заборонену зону — для цього потрібні правила зони та логіка події.')
# page8

doc.add_page_break();heading(doc,'Висновки')
p(doc,'У межах ЛР4 підготовлено інтеграцію готової ONNX-моделі SSD-MobileNet v1 у відеоконвеєр PerimeterGuard. Інференс розділено на попереднє оброблення, виконання моделі та постоброблення. Додано статичне квантування float32 → int8, вимірювання edge/server, оцінювання точності за розміченими кадрами та агрегування результатів із перевіркою домінування за Парето.')
p(doc,'Лабораторна робота завершує комплекс ЛР1–ЛР4: від формування вимог та архітектурних подань — до відеоконвеєра, MQTT-телеметрії, периферійної аналітики та підсумкової архітектурної рекомендації. Межі прототипу та неперевірені вимоги явно задокументовані.')
heading(doc,'Додаток. Основні команди демонстрації',2)
for cmd in ['python ai/detect.py','python pipeline/pipeline.py','python ai/quantize.py','python ai/bench.py edge float32','python ai/accuracy.py','python ai/summary.py','git status --short']:
 para=doc.add_paragraph();run=para.add_run(cmd);run.font.name='Consolas';run.font.size=Pt(10)
p(doc,'Підсумкові артефакти: docs/inference.md, docs/adr/0007-edge-inference-ssd-mobilenet.md, docs/architecture.md та оновлені діаграми у docs/diagrams/.')
# footer page numbers
for section in doc.sections:
 footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
 run=footer.add_run('PerimeterGuard · ЛР4 · ')
 fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)
OUT.parent.mkdir(parents=True,exist_ok=True);doc.save(OUT);print(OUT)
