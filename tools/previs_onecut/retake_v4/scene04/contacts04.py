"""支持点を顎側と定規の局所系で調べる。六角軸の最近面の切替と、固定した皮膚頂点の相対滑りは分ける。"""
from gesture04 import *
from chart04 import rotation
def run():
    D=samples()
    F=np.array([r['f']for r in D])
    d={}
    for part,start,stop in [('LIndex/face',0,130),('LMid/face',0,130),('LThumb/face',0,130),('LLimb/ruler',191,381)]:
        chosen=[r for r in D if start<=r['f']<=stop and part in r['surfaces']]
        t=np.array([r['f']for r in chosen])
        v=np.array([r['surfaces'][part]for r in chosen])
        agree=(v[:,9:12]*v[:,12:]).sum(axis=1)
        x=v[:,3:6]*1000
        row=dict(count=len(chosen),distance=span(v[:,0]*1000,t),normal_dot=span(agree,t),
                 local_step_mm=span(norm(np.diff(x,axis=0)),t[1:]))
        if part.endswith('ruler'):
            coords=np.array([rotation(np.asarray(r['ruler'][1])).T@(a-np.asarray(r['ruler'][0]))for r,a in zip(chosen,v[:,3:6])])*1000
            row['tool_drift_mm']=span(norm(coords-coords[0]),t)
            row['tool_step_mm']=span(norm(np.diff(coords,axis=0)),t[1:])
        d[part]=row
    samples_by_f={r['f']:r for r in D}
    meshes={int(p.stem)/32:p for p in (HAND/'mesh').glob('*.npz')}
    for tool,a,b,key,contact in [('rule',191,381,'ruler',['LLimb/ruler']),('pen',208,438,'tip',['RIndex/pencil','RThumb/pencil','RMid/pencil'])]:
        times=sorted(t for t in meshes if a<=t<=b)
        start=samples_by_f[times[0]]
        skin=np.load(meshes[times[0]])['xyz']
        for n in contact:
            point=start['surfaces'][n][3:6]
            ids=np.argsort(norm(skin-point))[:10]
            relative=[]
            for t in times:
                r=samples_by_f[t]
                p,q=r[key]if key=='ruler'else (r['tip'],r['q'])
                u=np.load(meshes[t])['xyz'][ids]
                relative.append((u-p)@rotation(np.array(q))*1000)
            v=np.stack(relative)
            drift=norm(v-v[0])
            d[n+'_skin']=dict(mesh_n=len(times),vertices=ids.tolist(),f=times,local_mm=v.tolist(),
                pivot_drift_mm=span(drift[:,0],np.array(times)),max_patch_drift_mm=span(drift.max(axis=1),np.array(times)))
            if tool=='rule':
                # 転動する指腹。押し出し中の時刻ごとの実際の近接点と周囲の頂点を混同しない。
                gaps=[]
                for t,u in zip(times,v):
                    rule=np.load(meshes[t])['rule']
                    p,q=samples_by_f[t]['ruler']
                    top=np.max(((rule-p)@rotation(np.array(q)))[:,2])*1000
                    gaps.append(u[:,2]-top)
                g=np.stack(gaps)
                kept=g.max(axis=0)<=.65
                d[n+'_skin'].update(gaps_mm=g.tolist(),kept=ids[kept].tolist(),
                    kept_drift_mm=span(drift[:,kept].max(axis=1),np.array(times))if kept.any()else None)
    dump(HAND/'skin.json',d)
    for key,item in d.items():
        print(key,{k:v for k,v in item.items()if k not in ('vertices','f','local_mm','gaps_mm')})
if __name__=='__main__':run()
