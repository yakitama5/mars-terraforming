"""I02d の二種類の毛の近面と、地表近くに出た毛先を調べる。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
from footing import FUR,get_xyz,world
import grip,daylight,pelage,underfur,tremor
from mathutils.bvhtree import BVHTree
import numpy as np
sc=c.bpy.context.scene
ankle=sc.objects['Ankle wool']
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (ankle,sc.objects[FUR].parent):o.hide_viewport=True
orig=underfur.prepare(sc)
daylight.install(sc)
pelage.install(sc)
underfur.install(sc,orig)
g=c.bpy.context.evaluated_depsgraph_get()
bodies=[ankle,sc.objects[underfur.COVER]]
faces={o:grip.faces(o.evaluated_get(g)) for o in bodies}
rows=[]
for f in [*np.arange(534.75,537.375,.125),538,539,540,541,542,543,544,545]:
    stamp=round(f)
    sc.frame_set(int(f),subframe=float(f%1))
    camera=c.read(BASE/f'oat09/frames/{stamp:04}.json')['camera']
    m=np.array(camera['camera_world'])
    m[2,3]+=tremor.shock(f)-tremor.shock(stamp)
    d=.035
    x=d*18/camera['lens_mm']
    y=x*480/854
    plane=BVHTree.FromPolygons([(-x,-y,-d),(x,-y,-d),(x,y,-d),(-x,y,-d)],[(0,1,2),(0,2,3)],all_triangles=True)
    for o in bodies:
        ev=o.evaluated_get(g)
        p=world(get_xyz(ev.data.vertices),ev)
        xyz=(p-m[:3,3])@m[:3,:3]
        if o==bodies[1]:
            mask=np.linalg.norm(xyz-[0,0,-.035],axis=1)<.066
            if mask.any():
                a=np.empty(len(p),'i')
                o.data.attributes['Root vertex'].data.foreach_get('value',a)
                roots=get_xyz(sc.objects[FUR].parent.data.vertices)[np.unique(a[mask])]
                print('NEAR',f,len(roots),np.round(roots.min(0),3),np.round(roots.max(0),3))
        tri=faces[o]
        delta=xyz[:,2]+d
        mask=delta[tri]
        tri=tri[(mask.min(axis=1)<=0)&(mask.max(axis=1)>=0)]
        hits=0
        if len(tri):
            ids,rev=np.unique(tri,return_inverse=True)
            tree=BVHTree.FromPolygons(xyz[ids].tolist(),rev.reshape(-1,3).tolist(),all_triangles=True)
            hits=len(plane.overlap(tree))
        rows.append(dict(frame=float(f),name=o.name,hits=hits,z=float(p[:,2].min())))
c.write(BASE/'anatomy03/clear-v2.json',rows)
print('HITS',sum(r['hits'] for r in rows))
