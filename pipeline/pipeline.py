"""Конвеєр «декодування — перетворення — кодування» і вимірювання якості.

Запуск з кореня репозиторію: python pipeline/pipeline.py
Вхід: data/source.mp4
Вихід: data/reference.mkv, data/out/*.mp4, results/encoding.csv

Предметна область — PerimeterGuard (відеоспостереження за периметром):
перетворення process() маскує приватну зону кадру й додає мітку часу.
"""
import csv
import os
import re
import subprocess
import time
import sys
from pathlib import Path

import cv2

SRC = Path("data/source.mp4")
REF = Path("data/reference.mkv")  # еталон: перетворені кадри без втрат
OUT = Path("data/out")
CSV_FILE = Path("results/encoding.csv")
PEOPLE_CSV = Path("results/people.csv")

# ЛР4: інференс SSD-MobileNet v1 виконується на кожному півсекундному інтервалі.
sys.path.insert(0, str(Path("ai").resolve()))
from detect import Detector  # noqa: E402
MODEL, THREADS = "float32", 1
ANALYSIS_FPS = 2
DETECTOR = Detector(MODEL, THREADS)
AI_STATE = {"boxes": [], "rows": [], "next_t": 0.0}

# Параметри перетворення (нефункційні вимоги ЛР 1: периметр, 10-15 кадр/с)
WIDTH, HEIGHT, FPS = 1280, 720, 15
SECONDS = 20  # тривалість фрагмента для порівняння, с
DEPTH = 24  # біт на піксель нестисненого кадру (BGR)

# Приватна зона (частка кадру): x1, y1, x2, y2. Це ділянка за огорожею,
# де за FR-05 запис і аналітика заборонені.
PRIVATE_ZONE = (0.70, 0.12, 0.98, 0.40)

os.environ.setdefault("SVT_LOG", "1")  # без службових повідомлень SVT-AV1

# Алгоритмічні варіанти: назва, кодек, цільовий бітрейт.
# За 1000 і 2000 кбіт/с обидва кодеки впиралися в стелю якості (SSIM > 0,997),
# тому для цієї сцени (720p, 15 кадр/с) обрано 200 і 400 кбіт/с.
VARIANTS = [
    ("h264_200k", "h264", "200k"),
    ("h264_400k", "h264", "400k"),
    ("av1_200k", "av1", "200k"),
    ("av1_400k", "av1", "400k"),
]


def process(frame, t):
    """Маскує приватну зону, додає час і результат ONNX-детекції."""
    h, w = frame.shape[:2]
    x1, y1 = int(PRIVATE_ZONE[0] * w), int(PRIVATE_ZONE[1] * h)
    x2, y2 = int(PRIVATE_ZONE[2] * w), int(PRIVATE_ZONE[3] * h)
    # Важливо: приватну зону маскуємо ДО інференсу, а не лише на вихідному відео.
    cv2.rectangle(frame, (x1,y1), (x2,y2), (0,0,0), -1)
    if t + 1e-6 >= AI_STATE["next_t"]:
        tick = time.perf_counter()
        AI_STATE["boxes"] = DETECTOR(frame)
        elapsed = (time.perf_counter() - tick) * 1000
        AI_STATE["rows"].append((f"{t:.2f}", len(AI_STATE["boxes"]), round(elapsed, 2)))
        AI_STATE["next_t"] += 1.0 / ANALYSIS_FPS
    for y0, x0, y1b, x1b in AI_STATE["boxes"]:
        cv2.rectangle(frame, (int(x0*w), int(y0*h)), (int(x1b*w), int(y1b*h)), (0,255,0), 2)
    cv2.putText(frame, f"{t:6.2f}s people: {len(AI_STATE['boxes'])}",
                (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255,255,255), 2, cv2.LINE_AA)
    return frame


