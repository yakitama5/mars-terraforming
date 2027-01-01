"""手前の斜帆。寄りで見ていた麻布をそのまま張り、縁を縫い込む。"""
import math

import bpy
import numpy as np
from mathutils import Vector

import craft as c
import rigging
import stage as s
from clock9 import ease, smooth
from sea.darn import seams


def xyz(data):
    a = np.empty((len(data),3),'f')
    data.foreach_get("co",a.ravel())
    return a


def tighten(root, sail):
    # 旧帆の UV と形状キーの頂点順を維持し、補修布と縁綱が同時に風を受ける。
    data = sail.data
    n = len(data.loops)
    indices = np.empty(n,"i")
    data.loops.foreach_get('vertex_index',indices)
    coords = np.empty((n,2),"f")
    data.uv_layers.active.data.foreach_get("uv",coords.ravel())
    uv = np.zeros((len(data.vertices),2),"f")
    uv[indices] = coords
    u,v = uv.T
    base = xyz(data.vertices)
    strain = np.clip((v-.15)*1.78,0.,1.)
    wind = np.sin(math.pi*v/v.max())*np.sin(math.pi*(u-u.min())/np.ptp(u))
    pull = np.zeros_like(base)
    pull[:,1] = strain*(-.67*base[:,1] - .59*wind - .063*np.sin(1.73*u+.92*v))
    # 同じ帆幅で縫い詰めた所を風上に寄せ、地の布のたわみを一反ずつ変える。
    # 改訂1と共有する接続点では元の法線と明るさを保つ。
    bolt=np.rint(u/.486)
    seam=u-.486*bolt+.0021*np.sin(5.79*v+bolt)
    ridge=np.exp(-np.square(seam/.032))
    slack=.5-.5*np.cos(seam*(2.*math.pi/.486))
    gust=1.+.293*np.sin(v*2.8+1.12*bolt)+.173*np.sin(v*6.8+.92*bolt)
    pull[:,1]+=strain*(.0121*ridge*gust-.0178*slack*(.58+.43*wind)*gust-.151*wind)
    pull[:,0] = strain*(-.21*v+.013*v*v-.0036*np.sin(2.*np.pi*seam/.486)*gust)
    # 右舷の裾綱と帆耳から異なる角度で引かれる皺。縦の縫い目だけが立たないようにする。
    draw=u-.43*v+.196*np.sin(.64*u+.457*v)+.071*np.sin(1.89*u+.571*v)
    pleat=np.sin(6.63*draw+.72*np.sin(4.23*draw+.55*v)+.528*np.sin(3.1*v-2.7*u))
    turn=np.sin(7.16*(u+.77*v)+.91*np.cos(4.34*v-.387*u))
    tension=(1.-.651*wind)*(.61+.389*np.cos(.89*u+1.71*v))
    pull[:,1]+=strain*((.019+.024*tension)*pleat+.0137*turn*tension)
    pull[:,0]+=strain*(.0193*np.sin(2.61*v+1.82*u)+.0096*pleat)
    # 斜光で黒線になる折り返しの透過を、遠ざかるほど少しだけ戻す。
    cloth=data.materials[0]
    found=0
    for node in cloth.node_tree.nodes:
        if node.type!='MATH' or node.operation!='MULTIPLY':
            continue
        for socket in list(node.inputs)[:2]:
            if not socket.is_linked and abs(socket.default_value+.341)<1.e-5:
                for g,k in ((1293,-.341),(1301,-.206),(1317,-.169),(1334,-.142)):
                    socket.default_value=k
                    socket.keyframe_insert(data_path='default_value',frame=g)
                found+=1
    if found!=1:
        raise ValueError("継ぎ目の透過率を照合できません")
    pull[:,2] = strain*(.75*wind+.026*np.sin(u*4.+v))
    sail.shape_key_add(name="Sheets hauled tight",from_mix=False)
    blocks = data.shape_keys.key_blocks
    blocks[-1].data.foreach_set("co",np.ascontiguousarray(base+pull).ravel())
    targets = [blocks]
    relative = [(key.name,xyz(key.data)-base) for key in list(blocks)[1:]]

    def insert(name,index,mesh,material,offset=None):
        x = base[index]
        pt = x[:,None,:] + mesh if offset is None else x+offset
        obj = s.grid(name,pt,material,parent=root)
        obj.shape_key_add(name='Cut')
        for keyname,relative_coords in relative:
            rel = relative_coords[index]
            result = pt+(rel[:,None,:] if offset is None else rel)
            sk = obj.shape_key_add(name=keyname,from_mix=False)
            sk.data.foreach_set('co',np.ascontiguousarray(result,dtype='f').ravel())
            sk.slider_min = -2.
        targets.append(obj.data.shape_keys.key_blocks)
        return obj

    line = rigging.hemp(.57,True)
    for edge in (True,False):
        index = np.flatnonzero(u>u.max()-.0002 if edge else v>v.max()-.0002)
        index = index[np.argsort((v if edge else u)[index])]
        if not edge:
            index = np.r_[index[::3],index[-1]]
        points = base[index]
        t = np.gradient(points,axis=0)
        a = np.cross(t,np.array((.0,1.,.0),"f"))
        a /= np.maximum(.00001,np.linalg.norm(a,axis=-1,keepdims=True))
        angle = np.linspace(0.,math.tau,17,dtype="f")[None,:]
        phase = np.cumsum(np.linalg.norm(t,axis=-1))[:,None]*18.
        r = (.044+.004*np.cos(3.*angle+phase))
        ring = (a[:,None,:]*(r*np.sin(angle))[...,None]
                + np.array([0.,1.,0.])*(r*np.cos(angle))[...,None])
        insert("Leech • reinforced edge",index,ring,line)
    rows = len(np.flatnonzero(u>u.max()-.0002))
    grid = np.arange(len(base)).reshape(rows,-1)
    for left,right,top,bottom in ((1.44,2.44,2.62,3.59),(3.61,4.12,2.574,3.09),
                                  (2.61,3.66,4.85,5.31),(4.54,4.69,.04,6.43),
                                  (-3.46,4.69,6.35,6.44)):
        ii = (u[grid[0]]>=left)&(u[grid[0]]<=right)
        jj = (v[grid[:,0]]>=top)&(v[grid[:,0]]<=bottom)
        index = grid[jj][:,ii]
        band = right-left>2. or bottom-top>2.
        cloth = rigging.canvas(close=not band,tone=1.17 if band else .884,transmission=-.061)
        out = next(node for node in cloth.node_tree.nodes if node.type=='OUTPUT_MATERIAL')
        old = out.inputs[0].links[0].from_socket
        trace = s.channel(cloth,'BsdfTransparent',(.95,.98,1.,1.))
        s.feed(cloth,out,0,s.channel(cloth,'MixShader',.47 if band else .341,old,trace))
        displacement = np.zeros((*index.shape,3),'f')
        displacement[...,1] = -.008
        if not band:
            # 縫い留めた四辺から中心へ浮き、端には針で引いた山が残る。
            a,b = (u[index]-left)/(right-left),(v[index]-top)/(bottom-top)
            t = np.minimum(np.minimum(a,1.-a),np.minimum(b,1.-b))
            relief = np.sin(math.pi*a)*np.sin(math.pi*b)
            pleat = 62.*(a+.61*b)+3.5*np.sin(17.*a-7.*b)
            displacement[...,1] -= relief*(.033+.018*np.sin(21.*a+5.63*b)+.009*np.cos(12.4*b-8.*a))
            displacement[...,1] -= .012*np.cos(pleat)*np.exp(-t*18.)*np.minimum(t*33.,1.)
            # 不規則な端を下糸とともに引き、切れた四隅の先だけを斜めに折る。
            waft=(.018*np.sin(13.*a+4.1*b)+.011*np.cos(9.7*b-6.1*a))
            displacement[...,0]+=waft*(.48+.52*np.cos(6.283*a))
            displacement[...,2]+=.019*np.cos(11.2*a+2.63*b)*np.cos(3.14159*b)
            displacement[...,2]-=.027*np.maximum(.0,1.-4.7*(a+b))
        patch = insert("Second cloth • darning",index,None,cloth,displacement)
        rolled = patch.modifiers.new("Turned edge","SOLIDIFY")
        rolled.thickness = .0052
        rolled.offset = .0
        rigging.bind_uv(patch,v[index]+.15*u[index]+1.219,u[index]-.176*v[index]+.142)
        if not band:
            stitched=base.copy()
            stitched[index,0]+=displacement[...,0]
            stitched[index,2]+=displacement[...,2]
            def follow(name,sel,mesh,material):
                shifted=mesh+(stitched[sel]-base[sel])[:,None,:]
                insert(name,sel,shifted,material)
            seams(index,stitched,follow,int(100.*left))
    # 裾綱の端は風で動く帆耳の評価位置へ毎コマ取り付ける。
    tip_index = int(grid[-1,-1])
    from sea.escort import pin
    tack = pin()
    sheet = c.thread("Clew • downhaul",[base[tip_index],tack],.031,line,root)
    end = sheet.data.splines[0].points[0]
    turning = c.thread("Clew • return",[base[tip_index],tack-Vector((.072,.047,.018))],.021,line,root)
    tail = turning.data.splines[0].points[0]
    block = s.obj("Clew • purchase",parent=root)
    block.rotation_mode = 'QUATERNION'
    oak = c.wood("Clew • oiled oak",dark=.546,wet=.813)
    metal = c.aging("Clew • salt",rough=.431,dark=.28)
    c.lathe("Clew • cheek",[(.0,.013),(.031,.09),(.07,.107),(.192,.096),(.239,.047),
                             (.247,.023)],oak,block,26,False)
    c.rod("Clew • pin",(0.,-.114,.129),(0.,.114,.129),.049,metal,block,.049)
    for j in range(3):
        belt = [(.108*math.cos(a),.111*math.sin(a),.069+j*.026) for a in np.linspace(
                0.,math.tau,32,endpoint=False)]
        c.thread("Clew • strop",belt,.014,line,block,2,True)
    offsets = [Vector(key.data[tip_index].co)-Vector(base[tip_index]) for key in list(blocks)[1:]]
    # 既存キーが旧01末で停止しないように風の位相を続ける。
    for g in range(1287,1386):
        q = g-1231
        values = (.52+.41*math.sin((q-40.)*.077),math.cos(.193*q),
                  math.cos(.193*q+math.pi*.5),ease(1295.,1323.,g))
        clew = Vector(base[tip_index])+sum((dv*v for dv,v in zip(offsets,values)),Vector((0.,0.,0.)))
        end.co = (*clew,1.)
        s.key(end,g,'co')
        block.location = clew
        block.rotation_quaternion = (tack-clew).to_track_quat('Z','Y')
        tail.co = (*(clew+block.rotation_quaternion@Vector((-.059,-.042,.166))),1.)
        s.key(tail,g,'co')
        s.key(block,g,'location','rotation_quaternion')
        for keys in targets:
            for sk,val in zip(list(keys)[1:],values):
                sk.value = val
                s.key(sk,g,'value')


