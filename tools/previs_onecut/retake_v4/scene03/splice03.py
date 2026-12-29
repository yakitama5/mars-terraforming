"""長期解の後続キーを各演者へ移植し、既存露光と重複期間を照合。"""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source03 import *
sys.path[:0]=[str(PRIOR),str(LOCAL.parent),str(BASE/'v3'),str(BASE)]
from runners import *
import render,throw
from v4.s02_skies import place_volume,render_window
from load_check import surface
from math import exp
from collections import Counter

def channels_of(sc):
    names=set()
    for i in range(1,4):
        a=sc.objects[f'Armature.{i:03}']
        s=sc.objects['Staff '+str(i)]
        names.update([a.name,a.parent.name,s.name])
        for side in s['holds']:
            names.update(s['guides_'+side])
        for p in a.pose.bones:
            for constraint in p.constraints:
                target=getattr(constraint,'target',None)
                if target:names.add(target.name)
    a=sc.objects['Armature']
    names.update([a.name,a.parent.name])
    for name in sorted(names):
        obj=sc.objects.get(name)
        if obj and obj.animation_data and obj.animation_data.action:
            yield name,obj
    for obj in sc.objects:
        if obj.type in ('MESH','CURVES','CURVE') and (obj.name.startswith(('Ankle wool','Wool undercoat',FUR)) or obj==sc.objects[FUR].parent):
            keys=getattr(obj.data,'shape_keys',None)
            if keys and keys.animation_data and keys.animation_data.action:
                yield 'shape '+obj.name,keys

def channels_at(obj):
    return {(fc.data_path,fc.array_index):fc for fc in curves(obj.animation_data.action)
        if not fc.data_path.startswith('hide_') and len(fc.keyframe_points)>1 and fc.keyframe_points[-1].co.x>=755.}

def get_data(sc):
    times=np.arange(756,780.001,.125)
    data={}
    for name,obj in channels_of(sc):
        data[name]={}
        for index,fc in channels_at(obj).items():
            if fc.keyframe_points[-1].co.x<865:continue
            data[name][index]=([fc.evaluate(t)for t in times],
                    [(k.co.x,k.co.y,k.interpolation)for k in fc.keyframe_points if k.co.x>770])
        if data[name]:print('PROGRESS',name,len(data[name]),flush=True)
    return data,{a.name:list(a['plant_contacts']) for a,*_ in grip.actors(sc)}

def transfer(sc,src,contacts):
    for arm,*_ in grip.actors(sc):
        hit=contacts[arm.name]
        assert hit[:len(arm['plant_contacts'])]==list(arm['plant_contacts'])
        arm['plant_contacts']=hit
    times=np.arange(756,780.001,.125)
    rows=[]
    for name,obj in channels_of(sc):
        dst=channels_at(obj)
        for ix,fc in dst.items():
            if ix not in src[name]:
                print('OMITTED',name,ix,fc.keyframe_points[-1].co.x,flush=True)
                continue
            compare,keys=src[name][ix]
            base=np.asarray([fc.evaluate(t)for t in times])
            err=np.abs(base-compare)
            idx=int(np.argmax(err))
            out=dict(name=name,path=list(ix),max_delta=err[idx],where=times[idx],max_before_770=err[times<=770].max(),end=keys[-1][0])
            assert out['max_before_770']<.001,out
            # 最初に連続動作が一致しているS770で切る。S780の末端イーズは使わない。
            if name=='Staff 2':continue
            pts=fc.keyframe_points
            while pts and pts[-1].co.x>770:pts.remove(pts[-1],fast=True)
            k0=len(pts)
            pts.add(len(keys))
            for j,(f,v,ip) in enumerate(keys):
                p=pts[k0+j]
                p.co=(f,v)
                p.interpolation=ip
            fc.update()
            after=np.asarray([fc.evaluate(t)for t in times])
            out['max_after']=np.abs(after-compare).max()
            out['f0_error']=np.abs(after[:3]-base[:3]).max()
            assert out['f0_error']==0
            rows.append(out)
    save(BANK/'overlap.json',dict(channels=rows,hits=contacts))
    print('VERIFIED',len(rows),max(r['max_after']for r in rows),flush=True)

