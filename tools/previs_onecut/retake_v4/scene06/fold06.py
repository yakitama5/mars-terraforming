"""手袋の両面、肩から先の非隣接面、袖の縫合部を独立に再評価。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from clothcheck06 import *
def evaluate(sc,folder,source):
    hand,subs,flag,postBVH,fp,ftri=setup(sc,folder,False)
    pilot=sc.objects[eva.BODY]
    verified=read(source/'data.json')
    data=np.load(folder/'body.npz')
    labels=np.array([g.name.split(':')[-1]for g in pilot.vertex_groups])[data['weights'].argmax(1)]
    details={}
    for s in SIDES:
        along=(data['points']-B[s+'ForeArm'])@unit(B[s+'Hand']-B[s+'Arm'])
        mask=(np.char.startswith(labels,s+'Hand')|(labels==s+'ForeArm')|((labels==s+'Arm')&(along>-.106)))
        ids,tr=submesh(mask,data['tri'])
        details[s]=ids,np.array(tr),labels[ids]
    samples=[]
    for r in verified:
        t=r['t']
        if 'quick'in sys.argv and t not in (0,143,155,160,167,175,181,208,212,219,300) and not 161<=t<=168:continue
        cam=camera_trace.sample(sc,t,360,G0)
        dg=bpy.context.evaluated_depsgraph_get()
        ob=pilot.evaluated_get(dg)
        g=array_hash(eva.raw(ob.data))
        if 'quick'not in sys.argv:assert g==r['geometry'],(t,g,r['geometry'])
        p=eva.located(ob.data,ob.matrix_world)/S
        out=dict(t=t,hash=g)
        for s in SIDES:
            ids,tr,groups=details[s]
            record=selfcheck(p[ids].astype('d'),groups,tr)
            if 'quick'in sys.argv and record['count']:
                from fit06 import problems
                inds=ids[np.unique(problems(p[ids].astype('d'),tr))]
                u=data['points'][inds]-B[s+'Hand']
                record['vertices']=inds.tolist()
                record['xyz']=(u@glove[s]*[1,sign[s],1]*1000).round(1).tolist()
            out[s]=record
            if record['count']:
                h=hand[s]
                out[s+'Hand']=selfcheck(p[h['ids']].astype('d'),labels[h['ids']],np.array(h['tri']))
        if len(samples)%200==0:print('STEP checks',t,out[L]['count'],out[R]['count'],flush=True)
        samples.append(out)
    dump(folder/'fold.json',samples)
    print('VERIFIED folds',len(samples),[sum(r.get(s,{}).get('count',0)for r in samples)for s in [L,R,L+'Hand',R+'Hand']],flush=True)
if __name__=='__main__':
    folder,args=start()
    evaluate(lunar_stage.prepare(bpy.context.scene),folder,HOME/args[0])
