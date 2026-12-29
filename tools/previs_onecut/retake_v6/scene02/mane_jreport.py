"""前稿と同じ三角形を追跡し、右腿の動きによる裾の反りと投影を測る。"""
from mane_jprofile import *
import mane_report as r

def hem():
    r.out=out
    r.extract()
    original=np.load(ref/'motion.npz')
    new=np.load(out/'motion.npz')
    assert np.array_equal(original['idx'],new['idx'])
    pts=new['p'][:,0]
    delta=pts-original['p'][:,0]
    fs=new['fs']
    ix=np.argmax(np.linalg.norm(delta,axis=2).max(0))
    anchor=new['xyz'][:,2]>=.522
    records=[]
    for f in range(652,664):
        j=np.where(fs==f)[0][0]
        q=pts[j]
        p=original['p'][j,0]
        pix=project(q,655)-project(p,655)
        actual=((project(q,f)-project(p,f))[ix].tolist() if f in [654,655,656] else None)
        row=dict(frame=f,tip_mm=1000*np.linalg.norm(delta[j,ix]),tip_px=actual,
                 max_px_f655_view=np.linalg.norm(pix,axis=1).max(),anchor_mm=1000*np.linalg.norm(delta[j,anchor],axis=1).max())
        records.append(row)
        print(f,round(row['tip_mm'],2),actual,round(row['max_px_f655_view'],2),row['anchor_mm'])
    (out/'tip.json').write_text(json.dumps(records,default=lambda x:x.item(),indent=1))

if __name__=='__main__':hem()