def impale(sc):
    sc.frame_set(756)
    actor,s,_,w=list(grip.actors(sc))[1]
    hand=read(PAST/'handoff.json')['spear']
    impact=hand['first_ground_f']
    gripx=s['holds']['R']
    xyz=grip.xyz(w,s)
    pivot=Vector(xyz[hand['vertex']])
    o=Vector(hand['initial_m'])
    v=Vector(hand['v_m_s'])
    p,q=throw.shot(impact,o,v)
    point=p+q@(pivot-throw.X*gripx)
    assert (point-Vector(hand['world_contact'])).length<.0001
    # 土へ約0.11m進んで止まる。衝突軸に平行な剛体速度を分離、
    # 刺し口を支点に柄を前方へ振り、弾性で二度だけ小さく戻す。
    e=q@throw.X
    normal=e.cross(U).normalized()
    def pose(t):
        if t<=impact:
            at,r=throw.shot(t,o,v)
            return at-r@throw.X*gripx,r
        d=t-impact
        angle=.183*(1.-exp(-d*1.37))+.135*sin(d*1.33)*exp(-d*.39)
        r=Quaternion(normal,-angle)@q
        tip=point+e*(.113*(1.-exp(-min(d,2)*5.65)))
        return tip-r@pivot,r
    src=channels_at(s)
    rows=sorted(set([impact]+[i/64 for i in range(int(758.75*64)+1,761*64) if abs(i/64-impact)>.014]+[i/8 for i in range(761*8,782*8+1)]))
    samples=[pose(t) for t in rows]
    q0=Quaternion([src['rotation_quaternion',i].evaluate(758.75)for i in range(4)])
    for at,r in samples:
        r.make_compatible(q0)
        q0=r
    for (name,index),fc in src.items():
        if name not in ('rotation_quaternion','location'):continue
        pts=fc.keyframe_points
        while pts[-1].co.x>758.75:pts.remove(pts[-1],fast=True)
        m=len(pts)
        pts.add(len(samples))
        for j,(t,(at,r)) in enumerate(zip(rows,samples)):
            k=pts[m+j]
            k.co=(t,(at if name=='location' else r)[index])
            k.interpolation='LINEAR'
        fc.update()
    s.cycles.motion_steps=4
    w.cycles.motion_steps=4
    save(BANK/'impact.json',dict(time=impact,pivot_local=list(pivot),point=list(point),shaft=list(e),
          vertex=689,bounds=list(s['extent']),max_advance_m=.113,mesh_vertex_count=len(xyz)))
    return point,e

def wind(sc):
    out={}
    for group in bpy.data.node_groups:
        if 'field layer' not in group.name or not group.animation_data:continue
        for fc in curves(group.animation_data.action):
            if 'Value' not in fc.data_path:continue
            k=fc.keyframe_points[-1]
            if k.co.x!=780:continue
            before=[fc.evaluate(x/8)for x in range(755*8,757*8)]
            # 入口の単精度の丸めも保存。S757から旧時計へ差分を加え減速分を補う。
            slope=(fc.evaluate(757.125)-fc.evaluate(756.875))*4
            timer=group.nodes['Value'].outputs[0]
            sockets=[link.to_socket for link in timer.links]
            correction=group.nodes.new('ShaderNodeMath')
            correction.operation='ADD'
            correction.name='Continued wind'
            group.links.new(timer,correction.inputs[0])
            for edge in sockets:group.links.new(correction.outputs[0],edge)
            outpath=correction.inputs[1]
            first=fc.evaluate(757)
            for t in [756]+list(np.arange(757,781,.125))+[920]:
                outpath.default_value=0. if t<757 else first+(t-757)*slope-fc.evaluate(t)
                outpath.keyframe_insert('default_value',frame=t)
            ext=next(c for c in curves(group.animation_data.action) if 'Continued wind' in c.data_path)
            for keypt in ext.keyframe_points:keypt.interpolation='LINEAR'
            ext.update()
            after=[fc.evaluate(x/8)for x in range(755*8,757*8)]
            out[group.name]=dict(before=before,after=after,rate=slope)
    save(BANK/'wind.json',out)
    print('VERIFIED wind',len(out),list(out.values())[0],flush=True)

def splice():
    bpy.ops.wm.open_mainfile(filepath=str(BANK/'animal.blend'),use_scripts=False)
    sc=bpy.context.scene
    render.metal(sc)
    data,contacts=get_data(sc)
    bpy.ops.wm.open_mainfile(filepath=str(STAGE),use_scripts=False)
    sc=bpy.context.scene
    render.metal(sc)
    assert sha(STAGE)==read(PAST/'handoff.json')['source_sha256']
    transfer(sc,data,contacts)
    point,d=impale(sc)
    wind(sc)
    from strikes03 import strikes
    strikes(sc,point,d)
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(BANK/'land.blend'),compress=False)
if __name__=='__main__':splice()
