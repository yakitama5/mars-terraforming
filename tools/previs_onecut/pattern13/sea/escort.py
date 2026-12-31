"""手前を帆走する僚船。船底の砕波を主船と同じ海面上に展開する。"""
import math

import bpy
import numpy as np
from mathutils import Vector

import craft as c
import ocean
import rigging
import stage as s
import tide

K = .72
BASE = Vector((-.36,.42,-12.9))
PIN = Vector((-2.,-3.19,3.895))


def pin():
    """僚船の甲板上の繋柱を、斜帆を基準にした同じ座標で返す。"""
    return BASE+K*Vector((-PIN.y,PIN.x,PIN.z))


def basis(origin,rotation):
    mid = origin+rotation@(BASE+Vector((-.25,.37,0.)))
    axis = rotation@Vector((0.,1.,0.))
    return mid.x,mid.y,axis.x,axis.y


def wash(x,y,frame):
    x0,y0,cx,cy = frame
    u = ((x-x0)*cx+(y-y0)*cy)/K
    v = ((y-y0)*cx-(x-x0)*cy)/K
    crest,foam = tide.track(u,v)
    # 押し分けた白波が舷側へ沿っていく筋。
    skim = abs(v)-tide.half_beam(u)-.64
    joint = np.exp(-np.square((u-.48)/9.94)-np.square((skim+.19*np.sin(1.12*u))/.63))
    return K*crest+.124*joint,1.26*foam+.64*joint


def spindrift(frame,level):
    x0,y0,cx,cy = frame
    old = set(bpy.context.scene.objects)
    update = ocean.spray()
    obj, = set(bpy.context.scene.objects)-old
    obj.name = "Driver • spray"
    mesh = obj.data
    xyz = np.empty((len(mesh.vertices),3),'f')
    bs = next(n for n in mesh.materials[0].node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Emission Strength'].default_value = .064
    def setup(f):
        update(f)
        mesh.vertices.foreach_get("co",xyz.ravel())
        t = tide.time(f)
        # 粒の群れの中心に長波を、一粒ずつには元の放物運動とぶれを残す。
        u,v,z = xyz[::5].copy().T
        x = x0+K*(u*cx-v*cy)
        y = y0+K*(v*cx+u*cy)
        up = level(x,y,t)-K*tide.level(u,v,t)
        expand = xyz.reshape(-1,5,3)
        expand += .34*(expand-expand.mean(1,keepdims=True))
        u,v,z = xyz.copy().T
        xyz[:,0] = x0+K*(u*cx-v*cy)
        xyz[:,1] = y0+K*(v*cx+u*cy)
        xyz[:,2] = K*z+np.repeat(up,5)
        mesh.vertices.foreach_set('co',xyz.ravel())
        mesh.update()
    return setup


def deck(parent,source):
    duplicate = s.obj("Companion • oak hull",None,parent)
    duplicate.instance_type = 'COLLECTION'
    duplicate.instance_collection = source.instance_collection
    duplicate.location = BASE
    duplicate.rotation_euler.z = math.pi*.5
    duplicate.scale = (K,)*3
    # カメラが右へ回っているときに読める甲板の口、船縁と巻き綱。
    block = s.obj("Companion • deck",parent=parent)
    block.location = BASE
    block.rotation_euler.z = math.pi*.5
    block.scale = (K,)*3
    wood = c.wood("Companion • planks",wet=.86,dark=.591)
    dark = c.wood("Companion • oak",axis=1,wet=.55,dark=.39)
    line = rigging.hemp(.631,True)
    for j in range(6):
        path = [PIN+Vector((.132*math.cos(t),.132*math.sin(t),-.272+.047*j))
                for t in np.linspace(0.,math.tau,37,endpoint=False)]
        c.thread("Companion • turns",path,.026,line,block,2,True)
    # 檣を支える五本の索は舷側の鎖板と支え棒で受ける。
    for j in range(5):
        foot = Vector((2.13+.145*j,-2.82+.314*j,-10.76))
        c.rod("Companion • chainplate",foot-Vector((.951,.0,.0)),foot,.081,dark,parent)
        c.rod("Companion • chainplate brace",foot-Vector((.912,.0,.441)),foot,.052,dark,parent)
        c.rod("Companion • block",foot,foot+Vector((-.017,.0,.154)),.089,wood,parent,.074)
    for k in range(-12,13):
        board = c.box("Companion • quarterdeck",(-5.87,k*.215,3.166),
                      (6.873,.211,.103),wood,block,.007)
        board.rotation_euler.y = math.atan(.144)
    for j in range(7):
        c.box("Companion • stair",(-9.256-j*.205,.0,3.884+.414*j),(.297,2.26,.115),
              dark,block,.013)
    for j in range(-8,9):
        c.box("Companion • grate",(3.184,j*.167,2.941),(2.84,.064,.114),dark,block,.009)
    for j in range(-7,8):
        c.box("Companion • grate",(3.184+.163*j,.0,2.964),(.064,2.68,.115),wood,block,.007)
    for y in (-1.,1.):
        c.rod("Companion • rail",(-6.53,3.22*y,3.95),(-1.12,3.52*y,3.52),.112,dark,block)
        c.rod("Companion • rail",(-1.12,3.52*y,3.52),(6.741,3.24*y,3.539),.101,dark,block)
        for x in range(-6,7,2):
            y0 = y*(3.31-.06*abs(x))
            z0 = 2.711-.13*min(0.,x+2.)
            a,b=(x,y0,z0),(x,y0,z0+1.16)
            c.rod("Companion • post",a,b,.094,dark,block)
            c.rod("Companion • cap",b,(x,y0,b[2]+.128),.13,dark,block)
            pts = [(x+.14*math.cos(t),y0+.21*y*math.sin(.16*t),
                    z0+.581+.352*math.sin(t)) for t in np.linspace(0.,math.tau*5.,110)]
            c.thread("Companion • coil",pts,.022,line,block,1)
    parts = bpy.data.collections.new("Companion • deck return")
    for ob in block.children_recursive:
        parts.objects.link(ob)
    parts.objects.link(duplicate)
    key = s.light("Companion • sea return","AREA",(.514,.749,1.),629.,
                  (6.,-1.88,-4.78),(.74,.71,-10.848),(4.9,8.7))
    key.parent = parent
    key.light_linking.receiver_collection = parts
