"""02。低い波頭から姿を見せ、左から右へ銀の帯を横切る帆船。"""
import math
from mathutils import Vector
import bpy
import numpy as np

import stage as s
import craft as c
import hull
import marine
import ocean
import nau
import tide
from clock9 import ease,smooth,blend,sha,check

SCALE = 31.


def timber(mat,bs,base):
    """外板の木目と水を吸った色。白い肋材にも同じ濡れと汚れを通す。"""
    p=s.vec(mat,"MULTIPLY",s.node(mat,'TexCoord').outputs['Object'],(SCALE,)*3)
    split=s.node(mat,"SeparateXYZ")
    s.feed(mat,split,0,p)
    x,_,z=split.outputs
    def scale(a,b,c=0.):
        return s.mathnode(mat,'MULTIPLY_ADD',a,b,c)
    char=s.noise(mat,s.vec(mat,"MULTIPLY",p,(.57,5.2,11.2)),2.09,4.,.72,.127)
    soak=s.noise(mat,s.vec(mat,"MULTIPLY",p,(1.18,1.49,.53)),1.43,5.2,.69,.29)
    drips=s.noise(mat,s.vec(mat,"MULTIPLY",p,(14.5,2.7,.83)),.416,5.,.71,.32)
    height=scale(char,.015,scale(x,scale(x,-.006),z))
    board=scale(height,3.23)
    seam=s.mathnode(mat,'PINGPONG',board,.5)
    knot=s.mathnode(mat,'FLOOR',board)
    hue=s.mathnode(mat,'SINE',scale(knot,2.147))
    join=s.mathnode(mat,'LESS_THAN',seam,.071)
    grain=scale(drips,.64,scale(soak,.54,scale(char,.77,scale(hue,.342,scale(join,-.819,.07)))))
    # 色分けの座標は 0..1。水際の塩の縁と吸水の境目は板目に沿って上下させる。
    wz=scale(drips,.41,scale(soak,.58,scale(z,1.,-.51)))
    gauge=scale(wz,1./15.)
    stain=s.ramp(mat,gauge,[(4.94/15.,(.177,.236,.26)),(5.98/15.,(.264,.315,.34)),
                         (6.241/15.,(.392,.416,.431)),(6.4/15.,(.857,.856,.821)),
                         (6.71/15.,(.522,.533,.494)),
                         (7.44/15.,(.84,.769,.656)),(9.7/15.,(.873,.781,.69)),
                         (13.7/15.,(.64,.58,.53))])
    layer=s.vec(mat,"MULTIPLY",base,s.vec(mat,"MULTIPLY",stain,grain))
    # 船尾楼と舷側の明るい横木に染みたタール。節ごとに残る色の違いを消さない。
    brightness=s.channel(mat,"RGBToBW",base)
    bleached=s.ramp(mat,brightness,[(.035,(1.,)*3),(.145,(.98,.95,.92)),
                                  (.29,(.777,.739,.695)),(.55,(.616,.531,.449))])
    layer=s.vec(mat,"MULTIPLY",layer,bleached)
    s.feed(mat,bs,"Base Color",s.vec(mat,"MULTIPLY",layer,(.647,.621,.541)))
    old=bs.inputs['Normal']
    bump=s.node(mat,"Bump")
    if old.is_linked:
        s.feed(mat,bump,'Normal',old.links[0].from_socket)
    s.feed(mat,bump,"Height",scale(join,-.59,scale(char,.72,scale(soak,.24))))
    s.feed(mat,bump,"Distance",.00081)
    s.feed(mat,bump,"Strength",.56)
    s.feed(mat,bs,"Normal",bump.outputs[0])
    wet=s.ramp(mat,gauge,[(.327,(1.,)*3),(.419,(.932,)*3),(.487,(.354,)*3),(.632,(.035,)*3)])
    s.feed(mat,bs,"Specular IOR Level",scale(wet,.298,.154))
    s.feed(mat,bs,"Coat Weight",scale(wet,.475,scale(soak,-.132,.145)))
    s.feed(mat,bs,"Coat Roughness",scale(wet,-.157,scale(drips,.163,.244)))
    s.feed(mat,bs,"Coat Normal",bump.outputs[0])


