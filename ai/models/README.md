# Модель SSD-MobileNet v1 (ONNX)

- Призначення: виявлення об'єктів класу `person` у кадрі відеоспостереження за периметром.
- Джерело: [ONNX Model Zoo — SSD-MobileNet v1](https://github.com/onnx/models/tree/main/validated/vision/object_detection_segmentation/ssd-mobilenetv1/model).
- Файл: `ssd_mobilenet_v1_12.onnx`.
- Завантаження: `https://github.com/onnx/models/raw/main/validated/vision/object_detection_segmentation/ssd-mobilenetv1/model/ssd_mobilenet_v1_12.onnx`.
- Ліцензія: MIT (перевіряється за README моделі в ONNX Model Zoo; у разі зміни джерела перевірити ліцензію до розповсюдження).
- SHA-256: `b8fba5e404077d4048d27fcd1667e85e27e192eb9bf51e696c46a3acd7d21058`.
- Вхід: `uint8`, NHWC, `1×300×300×3`, RGB.
- Виходи: рамки, класи, оцінки впевненості та/або кількість детекцій (імена/порядок перевіряються з метаданих ONNX Runtime).
- Використаний клас COCO: `1` — person; поріг упевненості: `0.30`.
- Варіант `int8` генерується локально скриптом `ai/quantize.py` (QDQ, статичне калібрування на 100 кадрах власного відео); модельні файли не комітяться.

Файли `.onnx` навмисно не зберігаються в Git: вони відтворювано завантажуються або генеруються локально.
