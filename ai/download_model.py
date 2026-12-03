"""Завантажує офіційну ONNX-модель і перевіряє SHA-256."""
from pathlib import Path
from urllib.request import urlretrieve
import hashlib
URL="https://github.com/onnx/models/raw/main/validated/vision/object_detection_segmentation/ssd-mobilenetv1/model/ssd_mobilenet_v1_12.onnx"
SHA="b8fba5e404077d4048d27fcd1667e85e27e192eb9bf51e696c46a3acd7d21058"
OUT=Path(__file__).resolve().parent/'models/ssd_mobilenet_v1_12.onnx'
OUT.parent.mkdir(parents=True,exist_ok=True)
if not OUT.exists():
 print('Завантаження SSD-MobileNet v1 з ONNX Model Zoo...')
 urlretrieve(URL,OUT)
digest=hashlib.sha256(OUT.read_bytes()).hexdigest()
if digest!=SHA:
 OUT.unlink(missing_ok=True)
 raise SystemExit(f'Помилка SHA-256: {digest}; очікувалося {SHA}')
print(f'Модель готова: {OUT} ({OUT.stat().st_size/1e6:.1f} MB), SHA-256 OK')
