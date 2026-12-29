"""10列の製本の底。評価後の頂点を室内座標で測り、棚に沿って重さを支える面に据える。"""
import numpy as np
from mathutils import Quaternion,Vector
from frame04 import LOCATION,ROTATION
from seattools04 import plane,mass,support


def arrange(shot):
    rot=np.array(ROTATION.to_matrix())
    def points(name,tri=False):
        obj=shot.sc.objects[name+'_M0'].evaluated_get(shot.office.depsgraph)
        mesh=obj.to_mesh()
        vertices=np.empty((len(mesh.vertices),3),'f')
        mesh.vertices.foreach_get('co',vertices.ravel())
        m=np.array(obj.matrix_world)
        p=(vertices@m[:3,:3].T+(m[:3,3]-np.array(LOCATION)))@rot*1000.
        if tri:
            mesh.calc_loop_triangles()
            t=np.empty((len(mesh.loop_triangles),3),'i')
            mesh.loop_triangles.foreach_get('vertices',t.ravel())
        obj.to_mesh_clear()
        return (p,t)if tri else p
    bases={f'WS_LeftBooks_{side}_{k}':z for side,z in [('Hi',1898.),('Lo',838.)] for k in 'ACB'}
    bases.update({f'WS_RightBooks4K_{i}':937.5+380*i for i in range(4)})
    for name in bases:
        p,t=points(name,True)
        coeff=plane(p,mass(p,t)[0])
        obj=shot.sc.objects[name]
        local=obj.matrix_basis.copy()
        theta=float(np.arctan(np.linalg.norm(coeff[:2])))
        q=Quaternion(Vector((-coeff[1],coeff[0],0.)).normalized(),theta)
        obj.rotation_mode='QUATERNION'
        obj.rotation_quaternion=q@local.to_quaternion()
        obj.location=local.translation
        obj.scale=local.to_scale()
    shot.office.update()
    for name,height in bases.items():
        shot.sc.objects[name].location.z+=.001*(height+.004-float(points(name)[:,2].min()))
    shot.office.update()
    for name,height in bases.items():
        p,t=points(name,True)
        margin=support(p,mass(p,t)[0],.01)['margin']
        clearance=p[:,2].min()-height
        print('VERIFIED bindings',name,clearance,margin,flush=True)
        assert 0.<clearance<.01 and margin>0.,(name,clearance,margin)
