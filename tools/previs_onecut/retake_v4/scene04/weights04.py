"""再分割の線形性を利用し、支給骨格と実際の細分から各指の変形行列を算出する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pinch04 import *

def stencil(p):
    src=p.o
    obj=src.copy();obj.data=src.data.copy()
    p.sc.collection.objects.link(obj)
    obj.shape_key_clear()
    obj.modifiers.remove(obj.modifiers['Armature'])
    obj.animation_data_clear()
    src.hide_viewport=True
    p.update()
    mesh=obj.data
    # 原板の変形前、手首の中立座標上で各骨の寄与ベクトルを4次元に分ける
    coords0=coords(mesh,p.arm.matrix_world.inverted()@obj.matrix_world)
    coords0=np.column_stack((coords0,np.ones(len(coords0))))
    weights=np.zeros((len(mesh.vertices),len(obj.vertex_groups)))
    names=[g.name for g in obj.vertex_groups]
    for vertex in mesh.vertices:
        for g in vertex.groups:
            if names[g.group]in p.b:weights[vertex.index,g.group]=g.weight
    weights/=np.maximum(1e-15,weights.sum(axis=1,keepdims=True))
    data={}
    def evaluate(field):
        mesh.vertices.foreach_set('co',np.ascontiguousarray(field,'f').ravel())
        mesh.update()
        p.update()
        return coords(obj.evaluated_get(p.graph).data,Matrix.Identity(4))
    scale=p.arm.matrix_world.to_scale().x
    raw=evaluate(coords0[:,:3])
    assert len(raw)==len(p.labels)
    for s in 'LR':
        tag=s+'_Hand'
        ix=p.regions[s+'_hand'].vertices
        keys=[tag]+[s+'_'+d+str(i)for d in DIGITS for i in range(1,5)]
        data[s+'idx']=ix
        matrix=[]
        for k in keys:
            basis=numeric(p.b[k].bone.matrix_local.inverted())
            a=coords0@basis.T
            a[:,:3]*=scale
            w=a*weights[:,names.index(k):names.index(k)+1] if k in names else a*0
            r=evaluate(w[:,:3])[ix]
            u=evaluate(w[:,[3,3,3]])[ix,0]
            matrix.append(np.column_stack((r,u)))
            b=p.b[k]
            rel=numeric(b.parent.bone.matrix_local.inverted()@b.bone.matrix_local)
            rel[:3,3]*=scale
            data[k]=rel
            data[k+'_size']=numeric(p.old.scale[k])
        data[s+'matrix']=np.concatenate(matrix,axis=1)
        data[s+'keys']=np.array(keys)
        print('STENCIL',s,len(ix),flush=True)
    src.hide_viewport=False
    bpy.data.objects.remove(obj,do_unlink=True)
    p.update()
    np.savez_compressed(HAND/'stencil.npz',**data)
class Map:
    def __init__(self,loaded,s):
        self.idx=loaded[s+'idx']
        self.keys=list(loaded[s+'keys'])
        self.matrix=loaded[s+'matrix'].astype(float)
        self.part=np.array([loaded[k]for k in self.keys[1:]]).reshape((5,4,4,4))
        self.size=np.array([loaded[k+'_size']for k in self.keys[1:]]).reshape((5,4,3))
        self.aux=np.empty((len(self.keys),4,4))
        self.aux[0]=np.eye(4)
        self.record=np.zeros((5,4,4,4));self.record[:]=np.eye(4)
        self.record[:,:,:3,:3]*=self.size[:,:,None,:]
    def solve(self,a):
        # 外積はRz Ry Rxの順。手首の回転は解の後で剛体として加える。
        x,y,z=np.transpose(np.radians(a),(2,0,1))
        cx,cy,cz=np.cos([x,y,z]);sx,sy,sz=np.sin([x,y,z])
        R=np.array([[cy*cz,sx*sy*cz-cx*sz,cx*sy*cz+sx*sz],[cy*sz,sx*sy*sz+cx*cz,cx*sy*sz-sx*cz],[-sy,sx*cy,cx*cy]])
        self.record[:,:3,:3,:3]=R.transpose(2,3,0,1)*self.size[:,:3,None,:]
        transforms=self.part@self.record
        for i in (1,2,3):transforms[:,i]=transforms[:,i-1]@transforms[:,i]
        self.aux[1:]=transforms.reshape((-1,4,4))
        return self.aux
    def points(self,a,ix=None):
        self.solve(a)
        mat=self.matrix if ix is None else self.matrix[ix]
        return mat@self.aux[:,:3].transpose(0,2,1).reshape((-1,3))
if __name__=='__main__':
    p=Pads(bpy.context.scene)
    stencil(p)
    data=np.load(HAND/'stencil.npz')
    for s in 'LR':
        m=Map(data,s)
        a=tripod(p)
        y=m.points(a);g=set_angles(p,s,a)[m.idx]
        delta=1000*np.linalg.norm(g-y,axis=1)
        print(s,np.percentile(delta,[0,10,25,50,75,90,98,100]),[(k,len(delta[delta>k]))for k in (.001,.01,.1,1)],Counter(p.labels[m.idx[delta>.01]]))
        for d in DIGITS:
            ix=np.isin(m.idx,p.regions[s+'_'+d+'3'].vertices)
            print(s,d,'err',np.percentile(delta[ix],[0,50,100]))
