"""親担当のfit29からランプの変わった面と内壁の法線を再計測。"""
import sys
from sections import ROOT,np,json

def check(name):
    target=ROOT/name
    base=np.load(ROOT/'fit29/assembly.npz')
    test=np.load(target/'assembly.npz')
    old,pts=[data['0p'].astype(float)for data in [base,test]]
    tri=test['0t']
    assert np.array_equal(tri,base['0t'])
    off=np.linalg.norm(pts-old,axis=1)
    ix=np.flatnonzero(off)
    assert ix.tolist()==[10271,11623,20865,33045]
    def metrics(p):
        a,b,c=p[tri].transpose((1,0,2))
        normals=np.cross(b-a,c-a)
        size=np.linalg.norm(normals,axis=1)
        unit=normals/size[:,None]
        answers={}
        for i in [39130,64267,26313,21758]:
            neighbor=np.flatnonzero(np.isin(tri,tri[i]).sum(1)==2)
            assert len(neighbor)==3
            answers[i]=dict(area_mm2=float(size[i]*.5),neighbors=neighbor.tolist(),
                     dots=(unit[neighbor]@unit[i]).tolist(),centroid_mm=p[tri[i]].mean(0).tolist())
        return answers
    results={'before':metrics(old),'after':metrics(pts),'vertex_mm':dict(zip(map(int,ix),off[ix].tolist()))}
    assert max(max(r['dots'])for r in results['before'].values())<-.86
    assert min(min(r['dots'])for r in results['after'].values())>.99
    assert not any(row['hits']for row in json.loads((target/'seams.json').read_text())['compass']['pairs'])
    data=json.loads((ROOT/'mechanics'/f'{name}.json').read_text())
    for key,r in data.items():
        if key.startswith(('Tungsten','Wires','Compass')):
            assert not r['winding'] and not r['multiple'] and not r['open_edges'] and r['self_mm']>0 and not r['collapsed']
    (target/'liner_check.json').write_text(json.dumps(results,indent=2))
    print(name,results['vertex_mm'])
if __name__=='__main__':check(sys.argv[1])