def transmitted(root,sail):
    link = bpy.data.collections.new("Light through sail")
    for obj in bpy.context.scene.objects:
        if obj==sail or obj.name.startswith("Second cloth"):
            link.objects.link(obj)
    light = s.light("Moon • through the driver","SPOT",(.466,.712,1.),0.,(0.,2.,0.),(0.,0.,0.))
    light.light_linking.receiver_collection = link
    light.data.shadow_soft_size = .145
    light.data.spot_blend = .92
    edge = bpy.data.collections.new("Reef knots • rim")
    for obj in bpy.context.scene.objects:
        if obj.type in ('CURVE','MESH') and obj.name.startswith(("Mending","Leech • reinforced",
                                 "Second cloth","Chainwales","Ratlines","Clew •")):
            edge.objects.link(obj)
    reflected=s.light("Canvas • sea return","AREA",(.684,.802,1.),248.,(4.96,-2.3,-4.01),
                      (2.04,.0,-5.33),(.93,5.814))
    reflected.parent=root
    reflected.light_linking.receiver_collection=edge

    def position(g,eye,moon):
        normal = root.rotation_euler.to_matrix() @ Vector((0.,1.,0.))
        d = (root.location-eye).dot(normal)/normal.dot(moon)
        hit = eye + moon*d
        # 組織の山で散った光の裾。帆を離れる前に直射方向へ戻す。
        hit.z -= .392*ease(1294.,1299.,g)*ease(1319.,1303.,g)
        t = ease(1298.,1329.,g)
        light.data.color = (.744-.213*t,.883-.138*t,1.)
        s.place(light,hit+1.9*moon,hit)
        light.data.spot_size = 2.*math.atan2(.18+max(0.,d)*(.135+.047*ease(1314.,1331.,g)),1.9)
        light.data.energy = 488.*smooth(1297.,1326.,g)*smooth(1348.,1340.,g)*(1.-.226*ease(1314.,1331.,g))
        s.key(light,g,'location','rotation_quaternion')
        s.key(light.data,g,'energy','spot_size','color')
    return position