def transform():
    """Декодування (OpenCV) -> перетворення -> еталон без втрат (FFmpeg)."""
    cap = cv2.VideoCapture(str(SRC))
    if not cap.isOpened():
        raise SystemExit(f"Не вдалося відкрити {SRC}")
    src_fps = cap.get(cv2.CAP_PROP_FPS)
    if src_fps < FPS:
        raise SystemExit(f"FPS = {FPS} більша за частоту джерела {src_fps}")
    step = src_fps / FPS  # скільки вхідних кадрів на один вихідний
    writer = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "bgr24",
         "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-qp", "0", "-preset", "ultrafast",
         "-pix_fmt", "yuv420p", str(REF)],
        stdin=subprocess.PIPE)
    index, frames, next_index = 0, 0, 0.0
    while frames < SECONDS * FPS:
        ok, frame = cap.read()  # декодування
        if not ok:
            break
        index += 1
        if index - 1 < next_index:  # зменшення частоти кадрів
            continue
        next_index += step
        frame = cv2.resize(frame, (WIDTH, HEIGHT),
                           interpolation=cv2.INTER_AREA)
        writer.stdin.write(process(frame, frames / FPS).tobytes())
        frames += 1
    cap.release()
    writer.stdin.close()
    writer.wait()
    return frames


def av1_encoder():
    """Обирає наявний кодер AV1: SVT-AV1, а якщо його немає — libaom."""
    names = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"],
                           capture_output=True, text=True).stdout
    if "libsvtav1" in names:
        return ["-c:v", "libsvtav1", "-preset", "8"]
    if "libaom-av1" in names:
        return ["-c:v", "libaom-av1", "-cpu-used", "6", "-row-mt", "1"]
    raise SystemExit("У збірці FFmpeg немає кодера AV1")


def encode(codec, bitrate, out):
    """Кодування еталона одним варіантом; повертає час кодування, с."""
    args = (["-c:v", "libx264", "-preset", "medium"] if codec == "h264"
            else av1_encoder())
    start = time.perf_counter()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(REF),
                    *args, "-b:v", bitrate, "-an", str(out)], check=True)
    return time.perf_counter() - start


def quality(out):
    """PSNR (дБ) і SSIM закодованого файлу відносно еталона засобами FFmpeg."""
    result = {}
    for name, pattern in (("psnr", r"average:(\S+)"), ("ssim", r"All:(\S+)")):
        cmd = ["ffmpeg", "-hide_banner", "-i", str(out), "-i", str(REF),
               "-lavfi", name, "-f", "null", "-"]
        log = subprocess.run(cmd, capture_output=True, text=True).stderr
        result[name] = float(re.findall(pattern, log)[-1])
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CSV_FILE.parent.mkdir(parents=True, exist_ok=True)
    AI_STATE["boxes"], AI_STATE["rows"], AI_STATE["next_t"] = [], [], 0.0
    frames = transform()
    with PEOPLE_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["t_s", "people", "frame_ms"])
        writer.writerows(AI_STATE["rows"])
    duration = frames / FPS
    raw_kbps = WIDTH * HEIGHT * FPS * DEPTH / 1000
    print(f"Еталон: {frames} кадрів, {duration:.1f} с, "
          f"{WIDTH}x{HEIGHT}, {FPS} кадр/с")
    rows = []
    for name, codec, bitrate in VARIANTS:
        out = OUT / f"{name}.mp4"
        seconds = encode(codec, bitrate, out)
        size = out.stat().st_size
        kbps = size * 8 / duration / 1000
        q = quality(out)
        rows.append({
            "variant": name, "codec": codec,
            "target_kbps": int(bitrate[:-1]), "size_kb": round(size / 1024),
            "actual_kbps": round(kbps), "compression": round(raw_kbps / kbps),
            "encode_s": round(seconds, 1), "psnr_db": round(q["psnr"], 2),
            "ssim": round(q["ssim"], 4)})
        print(rows[-1])
    with CSV_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Результати: {CSV_FILE}")


if __name__ == "__main__":
    main()
