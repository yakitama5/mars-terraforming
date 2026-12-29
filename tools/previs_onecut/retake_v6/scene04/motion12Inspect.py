"""支給済み研究者の原板を読んでHEROと同じ細分と座標で測る。保存先はv6のみ。"""
import sys,os,json
from pathlib import Path
import numpy as np,bpy
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
ROOT=BASE/'assets/v6_retake_assets'
bpy.context.scene.render.engine='BLENDER_WORKBENCH'
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(BASE/'retake_v4/scene04')]
import audit04 as qa
from basis04 import read,dump,sha,HAND
from mathutils import Vector
from retime import curves

def rest(sc,folder):
    ob=sc.objects[qa.BODY]
    arm=sc.objects[qa.RIG]
    sc.frame_set(120)
    names=[g.name for g in ob.vertex_groups]
    weights=np.zeros((len(ob.data.vertices),len(names)),'f')
    for v in ob.data.vertices:
        for g in v.groups:
            weights[v.index,g.group]=g.weight
    raw=qa.coords(ob.data,arm.matrix_world.inverted()@ob.matrix_world)
    tri=qa.triangulation(ob.data)
    np.savez(folder/'rest.npz',xyz=raw,tri=tri,names=np.array(names),weights=weights)
    bones={b.name:dict(local=[list(v)for v in b.matrix_local],parent=b.parent.name if b.parent else '')for b in arm.data.bones}
    dump(folder/'rig.json',dict(bones=bones,scale=list(arm.matrix_world.to_scale()),channels=[fc.data_path for fc in curves(arm.animation_data.action)],
          shapes=[(k.name,k.value) for k in ob.data.shape_keys.key_blocks],modifiers=[(m.name,m.type,getattr(m,'use_deform_preserve_volume',None))for m in ob.modifiers]))
    print('VERIFIED rig',len(bones),flush=True)