def vessel():
    obj=hull.model()
    obj.scale=(SCALE,)*3
    obj.location=(0.,0.,-tide.DRAFT)
    # 木部の白帯は色を抑え、海の反射に勝たないようにする。
    for mat in obj.data.materials:
        bs=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        base=bs.inputs["Base Color"].links[0].from_socket
        timber(mat,bs,base)
    obj["source"]=hull.FBX.name
    obj["sha256"]=hull.FBX_SHA
    # 台帳の船体はコレクション参照。加工した帆装と一体で傾ける。
    collection=bpy.data.collections.new("Verified oak hull")
    for parent in list(obj.users_collection):
        parent.objects.unlink(obj)
    collection.objects.link(obj)
    root=s.obj("Nau • buoyancy")
    link=s.obj("Nau • linked hull",None,root)
    link.instance_type='COLLECTION'
    link.instance_collection=collection
    verified={hull.FBX.name:sha(hull.FBX)}
    images={img.name:list(img.size) for img in bpy.data.images if img.packed_file}
    check(len(images)>=4 and min(images.get("model_basecolor.jpg",(0,)))==8192,"船体のテクスチャ")
    return root,verified,images


def position(f):
    n=f-1.
    t=tide.time(f)
    lateral=6.22*t+.14*math.sin(2.8*t)
    bearing=ocean.FORWARD
    d=ocean.DISTANCE+.30*math.sin(1.09*t)-4.68*ease(14.,154.,n)
    p=-bearing*d-ocean.RIGHT*lateral
    p.z=float(tide.level(p.x,p.y,t,True))*.77+1.43+.124*math.cos(2.38*t)
    # うねりに乗って眼の高さが先行して上がり、波が崩れる間は同じ高さで海面を追う。
    # 一気に船底まで見せず、約一秒をかけて波頭を画面下へ送る。
    crest_height=.068+.823*smooth(-1.53,14.39,n)
    p.z=blend(crest_height,p.z,ease(17.,45.,n))
    a=.221+.014*math.sin(2.*t+.6)-.037*(1.-ease(0.,36.,n))
    sight=bearing+Vector((0.,0.,a))
    return p,sight


def build(sc,draft,cut):
    cam=sc.camera
    cam.data.clip_end=3000.
    cam.data.lens=26.
    cam.data.dof.use_dof=True
    root,verified,images=vessel()
    framing=nau.Loft(root,sc)
    framing.rig()
    surface=ocean.mesh(sc,draft)
    spray=ocean.spray()
    ocean.lighting()
    rope,read_rope=marine.stay(cam,sc,False)
    for f in range(0,sc.frame_end+2):
        t=tide.time(f)
        sc.render.motion_blur_shutter=.174+.326*smooth(20.,38.,f)-.238*smooth(146.,168.,f)
        s.key(sc.render,f,'motion_blur_shutter')
        height,heel,trim=tide.body(t)
        root.location.z=height
        root.rotation_euler=(heel,trim,.012*math.cos(1.32*t))
        s.key(root,f,'location','rotation_euler')
        p,v=position(f)
        s.place(cam,p,p+v)
        cam.data.dof.focus_distance=1./(blend(1./1.722,1./47.,smooth(14.,32.,f)))
        cam.data.dof.aperture_fstop=7.8+17.4*smooth(32.,18.,f)
        s.camera_key(cam,f)
        rope(f)
    def card(sc,f):
        t=tide.time(f)
        def read(pt):
            return s.follow(sc,root.matrix_world@Vector(pt))
        eye=cam.matrix_world.translation
        hit,p,_,_=surface.ray_cast(eye+Vector((0.,0.,5.)),Vector((0.,0.,-1.)))
        check(hit and eye.z>p.z, f'カメラが波に接触 F{f} / {eye.z-p.z}')
        return dict(clearance=eye.z-p.z,shutter=sc.render.motion_blur_shutter,view=marine.optical(cam),verified_assets=verified,textures=images,
                    ship_x=t*tide.SPEED,pose=tide.body(t),bow=read((11.69,0.,0.)),
                    stem=read((15.,0.,7.)),stern=read((-13.69,0.,0.)),mast=read((-3.03,0.,27.8)),lamp=read(framing.lantern),
                    rope=read_rope(),depth=cam.location.z-float(tide.level(cam.location.x,cam.location.y,t)))
    spray(1)
    return spray,card
