"""SSD-MobileNet v1: виявлення людей у відео PerimeterGuard."""
from pathlib import Path
import cv2
import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/source.mp4"
MODEL_DIR = ROOT / "ai/models"
MODELS = {"float32": str(MODEL_DIR / "ssd_mobilenet_v1_12.onnx"),
          "int8": str(MODEL_DIR / "ssd_mobilenet_v1_12_int8.onnx")}
SIZE, CLASS_ID, THRESHOLD = 300, 1, 0.30

class Detector:
    """Три окремі стадії: pre(), infer(), post()."""
    def __init__(self, variant="float32", threads=1):
        path = Path(MODELS[variant])
        if not path.exists():
            raise FileNotFoundError(f"Немає моделі {path}. Запустіть setup_lab4.bat або python ai/download_model.py")
        so = ort.SessionOptions()
        so.intra_op_num_threads = int(threads)
        so.inter_op_num_threads = 1
        self.sess = ort.InferenceSession(str(path), so, providers=["CPUExecutionProvider"])
        inp = self.sess.get_inputs()[0]
        self.input_name = inp.name
        self.input_type = inp.type
        self.output_names = [o.name.lower() for o in self.sess.get_outputs()]

    def pre(self, frame):
        small = cv2.resize(frame, (SIZE, SIZE), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        x = rgb[np.newaxis, ...]
        if "float" in self.input_type:
            x = x.astype(np.float32) / 255.0
        return x

    def infer(self, x):
        return self.sess.run(None, {self.input_name: x})

    def post(self, outputs):
        # У різних експортів ONNX Model Zoo порядок виходів відрізняється.
        arrays = [np.asarray(v) for v in outputs]
        boxes = classes = scores = None
        for name, arr in zip(self.output_names, arrays):
            if "box" in name or (arr.ndim >= 3 and arr.shape[-1] == 4): boxes = arr
            elif "class" in name: classes = arr
            elif "score" in name: scores = arr
        if boxes is None or classes is None or scores is None:
            # Канонічний порядок SSD-MobileNet: boxes, classes, scores, num_detections.
            if len(arrays) < 3:
                raise RuntimeError(f"Невідомі виходи моделі: {self.output_names}")
            boxes, classes, scores = arrays[:3]
        boxes = np.asarray(boxes).reshape(-1, 4)
        classes = np.asarray(classes).reshape(-1)
        scores = np.asarray(scores).reshape(-1)
        keep = (classes.astype(np.int64) == CLASS_ID) & (scores >= THRESHOLD)
        return boxes[keep].tolist()

    def __call__(self, frame):
        return self.post(self.infer(self.pre(frame)))

def sample(count, shift=0.0):
    cap = cv2.VideoCapture(str(SRC))
    if not cap.isOpened(): raise RuntimeError(f"Не вдалося відкрити {SRC}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); frames=[]
    for i in range(count):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int((i + shift) * total / count))
        ok, frame = cap.read()
        if ok: frames.append(frame)
    cap.release()
    return frames

if __name__ == "__main__":
    det=Detector("float32",1)
    print("ONNX Runtime:",ort.__version__,"providers:",ort.get_available_providers())
    print("Вход:",det.sess.get_inputs()[0].shape,det.input_type)
    print("Виходи:",[(o.name,o.shape,o.type) for o in det.sess.get_outputs()])
    print("Людей у кадрах:",[len(det(f)) for f in sample(10)])
