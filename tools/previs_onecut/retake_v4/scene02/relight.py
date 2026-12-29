"""撮影用に保存した複製にだけ適用する照明検査と本照明。"""
import bpy
import json
from pathlib import Path
from mathutils import Vector

def configure(sc,mode):
    lamps=sorted((o for o in sc.objects if o.type=='LIGHT'),key=lambda o:o.name)
    assert len(lamps)==27 and lamps[22].name=='Savanna • warm sunlight'
    if mode in ('fix','proof','chosen'):
        return grade(sc,lamps)
    assert not any(o.light_linking.receiver_collection or o.light_linking.blocker_collection for o in sc.objects)
    if mode in ('notree','fixed','solo','two','one','steady','uncull','nocache','stbase'):
        keep=[8,22] if mode not in ('solo','one')else [22]
        for i,o in enumerate(lamps):
            if i not in keep:
                o.data.animation_data_clear()
                o.data.energy=0.
        if mode in ('notree','stbase'):sc.cycles.use_light_tree=False
        if mode=='fixed':sc.cycles.use_adaptive_sampling=False
        if mode in ('solo','two'):sc.world.cycles.sampling_method='NONE'
        if mode in ('nocache','stbase'):sc.render.use_persistent_data=False
        if mode=='steady':
            for i in keep:
                for layer in lamps[i].data.animation_data.action.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            for fc in bag.fcurves:
                                if fc.data_path=='energy':
                                    for k in fc.keyframe_points:k.co.y+=.00001
                                    fc.update()
        return
    raise ValueError(mode)


def groups(sc,vl):
    categories={'World':[],'Common':[8,22,23],'Cliffs':[4,5,9,10,21],'Clouds':[6],
                'Grass':[11,18,20,25,26],'Soil':[12,16],'People':[0,1,2,3,13,14,17],
                'Fur':[15,19,24],'Dust':[7]}
    lamps=sorted((o for o in sc.objects if o.type=='LIGHT'),key=lambda o:o.name)
    for label,indices in categories.items():
        vl.lightgroups.add(name=label)
        for i in indices:lamps[i].lightgroup=label
    sc.world.lightgroup='World'
    assert all(o.lightgroup for o in lamps)
    vl.lightgroups.add(name='Geometry')
    for o in sc.objects:
        if o.type in ('MESH','CURVE','CURVES','FONT','VOLUME'):o.lightgroup='Geometry'

def grade(sc,lamps):
    # 受光集合は原板の読込時の状態を固定。Light Treeとフレーム間の保持を止める。
    sc.render.use_persistent_data=False
    sc.cycles.use_light_tree=False
    assert len({o.light_linking.receiver_collection.name for o in lamps if o.light_linking.receiver_collection})==13
    assert sum(o.light_linking.receiver_collection is not None for o in lamps)==25
    assert all(not o.light_linking.blocker_collection for o in lamps)
    adjust(lamps)
    # 谷の上の積雲には元の専用の縁光と反射だけを使い、手前の直射日光を二重に加えない。
    lamps[22].visible_volume_scatter=False

def curves_for(owner):
    anim=owner.animation_data
    strip=anim.action.layers[0].strips[0]
    return strip.channelbag(anim.action_slot).fcurves


def adjust(lamps):
    # 画像の後処理でなく、照明強度を元の時刻のまま連続倍率で補う。
    # 表は降下の前、振り向き前、離手前後の順。境界で倍率の速度と加速度をゼロにする。
    groups=[
        ([22],[(241,1.),(302,.41),(342,.41),(408,.98),(544,.98),(597,.955)]),
        ([4,5,9,10,21],[(272,1.),(335,1.11),(418,.915),(535,.915),(600,.64)]),
        ([11,18,20,25,26],[(256,.49),(341,.485),(411,.125),(544,.125),(640,.255)]),
        ([0,1,2,3,13,14,17],[(485,1.),(550,1.09),(630,1.075)]),
        ([24],[(470,1.),(533,1.28),(554,2.48),(563,2.26),(589,1.15)]),
        ([6],[(0,.72)]),
        ([15,19],[(461,1.),(550,1.23),(590,1.16),(676,1.35)]),
        ([7],[(560,1.),(690,.93)]),
    ]
    def factor(keys,t):
        if t<=keys[0][0]:return keys[0][1]
        for (a,x),(b,y) in zip(keys,keys[1:]):
            if t<=b:
                u=(t-a)/(b-a)
                return x+(y-x)*u*u*u*(10+u*(-15+6*u))
        return keys[-1][1]
    for indices,keys in groups:
        for i in indices:
            light=lamps[i].data
            fc=next(c for c in curves_for(light)if c.data_path=='energy')
            values=[]
            for k in range(-4,3121):
                t=k*.25
                values.extend([t,fc.evaluate(t)*factor(keys,t)])
            points=fc.keyframe_points
            points.clear()
            points.add(len(values)//2)
            points.foreach_set('co',values)
            for k in points:k.interpolation='LINEAR'
            fc.update()


def state(sc):
    return {o.name:dict(energy=float(o.data.energy),color=list(o.data.color),
        transform=[list(r)for r in o.matrix_world],volume=bool(o.visible_volume_scatter),
        visible=not o.hide_render,receivers=getattr(o.light_linking.receiver_collection,'name',None))
        for o in sc.objects if o.type=='LIGHT'}
