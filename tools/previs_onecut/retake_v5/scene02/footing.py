"""接地直前の風と踏圧を、同じ根の座標で切り分ける。"""
from types import SimpleNamespace

import bpy
import numpy as np
import load_check
from mammoth import FUR, R, D
from timing import STRIKE
from contact_mesh import Footprint

PRESS = 'Pressure from descending forefoot'
WEIGHTS = [(STRIKE,0.),(STRIKE+.5,.55),(STRIKE+1,1.),(554,.93),(580,.68)]


def get_xyz(data):
    p = np.empty((len(data),3),'f')
    data.foreach_get('co',p.ravel())
    return p


def world(p, obj):
    m = np.array(obj.matrix_world)
    return p@m[:3,:3].T+m[:3,3]


def sole(sc, graph, f, body, ids):
    sc.frame_set(int(f), subframe=f%1)
    animal = body.evaluated_get(graph)
    pts = world(get_xyz(animal.data.vertices)[ids], animal)
    center = .5*(pts.min(0)+pts.max(0))
    radius = np.linalg.norm(pts[:,:2]-center[:2],axis=1).max()
    return dict(frame=f, center=center.tolist(), radius=radius,
                gap_mm=1000.*load_check.surface(pts).min(), vertices=len(pts))


def mask(p, foot, label):
    weight=foot['surface'].mask(p,label)
    return weight,np.tanh(12*((p-foot['center'])@np.array(R)))


def rewrite_steppe(sc, foot):
    items = []
    for i in range(4):
        ob = sc.objects[f'Steppe {i}']
        if i:
            # 保持中のZ縮小・移動を削り、見上げ中に元の遠景スケールへ戻す。
            bag = ob.animation_data
            for fc in bag.action.layers[0].strips[0].channelbag(bag.action_slot).fcurves:
                if fc.data_path not in ('scale','location') or fc.array_index!=2:
                    continue
                v = fc.evaluate(501)
                target=fc.evaluate(566)
                fc.keyframe_points.insert(566,target)
                fc.keyframe_points.insert(551,v)
                fc.update()
                for p in fc.keyframe_points:
                    if 501<=p.co.x<=551:
                        p.co.y=v
                        p.interpolation='LINEAR'
                fc.update()
        keys = ob.data.shape_keys
        if i==0:
            keys.key_blocks['Backwash'].mute=True
            press = keys.key_blocks[PRESS]
            bag = keys.animation_data
            fc = bag.action.layers[0].strips[0].channelbag(bag.action_slot).fcurves.find(press.path_from_id('value'))
            fc.keyframe_points.clear()
        else:
            press = ob.shape_key_add(name=PRESS,from_mix=False)
        p = get_xyz(keys.key_blocks[0].data)
        n = (7,6,4,3)[i]*2
        roots = .5*(p[::n]+p[1::n])
        if i==0:
            # レンズ下の短い草は斜面に沿って奥ほど高くする。全時刻で同じ根と丈。
            length = np.clip(.55+.38*(roots[:,1]+.44*roots[:,0])+
                             .08*np.sin(8*roots[:,0]-4*roots[:,1]),.44,1.)
            base = np.repeat(roots,n,axis=0)
            for key in keys.key_blocks:
                if key.name=='Roots' or key.name.startswith('Wind'):
                    q = base+(get_xyz(key.data)-base)*np.repeat(length,n)[:,None]
                    key.data.foreach_set('co',q.astype('f').ravel())
            p = get_xyz(keys.key_blocks[0].data)
        weight, side = mask(world(roots,ob),foot,ob.name)
        h = (p[:,2]-np.repeat(roots[:,2],n))*np.repeat(weight,n)
        p += (h[:,None]*(np.repeat(side,n)[:,None]*np.array(R)*.73-.36*np.array(D)-[0,0,.88]))
        press.data.foreach_set('co',p.ravel())
        for f,w in WEIGHTS:
            press.value=w
            press.keyframe_insert('value',frame=f)
        bag=keys.animation_data
        fc=bag.action.layers[0].strips[0].channelbag(bag.action_slot).fcurves.find(press.path_from_id('value'))
        for p in fc.keyframe_points:p.interpolation='LINEAR'
        fc.update()
        items.append((ob,n,weight))
    return items


