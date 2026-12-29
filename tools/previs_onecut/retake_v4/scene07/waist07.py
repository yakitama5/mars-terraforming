from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

"""S6から継承した服の右側について、腰高の縫い合わせ、手袋・腕と荷物の境界を調べる。"""
from contact07 import *
from clothcheck06 import segment
from movement06 import box,project
from collections import Counter
def stats(stage,folder,frames,index):
    sc=stage.sc
    pilot=stage.body
    tri0=tri(pilot.data)
    s=labels(pilot)
    sc.frame_set(int(frames[0]))
    mesh=pilot.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    faces=tri(mesh)
    assert len(s)==len(mesh.vertices)
    arms={'R':np.char.startswith(s,'RightForeArm')|np.char.startswith(s,'RightHand'),
        'L':np.char.startswith(s,'LeftForeArm')|np.char.startswith(s,'LeftHand')}
    legs={'R':np.char.startswith(s,'RightUpLeg')|np.char.startswith(s,'RightLeg'),
        'L':np.char.startswith(s,'LeftUpLeg')|np.char.startswith(s,'LeftLeg')}
    cuts={k:(subset(faces,a),subset(faces,legs[k]))for k,a in arms.items()}
    rows=[];origin=360 if index==7 else 0
    for f in frames:
        cam=camera_trace.sample(sc,float(f),0,2315+origin)
        dg=bpy.context.evaluated_depsgraph_get()
        obj=pilot.evaluated_get(dg)
        p=eva.located(obj.data,obj.matrix_world)/S
        if not f%1 and index==6 and (path:=HOME/f'measure06/{int(f)}.npy').exists():assert np.max(np.abs(p-np.load(path)))<1.e-6
        state=dict(f=f,G=2315+origin+f)
        whole=None
        for side,((ai,at),(bi,bt))in cuts.items():
            first=tree(p[ai],at);second=tree(p[bi],bt)
            pairs=first.overlap(second)
            rec=state[side]=dict(count=0,raw=len(pairs))
            if not pairs:continue
            ix,jx=np.array(pairs).T
            a=ai[at[ix]];b=bi[bt[jx]]
            q=(a[:,:,None]!=b[:,None,:]).all((1,2))
            a=a[q];b=b[q]
            A=p[a].astype(float);B=p[b].astype(float)
            z,pt,w=segment(A,B);y,t,h=segment(B,A)
            key=z|y
            rec['count']=int(key.sum())
            if not key.any():continue
            points=np.concatenate([pt[w],t[h]])
            pix=project(points,cam)
            margin=np.stack((pix[:,0],pix[:,1],1280-pix[:,0],720-pix[:,1]),axis=1).min(1)
            eye=np.array(cam['position_m'])/S
            if whole is None:whole=tree(p,faces)
            vec=points-eye
            dist=np.linalg.norm(vec,axis=1)
            skip=[]
            for v,d in zip(vec,dist):
                hit=whole.ray_cast(eye,v/d)[3]
                skip.append((d-hit)*1000 if hit else -1.)
            skip=np.array(skip)
            visible=(skip<.05)&(margin>=0)
            exposed=points[visible]
            armV=np.unique(a[key]);beltV=np.unique(b[key])
            def depth(bvh,ids):
                rays=[bvh.find_nearest(u)for u in p[ids]]
                return float(max(0.,max(-n.dot(V(u)-v)*1000. for u,(v,n,_,_)in zip(p[ids],rays))))
            helmet=stage.head.evaluated_get(dg).matrix_world
            inv=helmet.inverted()
            hloc=inv.to_3x3()@(V(points.mean(0))*S)+inv.translation
            # 殻の前方にない場合も、金面の中心と四隅寄りの5点から人体による遮りを測る。
            reach=[]
            for local in [(.219,0.,-.022),(.194,.085,-.04),(.194,-.085,-.04),(.193,0.,.047),(.19,0.,-.088)]:
                at0=np.array(helmet@V(local))/S
                vs=points-at0;ds=np.linalg.norm(vs,axis=1)
                reach.append(int(sum(whole.ray_cast(at0,v/d,max(0,d-.00005))[0]is None for v,d in zip(vs,ds))))
            rec.update(arm=Counter(s[armV].tolist()),belt=Counter(s[beltV].tolist()),box=box(points).tolist(),
                touches=box(pix).tolist(),nearest_foreground_mm=float(skip.min()),visible=int(visible.sum()),sampled=len(skip),
                depth_estimate_mm=[depth(second,armV),depth(first,beltV)],reflection_path=reach,helmet=list(hloc),
                arm_ids=armV.tolist(),belt_ids=beltV.tolist(),visible_px=box(pix[visible]).tolist()if visible.any()else None,
                positions=points[::max(1,len(points)//20)].tolist()if not f%1 else None)
        rows.append(state)
        if not f%10:print('STEP arm',index,f,[(state[k]['count'],state[k].get('visible'),state[k].get('nearest_foreground_mm'))for k in cuts],flush=True)
    seal(folder/f'waist{index}.json',rows)
    return rows
if __name__=='__main__':
    folder,args=start()
    h,v=verify()
    stage,lens=bridge06.build(bpy.context.scene,folder/'source')
    stats(stage,folder,np.arange(611,1442)/4,6)
    bridge06.shift(stage,folder/'source')
    path=Passage(h)
    (folder/'guard').mkdir(exist_ok=True)
    (folder/'guard/handles.json').write_bytes((folder/'source/handles.json').read_bytes())
    camera(stage,path,folder);player(stage,path,folder)
    stats(stage,folder,np.arange(-1,463)/4,7)
    seal(folder/'inputs.json',code())

