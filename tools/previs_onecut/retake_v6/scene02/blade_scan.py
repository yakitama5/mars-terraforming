"""I01l 植生テンプレートと前景の形状同定。"""
import ctypes,sys,pathlib,json
lib=ctypes.CDLL(None)
print('QOS background status',lib.pthread_set_qos_class_self_np(0x09,0))
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
import bpy
from footing import get_xyz,world
from bedding import BASE
out=BASE/'blade01'
out.mkdir(exist_ok=True)
sc=bpy.context.scene
sc.frame_set(536)
m=np.array(c.read(BASE/'oat14/frames/0536.json')['camera']['camera_world'])
def project(p):
    q=(p-m[:3,3])@m[:3,:3]
    return [427,240]+q[:,:2]/np.maximum(-q[:,2:],.001)*24.6*854/36*[1,-1]
def count(q):
    return [int(np.count_nonzero((q[:,0]>=x)&(q[:,0]<=r)&(q[:,1]>=y)&(q[:,1]<=b)))for x,y,r,b in [(540,90,735,150),(714,249,850,462)]]
def scan():
    rows={}
    for ob in sc.objects:
        if ob.type!='MESH':continue
        if not any(k in ob.name.lower()for k in ('steppe','grass','field','template','oat','straw','blade','grazed')):continue
        m=ob.data
        rec=dict(n=len(m.vertices),f=len(m.polygons),hide=ob.hide_render,pos=list(ob.matrix_world.translation),groups=[x.name for x in ob.users_collection],mats=[x.name if x else '' for x in m.materials],mods=[x.name for x in ob.modifiers],attr=[a.name for a in m.attributes])
        if len(m.polygons) and not ob.hide_render and not ob.name.startswith(('Wool','First','Low ridge')):
            v=world(get_xyz(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices),ob)
            q=project(v)
            rec['windows']=count(q)
            rec['bbox']=[*q.min(0).tolist(),*q.max(0).tolist()]
            if rec['windows'][0]:np.savez(out/(ob.name+'.npz'),xyz=v,xy=q)

        rows[ob.name]=rec
    c.write(out/'inventory.json',rows)
    print('inventory',len(rows))
    mats={}
    for mat in bpy.data.materials:
        if mat.name.startswith('Grass •'):
            mats[mat.name]=[[n.name,{k.name:(k.links[0].from_node.name if k.is_linked else str(getattr(k,'default_value',None)))for k in n.inputs if not k.hide and k.enabled}]for n in mat.node_tree.nodes]
    c.write(out/'materials.json',mats)

if __name__=='__main__':scan()
