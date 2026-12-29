"""書斎組み立て後に原板、視線キー、検査角、遮蔽と離紙の基準位置を照合。"""
from sections import ROOT,OLD,np,json
from motion10View import VIEWS
import sys
def project(points,key):
    pos,target,lens=VIEWS[key]
    z=np.subtract(target,pos)
    z/=np.linalg.norm(z)
    x=np.cross(z,[0,0,1])
    x/=np.linalg.norm(x)
    y=np.cross(z,x)
    q=(points-pos)@np.stack([x,y,z],1)
    return q[:,:2]/q[:,2:]*lens*1280./36.+[640,360]
def verify(folder):
    assert folder.name.startswith('motion11room')
    take=ROOT/'motion11'
    main=json.loads((folder/'assembly.json').read_text())
    diff={r['f']:r['error_mm']for r in main if r['error_mm']}
    extras={}
    for f in [120,270,307]:
        data=json.loads((folder/f'check{f}.json').read_text())
        extras.update({float(k):r for k,r in data.items()})
        diff.update({float(k):r['error']for k,r in data.items()})
    maxima={k:max(d[k]for d in diff.values())for k in diff[120]}
    assert maxima['xyz']<.01 and max(maxima[k]for k in ('rule','pen','band'))<.001
    print(len(diff),maxima)
    tags=np.load(OLD/'topology.npz')['labels']
    table={}
    rows={r['f']:r for r in json.loads((take/'report.json').read_text())}
    gaze=[]
    for f,r in sorted(extras.items()):
        m=np.load(take/f'{round(f*32):07}.npz')
        p=m['xyz']
        rec=table[f]={}
        if 'eye'in r:
            for k,v in r['eye'].items():gaze.append(abs(v-rows[f]['gaze'][k]))
            for name in ('profile','regard'):
                eyes=project(np.array(r['uv_anchor']),name)
                chin=p[tags=='Head']
                low=chin[np.argmin(chin[:,2])]
                fingertip=p[tags=='L_Index3'].mean(0)
                rec[name]=np.vstack([eyes,project(np.array([low,fingertip]),name)]).tolist()
        if 'mark'in r:
            for name in ('lift','finish'):
                pinky=p[tags=='R_Pinky3']
                tip=pinky[np.argmin(pinky[:,2])]
                med=p[tags=='R_Index3'].mean(0)
                pts=np.array([rows[f]['tip'],tip,med])
                rec[name]=project(pts,name).tolist()
    for key in ('regard','profile','lift','finish'):
        pts=np.array([v[key]for v in table.values()if key in v])
        if key=='finish':pts=pts[:,:1]
        print(key,pts.min((0,1)).round(2),pts.max((0,1)).round(2))
    print('gaze',max(gaze))
    assert len(gaze)==32 and max(gaze)<.0001
    report=dict(frames=sorted(diff),max_err_mm=maxima,gaze=max(gaze),projected=table)
    (folder/'position.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':verify(ROOT/sys.argv[1])
