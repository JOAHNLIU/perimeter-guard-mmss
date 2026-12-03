"""Статичне квантування SSD-MobileNet float32 -> int8 (QDQ)."""
import os, sys
from pathlib import Path
from onnxruntime.quantization import CalibrationDataReader, QuantFormat, quantize_static
from detect import MODELS, Detector, sample
class Reader(CalibrationDataReader):
    def __init__(self,det,frames): self.name=det.input_name; self.data=iter([det.pre(f) for f in frames])
    def get_next(self):
        x=next(self.data,None); return None if x is None else {self.name:x}
if __name__=='__main__':
    det=Detector('float32',1)
    quantize_static(MODELS['float32'],MODELS['int8'],Reader(det,sample(100,shift=.5)),
        quant_format=QuantFormat.QDQ,op_types_to_quantize=['Conv'])
    for k,p in MODELS.items(): print(f'{k}: {Path(p).stat().st_size/1e6:.2f} MB')
