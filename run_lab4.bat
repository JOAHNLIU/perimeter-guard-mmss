@echo off
setlocal
cd /d "%~dp0"
echo === PerimeterGuard Lab 4: setup and full run ===
where python >nul 2>nul || (echo Python 3.12+ is required and must be on PATH. & pause & exit /b 1)
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat || exit /b 1
python -m pip install --upgrade pip || exit /b 1
pip install -r pipeline\requirements.txt || exit /b 1
pip install -r smart\requirements.txt || exit /b 1
pip install -r ai\requirements.txt || exit /b 1
python ai\download_model.py || exit /b 1
python ai\detect.py || exit /b 1
python pipeline\pipeline.py || exit /b 1
python ai\quantize.py || exit /b 1
set EDGE_THREADS=1
set UPLINK_KBPS=1000
set RTT_MS=20
if exist results\inference.csv del results\inference.csv
for %%I in (1 2 3) do (
  for %%P in (edge server) do (
    for %%M in (float32 int8) do (
      python ai\bench.py %%P %%M || exit /b 1
    )
  )
)
python ai\accuracy.py || exit /b 1
python ai\summary.py || exit /b 1
python tools\finalize_lab4.py || exit /b 1
python tools\make_lab4_report.py || exit /b 1
echo.
echo === Lab 4 completed. Review results\ and docs\ ===
echo Open docs\reports\Zvit_LR4_PerimeterGuard.docx
pause