def rewrite_fields(field,foot):
    saved, rows = [], []
    for ob,mesh,points,attrs in field.layers:
        if 'hoof_contact' not in attrs:continue
        data=attrs['hoof_contact'][2]
        if not data[:,1].any():continue
        weight,side=mask(world(points,ob),foot,ob.name)
        saved.append((data,data.copy()))
        data[:] = np.column_stack((np.full(len(data),451.92),weight,side))
        group=next(m.node_group for m in ob.modifiers if m.type=='NODES')
        attr=next((n for n in group.nodes if n.bl_idname=="GeometryNodeInputNamedAttribute"
                   and n.inputs['Name'].default_value=='hoof_contact'),None)
        if not attr:continue
        y=attr.outputs['Attribute'].links[0].to_node.outputs[1]
        # 実際に圧力を掛ける入力だけを制御し、風の時刻・回復の時計は残す。
        dest=[e.to_socket for e in y.links]
        node=group.nodes.new('ShaderNodeMath')
        node.operation='MULTIPLY'
        group.links.new(y,node.inputs[0])
        for socket in dest:group.links.new(node.outputs[0],socket)
        for f,w in WEIGHTS[:3]:
            node.inputs[1].default_value=w
            node.inputs[1].keyframe_insert('default_value',frame=f)
        rows.append((ob.name,node,int(np.count_nonzero(weight))))
    return saved,rows


def prepare(sc,field):
    sc.frame_set(STRIKE)
    body=sc.objects[FUR].parent
    graph=bpy.context.evaluated_depsgraph_get()
    ids=load_check.pads(SimpleNamespace(body=body))[3][0]
    foot=sole(sc,graph,STRIKE,body,ids)
    assert abs(foot['gap_mm'])<.2,foot
    print('PAD',foot,flush=True)
    animal=body.evaluated_get(graph)
    foot['surface']=Footprint(animal.data,world(get_xyz(animal.data.vertices),animal),ids)
    items=rewrite_steppe(sc,foot)
    saved,rows=rewrite_fields(field,foot)
    assert rows
    audit=[]
    for f in [*range(526,541),540.25,540.5,540.75,540.875,541,541.5,542]:
        record=sole(sc,graph,f,body,ids)
        record['layers']=[]
        for ob,n,weight in items:
            keys=ob.data.shape_keys.key_blocks
            # 評価済みの頂点を、風だけを乗せた同じ時刻の頂点と比較する。
            actual=ob.evaluated_get(graph)
            p=get_xyz(actual.data.vertices)
            expected=get_xyz(keys[0].data)
            wind=expected.copy()
            for key in keys:
                if key.name.startswith('Wind'):
                    wind += key.value*(get_xyz(key.data)-expected)
            delta=np.linalg.norm(p-wind,axis=1).reshape(-1,n).max(1)
            fallen=delta>1e-5
            r=dict(name=ob.name,weight=keys[PRESS].value,scale=list(actual.scale),location=list(actual.location),
                   stems=len(weight),affected=int((weight>0).sum()),fallen=int(fallen.sum()),
                   fallen_percent=100.*fallen.mean(),outside=int(fallen[weight==0].sum()),
                   peak_mm=float(delta.max()*1000))
            record['layers'].append(r)
            if f<=STRIKE:
                assert r['weight']==0 and not r['fallen'] and abs(actual.scale.z-1)<1.e-6,(f,r)
            assert not r['outside'],(f,r)
            if f==542:
                r['evaluated_ids']=np.flatnonzero(fallen).tolist()
        record['nodes']=[dict(name=name,pressure=node.inputs[1].default_value,affected=n) for name,node,n in rows]
        if f<=STRIKE:assert not any(r['pressure'] for r in record['nodes'])
        audit.append(record)
    assert audit[-1]['layers'][0]['fallen']
    surface=foot.pop('surface')
    return dict(rows=audit,margin_m=0,sole=foot,projected=surface.evidence()),saved
