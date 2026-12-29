"""同じ紙面上で定規の縁と筆線の実距離、カメラ別の見切れ、離紙中の接触を照合。"""
import sys
from compare import ROOT,json,np,compare
from sections import OLD
from fitting import Patches
from inspect_trace import track
from PIL import Image,ImageDraw

def qa(data):
    folder=ROOT/data
    docs=json.loads((folder/'report.json').read_text())
    r={row['f']:row for row in docs}
    draw=[v for v in docs if 269<=v['f']<=307.5]
    rel=[v for v in docs if 307.5<=v['f']<=325]
    assert not any(v['issues']or any(v['inside'].values())for v in docs)
    assert len(draw)==393
    def interval(a):return [min(a),max(a)]
    summary=dict(samples=len(r),writing=len(draw),release=len(rel),
        gap_mm=interval([v['guide_mm']for v in draw]),
        ruler=dict(travel_mm=float(np.linalg.norm(np.ptp([v['ruler'][0]for v in draw],axis=0))*1000)),
        distance_mm={v['f']:v['guide_mm']for v in docs if v['f']in (270,290,307,307.5,308,309,310,311,312,315,325)})
    for k in ('LIndex','LMid','LRing','LLimb'):
        summary['ruler'][k]=interval([v['d'][k+'/ruler']for v in draw])
    summary['after_312_mm']=interval([v['guide_mm']for v in rel if v['f']>=312])
    summary['after_191_hand_gap_mm']=interval([v['d']['LLimb/ruler']for v in docs if 191<=v['f']<=381])
    topology=np.load(OLD/'topology.npz')
    for f in (270,290,307,307.5):
        a=np.load(folder/f'{int(f*32):07}.npz')
        def patch(key,tag):
            t=topology[tag]
            bb=Patches(t,np.arange(len(t)))
            bb.coords=a[key].astype('d')
            bb.update(bb.coords)
            return bb
        d=patch('rule','ruler').gap(patch('pen','pencil'))
        assert abs(d-r[f]['guide_mm'])<.001
    fixed=np.load(folder/'0010400.npz')['rule'].astype('d')*1000
    stats=summary['edge_projection_mm']={}
    n=np.array([.286,1.,0.])
    n/=np.linalg.norm(n)
    theta=np.deg2rad(63)
    c,s=np.cos(theta),np.sin(theta)
    origin=[205,397,782.5]
    stats['side']=float(((fixed-origin)@n).max())
    for group in ('frames','trace'):
        for f in ([270,290,307,312,325]if group=='frames'else[290,307,325]):
            v=json.loads((ROOT/'gesture03'/group/f'{f:04}.json').read_text())
            eye=(np.array(v['camera']['position_m'])-[94.09386533,22.93312233,-15.22000038])@np.array([[c,-s,0],[s,c,0],[0,0,1]])*1000
            projection=eye+(fixed-eye)*((782.5-eye[2])/(fixed[:,2]-eye[2]))[:,None]
            stats[group+str(f)]=float(((projection-origin)@n).max())
    print(summary)
    (folder/'guidance.json').write_text(json.dumps(summary,indent=2))
def compare_takes(current):
    compare('gesture03',current,'frames:120,230,270,290,307,312,315,318,325,350')
    compare('gesture03',current,'trace:290,307,325;side:307,312,315,318,325;cuff:307,325,350','details-')
    track('gesture03',current)
if __name__=='__main__':
    if sys.argv[1].startswith('motion'):qa(sys.argv[1])
    else:compare_takes(sys.argv[1])
