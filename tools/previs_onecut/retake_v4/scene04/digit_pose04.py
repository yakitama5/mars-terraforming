"""顎の手前に添える母指を示指の輪郭から離す。独立した実メッシュの接触を確認。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from restage04 import *
from random import Random
from touch04 import Contacts
def search_thumb(r,s):
    r.point(115)
    m=Map(D,'L')
    ix=np.flatnonzero(labels[m.idx]=='L_Thumb3')
    tip=np.flatnonzero(labels[m.idx]=='L_Index3')
    skin=s.vertices()
    face=s.regions['head'].tree(skin)
    p=r.side['L']['wrist']
    Q=r.side['L']['q']
    reference=np.array(r.chin[r.case]['digits'])
    sample=np.array(reference)
    random=Random(117)
    results=[]
    use=np.flatnonzero(np.char.startswith(labels[m.idx],'L_Thumb'))
    def xyz(points):return points@numeric(Q.to_matrix()).T+numeric(p)
    old=project(xyz(m.points(reference,tip)),115).mean(axis=0)
    for j in range(22500):
        sample[4,0]=[random.uniform(-16,36),random.uniform(-22,23),random.uniform(-21,23)]
        sample[4,1,0]=random.uniform(-53,-2)
        sample[4,2,0]=random.uniform(-37,2)
        v0=xyz(m.points(sample,ix[::8]))
        phot=project(v0,115).mean(axis=0)
        offset=phot-old
        if offset[0]<23 or offset[1]<1 or offset[1]>26:continue
        score=.6*np.linalg.norm(offset-[33,13])+.05*np.linalg.norm(sample[4]-reference[4])
        q=xyz(m.points(sample,use))
        distance=min(d*(1 if n.dot(Vector(a)-pt)>=0 else -1)for a in q[::8] for pt,n,_,d in [face.find_nearest(a)])
        if distance<.0002 or distance>.008:continue
        score+=.6*abs(distance*1000-.9)
        results.append((score,sample[4].tolist(),offset.tolist(),distance*1000))
    print('thumb options',len(results))
    scans=Contacts(sc,r)
    solved=[]
    for score,a,delta,raw in sorted(results)[:85]:
        r.chin[r.case]['digits'][4]=a
        r.point(115)
        scans.update()
        row=scans.scan(115)
        gap=row['d']['LThumb/face']
        if gap<.22 or gap>4.85 or row['issues']:continue
        solved.append((score+.7*abs(gap-.9),a,delta,gap))
    dump(HAND/'separated.json',sorted(solved))
    for a in sorted(solved)[:8]:print(a)
if __name__=='__main__':
    sc=bpy.context.scene
    search_thumb(Curves(sc),Areas(sc))
