# ЛР4 — повна інструкція для Windows, VS Code і Git Bash

## 0. Що потрібно

- Windows 10/11 64-bit; VS Code; Git for Windows (Git Bash); Python 3.12+ (рекомендовано 3.14 x64); FFmpeg з кодерами `libx264` та `libsvtav1`/`libaom-av1`.
- Під час першого запуску потрібен інтернет для встановлення Python-пакетів і завантаження ONNX-моделі (приблизно 30 МБ). Фізична камера не потрібна: використовується `data/source.mp4`.
- Відкрийте Docker Desktop лише для демонстрації частини ЛР3; для ЛР4 inference він не потрібен.

## 1. Розпакування й відкриття

1. Завантажте `PerimeterGuard_LR4_READY.zip` та розпакуйте папку `PerimeterGuard_LR3` на Робочий стіл.
2. Відкрийте VS Code → File → Open Folder… → виберіть `Desktop/PerimeterGuard_LR3`. Відкривати треба саме корінь, де видно `README.md`, `pipeline`, `smart`, `ai`, `docs`.
3. VS Code → Terminal → New Terminal. У списку профілів термінала виберіть **Git Bash**. Усі команди нижче виконуються з кореня репозиторію.

## 2. Перевірка Python та FFmpeg

```bash
python --version
git --version
ffmpeg -version
```

Python має бути 3.12 або новіший. Якщо `python` не знайдено — встановіть Python x64 з python.org, під час інсталяції позначте **Add Python to PATH**, перезапустіть VS Code. Якщо FFmpeg не знайдено — встановіть FFmpeg (наприклад, через `winget install Gyan.FFmpeg`) і перезапустіть термінал.

## 3. Однокнопкове встановлення

У корені проєкту запустіть: `./run_lab4.bat` (у Git Bash можна `cmd.exe /c run_lab4.bat`). Скрипт створює `.venv`, встановлює залежності ЛР2–ЛР4, завантажує модель із ONNX Model Zoo, перевіряє SHA-256, запускає детектор, квантування, 12 вимірювальних прогонів, оцінку точності, зведення та формування звіту. Перший запуск може тривати 10–30 хв залежно від ПК та мережі.

## 4. Ручний запуск поетапно (якщо треба показати викладачу)

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
pip install -r pipeline/requirements.txt
pip install -r smart/requirements.txt
pip install -r ai/requirements.txt
python ai/download_model.py
python ai/detect.py
python pipeline/pipeline.py
python ai/quantize.py
```

Після цього — вимірювання (по три прогони на кожну конфігурацію):

```bash
export EDGE_THREADS=1 UPLINK_KBPS=1000 RTT_MS=20
rm -f results/inference.csv
for i in 1 2 3; do
  for place in edge server; do
    for model in float32 int8; do
      python ai/bench.py "$place" "$model"
    done
  done
done
```

Далі оцінка точності й зведення:

```bash
python ai/accuracy.py
python ai/summary.py
python tools/finalize_lab4.py
python tools/make_lab4_report.py
```

## 5. Що створюється

- `ai/models/ssd_mobilenet_v1_12.onnx` — завантажена модель; `*_int8.onnx` — квантована. Обидві ігноруються Git.
- `results/people.csv` — час аналізу, кількість людей, час кадру.
- `results/inference.csv` — 12 рядків (4 варіанти × 3 прогони).
- `results/accuracy.csv` — A, MAE та узгодженість для float32/int8.
- `results/placement.csv` — агреговане порівняння й домінування.
- `docs/inference.md`, `docs/architecture.md`, ADR-0007 та звіт DOCX.

`results/labels.csv` містить ручні еталонні значення для 30 кадрів із локального тестового відео. Якщо ви переглянете кадри в `data/eval/` та виявите іншу кількість людей, виправте значення у CSV перед `python ai/accuracy.py`. Це єдина ручна перевірка розмітки.

## 6. Перевірка та Git

```bash
git status --short
git ls-files | grep -Ei '\.(mp4|mkv|mov|avi|jpg|onnx)$'
```

Друга команда не повинна показувати відео, кадри чи ONNX-моделі. Додайте тільки вихідний код, документацію та CSV: `git add README.md LAB4_GUIDE.md ai pipeline/pipeline.py docs results/*.csv .gitignore run_lab4.bat tools/make_lab4_report.py`. Потім зробіть два окремі коміти (як вимагає методичка):

```bash
git commit -m "ЛР4: ONNX inference, квантування та вимірювання"
git add README.md docs/diagrams docs/architecture.md docs/inference.md docs/adr/0007-edge-inference-ssd-mobilenet.md
git commit -m "ЛР4: підсумковий архітектурний опис"
git status --short
git push origin main
```

Якщо Git повідомляє `nothing to commit`, це означає, що відповідні зміни вже закомічені. Якщо `rejected` через remote updates, спочатку `git pull --rebase origin main`, вирішіть конфлікти у VS Code і повторіть `git push origin main`.

## 7. Що показати на захисті

1. `python ai/detect.py` — версія ONNX Runtime, вхід/виходи моделі та тестові детекції.
2. `python pipeline/pipeline.py` — інтеграція, рамки, `results/people.csv`.
3. `results/inference.csv` — чотири конфігурації та три прогони.
4. `results/accuracy.csv` і `results/placement.csv` — точність і вибір edge/server.
5. `docs/architecture.md` — підсумок ЛР1–ЛР4, три компроміси та межі прототипу.

## 8. Типові проблеми

- `No module named onnxruntime`: активуйте `.venv` і повторіть `pip install -r ai/requirements.txt`.
- `No matching distribution`: перевірте Python 3.12+ x64 та інтернет.
- SHA-256 не збігається: файл не використовувати; видалити й повторити завантаження.
- `ffmpeg not found`: встановити FFmpeg та перезапустити VS Code.
- HTTP server не запускається: закрийте процес, що зайняв порт 8765, і повторіть.
- Не порівнюйте прогони з різними `UPLINK_KBPS`, `RTT_MS` або `EDGE_THREADS`; видаліть `results/inference.csv` і повторіть усі 12 запусків.
