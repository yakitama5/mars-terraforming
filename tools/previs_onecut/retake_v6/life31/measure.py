"""G3096の幾何法線・自己遮蔽・ヘルメット遮蔽を別々に採寸するCPU検査。"""
from pathlib import Path
import numpy as np


def rays(sc,objects,folder,label):
    import bpy
    import eva
    import deposit
    from base06 import S,read
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector

    sc.frame_set(56)
    graph=bpy.context.evaluated_depsgraph_get()
    state=read(deposit.OUT.parent/'scene07/previewV6_01/frames/0056.json')['state']
    view=state['view']['camera']
    cam=np.array(view['camera_world'])
    fx=np.array(view['projection'])
    eye=Vector(cam[:3,3]/S)
    polys=[]
    points=[]
    labels=[]
    albedo=[]
    for ob in objects:
        current=ob.evaluated_get(graph)
        mesh=current.data
        xyz=eva.located(mesh,current.matrix_world)/S
        start=len(points)
        points.extend(xyz)
        for face in mesh.polygons:
            polys.append([i+start for i in face.vertices])
            labels.append(ob==objects[0])
            albedo.append(.66 if ob==objects[0] else [.177,.594,.052,.436,.712,.33][face.material_index])
    tree=BVHTree.FromPolygons(points,polys)
    shell=sc.objects[eva.SHELL].evaluated_get(graph)
    helmet=BVHTree.FromPolygons((eva.located(shell.data,shell.matrix_world)/S).tolist(),
                                 [tuple(f.vertices)for f in shell.data.polygons])
    sun=Vector(state['sun']['axis'])
    width,height=240,400
    x,y=np.meshgrid(np.arange(width)+.5,np.arange(height)+80.5)
    directions=(np.stack([(x/427-1)/fx[0,0],(1-y/240)/fx[1,1],-np.ones_like(x)],axis=-1)@cam[:3,:3].T).reshape(-1,3)
    data=np.zeros((width*height,6),'f')
    for i,d in enumerate(directions):
        ray=Vector(d).normalized()
        hit,n,j,depth=tree.ray_cast(eye,ray)
        if hit is None or helmet.ray_cast(eye,ray,depth)[0] is not None:continue
        p=hit+sun*.000014
        dark=tree.ray_cast(p,sun)[0] is not None
        shade=helmet.ray_cast(p,sun)[0] is not None
        data[i]=[1 if labels[j] else 2,n.dot(sun),dark,shade,albedo[j],n.dot(ray)]
    np.save(folder/(label+'.npy'),data.reshape(height,width,-1))


def board():
    import cv2
    from verify import OUT,PACK
    root=OUT/'life31'
    folder=root/'scene07'/PACK[:10]
    result=[]
    for label in ('before','after'):
        ids,cosine,body,shell,albedo,reverse=np.load(folder/(label+'.npy')).transpose(2,0,1)
        light=(body==0)&(shell==0)&(ids>0)
        shade=albedo*(.067+np.clip(cosine,0,1)*light)
        images=[(cosine+1)*.5*(ids>0),light,ids==2,np.sqrt(shade)]
        result.append(np.hstack(images))
        print(label,'背面',np.sum((reverse>0)&(ids==1)),'追加面',np.sum(ids==2))
    cv2.imwrite(str(root/'rays.png'),(np.clip(np.vstack(result),0,1)*255).astype('uint8'))


if __name__=='__main__':board()
