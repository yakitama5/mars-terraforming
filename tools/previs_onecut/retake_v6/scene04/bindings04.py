"""窓台の出と天板の高さを実測し、書棚をその間へ組む。寸法はmm。"""
import numpy as np
import bpy
from materials import Shader

def leather(mesh):
    # 共有GLB。折り目の両側で割れた法線を隣接面から面積加重してつなぐ。
    mat=mesh.materials[0]
    p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    s=Shader(mat.node_tree)
    old=lambda name:p.inputs[name].links[0].from_socket
    rough=old('Roughness')
    gold=old('Metallic')
    s.set(old('Normal').node,Strength=.18)
    s.set(p,Roughness=s.add(s.range(rough,0.,1.,.545,.786),s.mul(-.17,gold)),
          Metallic=s.mul(.64,gold),Specular_IOR_Level=.325,Coat_Weight=.024,Coat_Roughness=.44)
    mesh.shade_smooth()
    pts=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',pts.ravel())
    ids=np.unique(pts,axis=0,return_inverse=True)[1].ravel()
    tri=np.empty((len(mesh.loop_triangles),3),'i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    a,b,c=pts[tri].transpose(1,0,2)
    face=np.cross(b-a,c-a)
    idx=ids[tri].ravel()
    normal=np.zeros_like(pts)
    np.add.at(normal,idx,np.repeat(face,3,axis=0))
    def unit(x):return x/np.maximum(1e-12,np.linalg.norm(x,axis=1,keepdims=True))
    normal=unit(normal)
    # 距離と面の角度を考慮し、背の曲率を残す。溝を越えて平均しない。
    i,j=ids[tri].ravel(),ids[np.roll(tri,1,axis=1)].ravel()
    w=np.maximum(0,(normal[i]*normal[j]).sum(1))[:,None]
    for _ in range(5):
        acc=normal.copy()*2
        np.add.at(acc,i,w*normal[j])
        normal=unit(acc)
    mesh.normals_split_custom_set_from_vertices(normal[ids].tolist())
    mesh.update()

def board(obj,x0,x1,profile):
    # 側板は窓台とその下の額縁が通る凹形断面を持つ。上端は窓上の蛇腹の下。
    mat=obj.active_material
    mesh=bpy.data.meshes.new(obj.name+' • cut')
    m=len(profile)
    vertices=[(.001*x,.001*y,.001*z)for x in (x0,x1)for y,z in profile]
    faces=[tuple(reversed(range(m))),tuple(range(m,2*m))]
    for i in range(m):
        j=(i+1)%m
        faces.append((i,j,m+j,m+i))
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(mat)
    mesh.update()
    obj.data=mesh
    obj.location=(0.,0.,0.)
    obj.scale=(1.,1.,1.)
    for mod in obj.modifiers:
        if mod.type=='BEVEL':
            mod.width=.00145
            mod.segments=4

def bind(shot):
    if getattr(shot,'bound',False):return
    o=shot.sc.objects
    for side in ('Hi','Lo'):
        for letter,y in zip('ACB',(.695,1.020,1.345)):
            row=o[f'WS_LeftBooks_{side}_{letter}']
            row.location.y=y
            row.location.z+=.000009
            row.scale.y*=.891
    for i in range(4):o[f'WS_RightBooks4K_{i}'].location.z-=.000491
    for label in ("V2","Redstone","SaturnV"):
        o["WS_Shelf_Rocket_"+label].location.z+=.000009
    leather(o['WS_LeftBooks_Hi_A_M0'].data)
    def box(name,x,u,y,v,z,w):
        board(o['WS_'+name],x,u,[(y,z),(v,z),(v,w),(y,w)])
    board(o['WS_Shelf_SideN'],-1380,-940,[(1515,.01),(1559,.01),(1559,907),(1529,907),
        (1529,963),(1559,963),(1559,2468),(1515,2468)])
    board(o['WS_Shelf_Back'],-1425,-1380.02,[(475,.01),(1559,.01),(1559,907),(1529,907),
        (1529,963),(1559,963),(1559,2468),(475,2468)])
    box('Shelf_SideS',-1379,-940,475,525,780.01,2468)
    for i,z in enumerate((802,1222,1862,2322)):
        box('Shelf_Board_'+str(i),-1380,-930,525.015,1514.985,z,z+36)
    box('RightWall_BookcaseBack',1535,2129.98,1430,1489,.01,2775)
    box('RightWall_BookcaseSideL',1535,1585,1210,1429.98,.01,2775)
    for i in range(4):
        z=902.5+380*i
        box('RightShelf_Board_'+str(i),1585.02,2129.98,1220,1429.98,z,z+35)
    for obj in shot.study.room.children:
        if obj.name.startswith('Display'):obj.location.x-=.00019 if obj.data.name.startswith(('Label','Stamped'))else .0011
    shot.office.update()
    from volumes04 import arrange
    arrange(shot)
    shot.bound=True
