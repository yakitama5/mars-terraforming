"""目視で確認した暖色の二領域を、海と黒い背景から複数の条件で分ける。"""
from timeline import *
import numpy as np

def measure(k,take):
    path=OUT/f'scene04/{take}/frames/{k:04d}.png'
    b,g,r=cv2.split(cv2.imread(str(path))[275:380,800:983].astype('i'))
    rows=[]
    for h in (0,5,10,15,20,25):
        mask=((r-b>h)&(r>18)).astype('uint8')
        c,a,z,u=cv2.connectedComponentsWithStats(mask)
        ids=z[1:,4].argsort()[::-1][:2]+1
        evidence=dict(threshold=h,centers=(u[ids]+[800,275]).tolist(),counts=z[ids,4].tolist(),gap_px=None)
        if len(ids)==2 and min(z[ids,4])>=80:
            d=cv2.distanceTransform((a!=ids[0]).astype('uint8'),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
            evidence['gap_px']=float(d[a==ids[1]].min())
        rows.append(evidence)
    print(k,take,[round(r['gap_px'],2)if r['gap_px']is not None else '-'for r in rows])
    return dict(file=str(path.relative_to(BASE)),sha256=sha(path),rows=rows)

if __name__=='__main__':
    names=sys.argv[1:]or['gesture08','gesture09']
    report={n:{f:measure(f,n)for f in [144,146,150,156]}for n in names}
    dump(OUT/'master_tests'/('chin.json' if len(sys.argv)==1 else f'chin_{names[-1]}.json'),report)