def capture(sc,folder,job):
    # 長い検査の終了時に次工程のソースが混ざらないよう開始時点の版を控える。
    for source in ('actorprobe.py','candidate.py','fingertip.py','rehearsal.py','motion12Act.py','motion10Pose.py','motion11Pose.py','motion12Pose.py','motion12Film.py','motion10Pressure.py','motion10Ink.py','turnback09.py','release09.py'):
        path=Path(__file__) if source=='actorprobe.py' else HERE/source
        if path.exists():(folder/source).write_bytes(path.read_bytes())
    if job=='survey':
        rest(sc,folder)
        from candidate import key_pose,roll
        key_pose(sc)
        roll(sc)
    else:
        from motion12Act import apply
        tracks=apply(sc)
        if job in ('guide','fit','blade','trim'):
            from guide04 import seat
            seat(sc)
    if job in ('guide','fit','blade','trim'):
        (folder/'guide04.py').write_bytes((HERE/'guide04.py').read_bytes())
    if job in ('blade','trim'):
        from guide_blade import bevel
        (folder/'guide_blade.py').write_bytes((HERE/'guide_blade.py').read_bytes())
        bevel(sc)
    from repose08 import amend
    amend(sc)
    (folder/'repose08.py').write_bytes((HERE/'repose08.py').read_bytes())
    audit=qa.Inspect(sc)
    labels=np.load(HAND/'topology.npz')['labels']
    pads={k:np.flatnonzero(labels=='L_'+k) for k in ('Ring3','Pinky3','Index2','Index3','Thumb3')}
    frames=sorted({*range(106,145,3),*range(188,360,9),110,120,130,138,190,194,197,198,230,270,280,285,286,287,290,307,307.5,312.5,325,350,381})
    if job=='touch':frames=sorted({*range(251,316),*[i+.5 for i in range(268,309)]})
    if job in ('verify','guide','blade'):
        frames=sorted({*frames,*range(80,408),*[i+.5 for i in range(125,146)],*[i+.5 for i in range(175,210)],*[i+.5 for i in range(265,315)]})
    if job in ('verify','guide','blade'):
        frames=sorted({*frames,*[i/8 for i in range(268*8,363*8)],
            *[i/32 for a,b in [(129,133),(175,181),(190,193),(268,271),(306,310)] for i in range(32*a,32*b)]})
    if job=='sample':
        frames=sorted({*range(80,135,4),110,115,120,130,131,132,133,134,135,136,137,*range(140,371,5),269,270,284,287,307,307.5,308,309,311,312,313,314,315,317,319,321,326,381})
    if job=="tips":frames=[120,179,190,230,270,280,285,286,287,290,307,310,312,314,317,320,325,350]
    if job in ('fit','trim'):
        frames=[190,200,206,217,230,245,253,265,268,269,270,281,290,304,307,307.5,308,311,322,340,345,350,365,370,381]
    if job=='trim':
        frames=[80,90,100,110,115,120,125,130,131,132,133,134,135,136,137,138,140,144,190,230,242,253,269,270,280,290,301,307,307.5,309,312,315,318,320,325,330,334,338,340,343,345,348,350,352,354,356,358,360,364,368,372,381]
    if job=='blade':
        frames=sorted({*frames,*[i/8 for i in range(125*8,162*8)],*[i/32 for i in range(310*32,316*32)]})
    report=[]
    if 'try' in args[0]:frames=[120,*range(130,181),*range(307,344)]
    collar=None
    digits={}
    for index,f in enumerate(frames):
        if index%50==0:print("Progress",index,len(frames),f,flush=True)
        row=audit.inspect(f)
        row['gaze']={k:fc.evaluate(f)for k,fc in tracks.items()}
        row['cervical']={k:[*qa.tolocal(audit.r.arm.matrix_world@audit.arm.pose.bones[k].head)] for k in ('Spine02','Neck')}
        if job in ('guide','fit','blade','trim'):
            n,dist=audit.zone['pencil'].pair(audit.zone['ruler'],.030)
            row['guide_mm']=float(dist[0]*1000)
            row['guide_xyz']=dist[3:9].tolist()
            if (269<=f<=307.5 and not .015<=row['guide_mm']<=.14) or n:row['issues']['guide']=row['guide_mm']
        for digit in ('Index','Mid','Ring'):
            n,dist=audit.zone['L'+digit].pair(audit.zone['ruler'],.035)
            row['d']['L'+digit+'/ruler']=float(dist[0]*1000)
            if n:row['issues']['ruler/'+digit]=n
            if digit=='Index' and 269<=f<=340:
                row['bearing12']=dist[3:9].tolist()
        extras={}
        if job!='survey':
            from turnback import BAND
            obj=sc.objects[BAND].evaluated_get(audit.dg)
            band=audit.relocal(obj)
            tri=qa.triangulation(obj.data)
            if collar is None:collar=qa.Surface('turnback',np.arange(len(tri)))
            collar.refresh(band,tri)
            for k,rect in [('desk',qa.TABLE),('paper',qa.SHEET),('drawing',audit.extra)]:
                gap,loc=collar.floor(rect)
                if gap<0:row['issues'][k+'/band']=gap*1000
                if gap<1.:row['floor'][k+'/band']=[gap*1000,*loc[1:].tolist()]
            for name in ['RArm','pencil','ruler','LLimb','face']:
                hits,d=collar.pair(audit.zone[name],.003)
                row['d']['band/'+name]=d[0]*1000
                if hits:row['issues']['band/'+name]=hits
            if f in (120,190,230,270,280,285,286,287,290,307,312,315,320,325,350):
                hits,d=collar.pair(collar,0.)
                if hits:row['issues']['band/band']=hits
            extras=dict(band=band.astype('f'),band_tri=tri)
        row['rule_y_min']=float(audit.tools_xyz['ruler'][:,1].min()*1000)
        row['pads']={k:float(audit.xyz[ids,2].min()*1000-782.5) for k,ids in pads.items()}
        row['tips09']={key:float(audit.xyz[labels==key,2].min()*1000-782.5)for key in ['R_Pinky3','R_Ring3']}
        if not digits:
            for key in ('Mid','Ring','Pinky'):
                zone=np.isin(labels,['R_'+key+str(i)for i in range(1,4)])
                digits[key]=qa.Surface('finger09'+key,np.flatnonzero(zone[audit.t].all(1)))
        for obj in digits.values():obj.refresh(audit.xyz,audit.t)
        row['free09']={}
        for i,j in [('Mid','Ring'),('Ring','Pinky')]:
            hits,d=digits[i].pair(digits[j],.05)
            row['free09'][i+j]=[hits,d[0]*1000]
        if 255<=f<=344:
            row['left11']={}
            for i,j in [('LThumb','LIndex'),('LIndex','LMid'),('LMid','LRing'),('LThumb','ruler')]:
                hits,d=audit.zone[i].pair(audit.zone[j],.008 if j!='ruler' else .03)
                row['left11'][i+'/'+j]=[hits,d[0]*1000]
        if index==0:
            body=sc.objects[qa.BODY].evaluated_get(audit.dg)
            m=body.data
            m.calc_loop_triangles()
            uv=np.array([v.uv[:]for v in m.uv_layers.active.data])
            corners=uv[np.array([tri.loops[:]for tri in m.loop_triangles])]
            mask=(abs(corners[:,:,1]-.837).min(1)<.01)&(abs(corners[:,:,0]-.586).min(1)<.04)
            np.savez(folder/'face.npz',uv=corners[mask],tri=audit.t[mask])
        if 130<=f<=165:
            row['face12']={}
            for finger in ('LHand','LThumb','LIndex','LMid'):
                hits,d=audit.zone[finger].pair(audit.zone['face'],.18)
                row['face12'][finger]=[hits,d[0]*1000]
        if 269<=f<=338:
            row['tips12']={k:audit.xyz[labels==k].mean(0).tolist()for k in ('L_Index3','L_Mid3','L_Thumb3')}
        report.append(row)
        if row['issues']:print('TEST',f,row['issues'],flush=True)
        if f in range(130,166) or f in range(307,340) or f in (110,115,120,130,132,134,136,138,140,144,150,190,230,270,280,285,286,287,290,307,307.5,308,309,310,311,312,313,314,315,317,318,320,325,326,330,340,350,356,358,359,360,361,362,365,370,381):
            np.savez(folder/f'{int(32*f):07}.npz',xyz=audit.xyz.astype('f'),tri=audit.t,pen=audit.tools_xyz['pencil'].astype('f'),rule=audit.tools_xyz['ruler'].astype('f'),**extras)
    dump(folder/'report.json',report)
    print('VERIFIED frames, with issues',len(frames),sum(bool(r['issues'])for r in report),flush=True)

if __name__=='__main__':
    assert Path(bpy.data.filepath)==HAND/'animated.blend'
    args=sys.argv[sys.argv.index('--')+1:]
    folder=ROOT/'scene04'/args[0]
    assert folder.name.startswith('motion12')
    folder.mkdir(exist_ok=False)
    capture(bpy.context.scene,folder,args[1])
