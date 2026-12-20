"""Scene07の動作検査。船体固定の面は船体m座標、可動物は各原画の評価結果を使用。"""
from pathlib import Path
import bpy,sys,json,os,math,numpy as np
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from previs_metrics import coverage,stats,project
D=Path(bpy.data.filepath).parent
it=sys.argv[-1]
s=bpy.context.scene
o=s.objects
cam=s.camera
visor=o['Gold visor']
shell=visor.parent
window=o['AUR_glass_aft_flank_1']
ship=window.parent
pilot=o['S07 Pilot']
def meshes(root):
 return [m for m in root.children_recursive if m.type=='MESH']
body=meshes(pilot)[0]
arm=next(m for m in pilot.children_recursive if m.type=='ARMATURE')
wings=[x for x in ship.children if x.name.startswith('wing_')]
bells=[x for x in ship.children if x.name.startswith('bell_')]
s.frame_set(68)
dg=bpy.context.evaluated_depsgraph_get()
scale=M.Scale(ship.scale.x,4)
T=scale@ship.matrix_world.inverted()
def verts(obj):
 m=obj.evaluated_get(dg)
 p=np.empty(len(m.data.vertices)*3,dtype='f')
 m.data.vertices.foreach_get('co',p)
 A=np.array(T@m.matrix_world)
 return p.reshape(-1,3)@A[:3,:3].T+A[:3,3]
def tree(obs):
 coords=[]
 tris=[]
 for ob in obs:
    p=verts(ob)
    me=ob.evaluated_get(dg).data
    t=np.empty(len(me.loop_triangles)*3,dtype=np.int32)
    me.loop_triangles.foreach_get('vertices',t)
    tris.extend((t.reshape(-1,3)+len(coords)).tolist())
    coords.extend(p.tolist())
 return BVHTree.FromPolygons(coords,tris,all_triangles=True)
def nearest(t,p):
 return min(t.find_nearest(v)[3] for v in p)
def pair(t,obs):
 v=tree(obs)
 hits=t.overlap(v)
 if hits:return dict(cross_triangles=len(set(j for i,j in hits)),nearest_mm=0.)
 return dict(cross_triangles=0,nearest_mm=round(1000*min(nearest(t,verts(ob)) for ob in obs),3))
