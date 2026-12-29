"""旧撮影の手前の虹彩を原画上の青成分ピークと照合。撮影前は旧のみ、撮影後は新旧両方を指定。"""
from motion11Delta import ROOT,np,json,sys
from PIL import Image
import hashlib
folder=ROOT/'motion11'
def collect(data,take):
    report={}
    for f in ('130','134','138','144','150'):
        path=ROOT/take/'regard'/f'{int(f):04}.png'
        x=data[f]['L']
        cx,cy=np.rint(x['iris_px']).astype(int)
        p=np.asarray(Image.open(path)).astype(float)
        region=p[cy-12:cy+13,cx-9:cx+10,2]
        y0,x0=np.unravel_index(region.argmax(),region.shape)
        peak=np.array([int(cx+x0-9),int(cy+y0-12)])
        rgb=p[peak[1],peak[0],:3]
        delta=peak-[cx,cy]
        observed=np.array(x['offset_px'])+peak-x['iris_px']
        report[f]=dict(sha=hashlib.sha256(path.read_bytes()).hexdigest(),predicted_px=x['iris_px'],
            peak=peak.tolist(),peak_rgb=rgb.tolist(),distance_px=float(np.linalg.norm(delta)),offset_from_center_px=observed.tolist())
        print(take,f,peak,observed.round(2),rgb,np.linalg.norm(delta))
    return report
if __name__=='__main__':
    data=json.loads((folder/'iris.json').read_text())
    for key,t in zip(('motion10','motion11'),sys.argv[1:]):
        a=collect(data[key],t)
        path=folder/(t+'-pixels.json')
        if path.exists():assert a==json.loads(path.read_text())
        else:path.write_text(json.dumps(a,indent=2))
