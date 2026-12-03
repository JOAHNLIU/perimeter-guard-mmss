"""Вимірювання edge/server × float32/int8; один запуск додає один рядок CSV."""
import csv,json,os,subprocess,sys,time,urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
import cv2,numpy as np,psutil
from detect import Detector,sample
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'results/inference.csv'
N,WARMUP=200,20; EDGE_THREADS=int(os.getenv('EDGE_THREADS','1'))
UPLINK=float(os.getenv('UPLINK_KBPS','1000'))*1000; RTT=float(os.getenv('RTT_MS','20'))/1000
URL='http://127.0.0.1:8765/'
COLS=['place','model','threads','n','pre_ms','model_ms','post_ms','net_ms','med_ms','p95_ms','mem_mb','cpu','frame_kb']
def stages(det,frame):
 t=time.perf_counter(); x=det.pre(frame); a=time.perf_counter(); y=det.infer(x); b=time.perf_counter(); det.post(y); c=time.perf_counter()
 return [a-t,b-a,c-b]
def serve(variant):
 holder=[]
 class H(BaseHTTPRequestHandler):
  def reply(self,b): self.send_response(200); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
  def do_GET(self): self.reply(str(os.getpid()).encode())
  def do_POST(self):
   body=self.rfile.read(int(self.headers['Content-Length']))
   if not holder: holder.append(Detector(variant,0))
   t=time.perf_counter(); frame=cv2.imdecode(np.frombuffer(body,np.uint8),cv2.IMREAD_COLOR); vals=stages(holder[0],frame); vals[0]+=time.perf_counter()-t-sum(vals); self.reply(json.dumps(vals).encode())
  def log_message(self,*a): pass
 HTTPServer(('127.0.0.1',8765),H).serve_forever()
def start_server(v):
 p=subprocess.Popen([sys.executable,__file__,'serve',v],cwd=ROOT)
 for _ in range(150):
  try:
   with urllib.request.urlopen(URL,timeout=.5) as r: return p,int(r.read())
  except Exception: time.sleep(.2)
 p.terminate(); raise RuntimeError('HTTP inference server did not start')
def measure(place,variant):
 server,pid=start_server(variant) if place=='server' else (None,None)
 proc=psutil.Process(pid or os.getpid()); threads=EDGE_THREADS if place=='edge' else 0
 rss0=peak=proc.memory_info().rss; det=Detector(variant,threads) if place=='edge' else None
 def run(frame):
  if place=='edge': return stages(det,frame)+[0.0],0
  t=time.perf_counter(); jpg=cv2.imencode('.jpg',frame)[1].tobytes(); enc=time.perf_counter()-t
  with urllib.request.urlopen(URL,data=jpg,timeout=20) as r: vals=json.load(r)
  local=time.perf_counter()-t-enc-sum(vals); net=local+8*len(jpg)/UPLINK+RTT
  return vals+[net],len(jpg)
 try:
  black=np.zeros((480,640,3),np.uint8)
  for _ in range(WARMUP): run(black); peak=max(peak,proc.memory_info().rss)
  frames=sample(50); cpu0=sum(proc.cpu_times()[:2]); wall=time.perf_counter(); results=[run(frames[i%len(frames)]) for i in range(N)]
  cpu=(sum(proc.cpu_times()[:2])-cpu0)/(time.perf_counter()-wall)
 finally:
  if server: server.terminate(); server.wait(timeout=5)
 arr=np.array([x[0] for x in results])*1000; total=arr.sum(axis=1); sizes=[x[1] for x in results if x[1]]
 row=[place,variant,threads or (psutil.cpu_count(logical=False) or 1),N,*np.median(arr,axis=0).round(2),round(float(np.median(total)),2),round(float(np.percentile(total,95)),2),round((peak-rss0)/1e6,1),round(cpu,2),round(float(np.mean(sizes))/1000,1) if sizes else 0]
 OUT.parent.mkdir(exist_ok=True)
 new=not OUT.exists()
 with OUT.open('a',newline='',encoding='utf-8') as f:
  w=csv.writer(f)
  if new:w.writerow(COLS)
  w.writerow(row)
 print(dict(zip(COLS,row)))
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='serve': serve(sys.argv[2])
 else:
  if len(sys.argv)!=3 or sys.argv[1] not in ('edge','server') or sys.argv[2] not in ('float32','int8'): raise SystemExit('Usage: python ai/bench.py edge|server float32|int8')
  measure(sys.argv[1],sys.argv[2])
