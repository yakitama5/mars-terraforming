"""机上の小物の台面、上面投影と実三角形同士の距離。"""
from math import radians
from itertools import combinations
import numpy as np
from mathutils import Vector
from basis04 import dump
from frame04 import ROTATION,LOCATION
from desk_check import coords,faces
from touch04 import Surface
from workshop import available

def place(shot,folder):
    sc=shot.sc
    objects=sc.objects
    available(shot.office,shot.study.set,True)
    available(shot.office,shot.study.props,True)
    available(shot.office,shot.study.tools,True)
    sc.frame_set(120)
    shot.office.update()
    slide=objects['WS_Forma_SlideRule']
    mug=objects['WS_Tripo_Mug4K']
    def collect():
        shot.office.update()
        dg=shot.office.depsgraph
        groups={}
        for key,names in {
            'mug':['WS_Tripo_Mug4K'],'slide':['WS_Forma_SlideRule'],
            'lamp':['WS_Bankers_Lamp'],'dividers':['WS_Tripo_DraftingCompass'],
            'square':['WS_Tripo_SetSquares'],'books':['WS_Desk_Books'],
            'compass':['WS_Forma_CompassCase','WS_Compass_CrystalGlass','WS_Compass_Needle','WS_Compass_Dial'],
            'paper':['WS_Blueprint_Sheet']}.items():
            pts=[]
            tri=[]
            offset=0
            for name in names:
                parent=objects[name]
                for ob in [parent,*parent.children_recursive]:
                    if ob.type!='MESH' or not len(ob.data.vertices):continue
                    ev=ob.evaluated_get(dg)
                    p=(coords(ev.data,ev.matrix_world)-np.array(LOCATION))@np.array(ROTATION.to_matrix())
                    pts.append(p)
                    tri.append(np.asarray(faces(ev.data))+offset)
                    offset+=len(p)
            xyz=np.ascontiguousarray(np.vstack(pts),'d')
            t=np.ascontiguousarray(np.vstack(tri),'i')
            surf=Surface(key,np.arange(len(t)))
            surf.refresh(xyz,t)
            groups[key]=(xyz,t,surf)
        return groups
    def measure(data,tag):
        pairs={}
        desc={}
        points={}
        for key,(p,t,surf) in data.items():
            desc[key]=dict(low=p.min(0).tolist(),high=p.max(0).tolist(),triangles=len(t),
                           floor_mm=float((p[:,2].min()-.780)*1000.))
            points[key]=p.astype('f')
            points[key+'_tri']=t
        for i,j in combinations(data,2):
            a,b=data[i][2],data[j][2]
            hits,out=a.pair(b,2.5)
            pairs[i+'/'+j]=dict(hits=int(hits),mm=float(out[0]*1000.),witness=out[3:9].tolist())
        np.savez(folder/f'{tag}.npz',**points)
        dump(folder/f'{tag}.json',dict(pairs=pairs,objects=desc))
        print('VERIFIED desk',tag,{k:v['hits'] for k,v in pairs.items()if v['hits']},flush=True)
    active=folder.name not in ('walnut05','night03','rulercontrol')
    if not getattr(shot,'relocated',False):
        if not active:measure(collect(),'layout_old')
        shot.relocated=True
        slide.location.x=-.639
        slide.location.y=.084
        slide.rotation_euler.z=radians(-5.)
        mug.location.y-=.039
        mug.location.x+=.012
    if active:
        measure(collect(),'layout_old')
        from slider import rebuild
        if not getattr(shot,'ruler_rebuilt',False):
            rebuild(shot,slide,folder)
            shot.ruler_rebuilt=True
        if folder.name not in ('standcontrol','walnut06','night04'):
            from seattools04 import seat
            if not getattr(shot,'seated',False):
                seat(shot,folder,collect)
                shot.seated=True
    if folder.name!='handlecontrol'and getattr(shot,'fasten',False):
        from joint04 import fasten
        fasten(shot,folder)
    measure(collect(),'layout')
