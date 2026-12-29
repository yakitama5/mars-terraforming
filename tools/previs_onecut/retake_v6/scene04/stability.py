"""机上の全構成部品を、接合または0.01mm以内の当たりから連結し、下端支持と重心を再検算。"""
from seams04 import ROOT,Patches,np,json,components,survey,review
from sections import OLD
import sys

def evaluate(take,motion):
    folder=ROOT/take
    survey(take)
    seams=json.loads((folder/'seams.json').read_text())
    data=np.load(folder/'layout.npz')
    tools={}
    report={}
    for key,entry in seams.items():
        p=data[key].astype(float)
        t=data[key+'_tri']
        patch=Patches(t,np.arange(len(t)))
        patch.update(p)
        tools[key]=(p,patch)
        ids={0}
        links=sorted(entry['pairs'],key=lambda r:r['mm'])
        for link in links:
            for _ in entry['parts']:
                for e in links:
                    if e['mm']<=link['mm']and ids.intersection(e['pair']):ids.update(e['pair'])
            if len(ids)==len(entry['parts']):break
        bound=link['mm']if links else 0.
        group=review((p-[0.,0.,.78])*1000,t)
        report[key]=dict(connections=len(ids),maximum_joint_gap=bound,rest=group)
        if key=='mug':
            v,f=components(p,t)[0]
            ceramic=Patches(t,f)
            ceramic.update(p)
            report[key]['shell_self']=ceramic.gap(ceramic,True)
        print('VERIFY',key,len(ids),round(bound,5),round(group['tests']['0.01']['margin'],4))
    (folder/'stability.json').write_text(json.dumps(report,indent=2))
    topo=np.load(OLD/'topology.npz')
    moving={}
    raw=ROOT/motion
    rows=json.loads((raw/'report.json').read_text())
    for file in sorted(raw.glob('0*.npz')):
        mesh=np.load(file)
        f=int(file.stem)/32
        saved=moving[str(f)]={}
        for name,tri in [('pen','pencil'),('rule','ruler')]:
            q=mesh[name].astype(float)
            g=topo[tri]
            thing=Patches(g,np.arange(len(g)))
            thing.update(q)
            saved[name]={k:thing.gap(tool)for k,(_,tool)in tools.items()if k!='paper'}
        row=next(r for r in rows if r['f']==f)
        saved['floor_mm']={k:v[0]for k,v in row['floor'].items()if k.endswith(('/ruler','/pencil'))}
    (folder/'moving.json').write_text(json.dumps(moving,indent=2))
    print('VERIFY moving',min(v for row in moving.values()for k in ['pen','rule']for v in row[k].values()))
if __name__=='__main__':evaluate(*sys.argv[1:])
