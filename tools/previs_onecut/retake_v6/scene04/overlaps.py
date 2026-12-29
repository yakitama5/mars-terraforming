"""閉じた袖の内部と背広に接する箇所の追加計測。負は交差組数。"""
from fitting import ROOT,OLD,Patches,np,json
from sections import regions
import sys

def review(name):
    folder=ROOT/name
    lab=np.load(OLD/'topology.npz')['labels']
    body=None
    rows={}
    for path in sorted(folder.glob('0*.npz')):
        data=np.load(path)
        t=data['tri']
        p=np.ascontiguousarray(data['xyz'],float)
        if body is None:
            skin,sleeve=regions(lab,t)
            chest=np.logical_or.reduce([np.char.startswith(lab,k)for k in ('Spine','Neck','Pelvis')])
            body={k:Patches(t,v[t].any(1))for k,v in [('skin',skin),('sleeve',sleeve),('torso',chest)]}
        for v in body.values():v.update(p)
        b=np.ascontiguousarray(data['band'],float)
        faces=data['band_tri']
        band=Patches(faces,np.arange(len(faces)))
        band.update(b)
        row=rows[str(int(path.stem)/32)]={k:band.gap(v)for k,v in body.items()}
        row['arm_chest']=body['skin'].gap(body['torso'])
        print(int(path.stem)/32,[round(v,2)for v in row.values()])
    (folder/'overlap.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':review(sys.argv[1])
