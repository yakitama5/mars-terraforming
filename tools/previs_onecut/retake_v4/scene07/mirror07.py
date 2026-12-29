from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

from waist07 import *
def norm(x):return x/np.linalg.norm(x,axis=1)[:,None]
def inspect(stage,folder,index):
    data=read(CACHE/f'waist01/waist{index}.json')
    sc=stage.sc
    main=stage.body
    glass=stage.glass
    outer=stage.shell
    vv=eva.raw(glass.data)
    ff=tri(glass.data)
    normals=np.array([v.normal[:]for v in glass.data.vertices])
    mask=tree(eva.raw(outer.data),tri(outer.data))
    faces=tri(main.data)
    records=[]
    for row in data:
        a=row['R']
        if not a['count']or row['f']%1:continue
        f=row['f']
        cam=camera_trace.sample(sc,f,0,2315+360*(index==7))
        dg=bpy.context.evaluated_depsgraph_get()
        h=stage.head.evaluated_get(dg).matrix_world.copy()
        T=np.array(h.to_3x3())/S
        loc=np.array(h.translation)/S
        view=(np.array(cam['position_m'])/S-loc)@T
        center=np.mean(a['box'],0)
        span=np.linalg.norm(np.ptp(a['box'],axis=0))/2+.003
        aim=(center-loc)@T
        d=norm(vv-view)
        r=d-2*(d*normals).sum(1)[:,None]*normals
        t=aim-vv
        miss=np.linalg.norm(np.cross(t,r),axis=1)
        # 金面の頂点から理想鏡面の反射方向を求め、交差領域の15cm外側までの面を細分。
        selection=((miss<span+.15)&((t*r).sum(1)>0)&((d*normals).sum(1)<0))[ff].any(1)
        F=ff[selection]
        rec=dict(f=f,source=len(ff),selected=len(F),sphere=span,reachable=0,near=0)
        if not len(F):
            records.append(rec);continue
        weight=np.array([[i/7,j/7,(7-i-j)/7]for i in range(8)for j in range(8-i)])
        densify=lambda X:np.matmul(weight,X[F]).reshape(-1,3)
        v=densify(vv);n=norm(densify(normals))
        d=norm(v-view)
        r=d-2*(d*n).sum(1)[:,None]*n;t=aim-v
        miss=np.linalg.norm(np.cross(t,r),axis=1)
        ok=(miss<span)&((t*r).sum(1)>0)&((d*n).sum(1)<0)
        rec['count']=len(v);rec['target']=int(ok.sum());rec['min_miss']=float(miss.min())
        if ok.any():
            me=main.evaluated_get(dg)
            body=tree(eva.located(me.data,h.inverted()@me.matrix_world),faces)
            targets=[]
            for p,u,e,length in zip(v[ok],r[ok],d[ok],np.linalg.norm(t[ok],axis=1)):
                if mask.ray_cast(view,e,np.linalg.norm(p-view))[0]is not None:continue
                rec['near']+=1
                if mask.ray_cast(p,u,length+span)[0]is not None:continue
                hit,_,_,s=body.ray_cast(p,u,length+span)
                if not hit:continue
                point=np.array(hit)@T.T+loc
                if ((point>=np.array(a['box'][0])-.001)&(point<=np.array(a['box'][1])+.001)).all():targets.append(p)
            rec['reachable']=len(targets)
            if targets:rec['projection']=box(project(np.array(targets)@T.T+loc,cam)).tolist()
        records.append(rec)
        if not f%10:print('STEP reflection',index,rec,flush=True)
    seal(folder/f'paths{index}.json',records)
if __name__=='__main__':
    folder,args=start();h,v=verify()
    stage,lens=bridge06.build(bpy.context.scene,folder/'guard')
    inspect(stage,folder,6)
    bridge06.shift(stage,folder/'guard')
    path=Passage(h)
    camera(stage,path,folder);player(stage,path,folder)
    inspect(stage,folder,7)
    seal(folder/'inputs.json',code())

