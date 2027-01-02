"""05〜07 の着座と接触を評価した頂点で全コマ採寸する。"""
import argparse
import re
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent),str(HERE.parent.parent/'retake_v9')]

import stage as s
from clock9 import check,frames,OUT,save,sha
from bench.action import holding,polishing,knuckles,TUBE_BASE,TUBE_AXIS,TUBE_MOUTH,REST
from bench.candle import CANDLE,DESK_Z,LIGHT
from bench.contacts import vertices,approach,grip,clearance,cover
from bench.instruments import DISH
from bench.hand import build_hand
from bench.lens_grip import PINCH, PALM, NAILS
from bench.glass import build_lens,RADIUS,BEVEL,CURVE,RIM,IOR
from bench.polish import build_rubbing,animate_pads
from bench.player import Scholar
from bench.saddle import gaps
from bench.fitting import pinch


def transform(p,q):
    return Matrix.Translation(p) @ q.to_matrix().to_4x4()


def points(buf,space):
    return buf@np.array(space.to_3x3(),dtype='f').T+np.array(space.translation,dtype='f')


def nearest(a, b):
    j = np.argmin(a)
    return dict(mm=round(float(a[j])*1000.,3),at=np.round(b[j]*1000,2).tolist())


def tube(v):
    base=np.array(TUBE_BASE,dtype='f')
    axis=np.array(TUBE_AXIS,dtype='f')
    diff=v-base
    axial=diff@axis
    radial=np.sqrt(np.maximum(.0,np.sum(diff*diff,axis=1)-axial**2))
    # 鏡筒を最も太い口金半径の外接円筒で測る。
    return nearest(np.maximum.reduce((radial-.0415,-axial-.003,axial-.6055)),v)


def retainer(v):
    """光学図の手前に外してある押さえ環との余裕。"""
    d=v-np.array((.056,-.326,DESK_Z),dtype='f')
    envelope=np.maximum(np.hypot(d[:,0],d[:,1])-.0417,d[:,2]-.0122)
    return nearest(envelope,v)


def roll(v):
    # 卓上右奥の巻紙を外接する円筒。折り返す上腕の裏が食い込まないかを検査。
    x,y,z=(v-np.array((.548,.221,DESK_Z+.027),dtype='f')).T
    tangent=.9992001*x-.0399893*y
    normal=.0399893*x+.9992001*y
    return nearest(np.maximum(np.hypot(normal,z)-.0279,np.abs(tangent)-.0981),v)


def robe(v):
    z=v[:,2]
    bowl=v-np.array(DISH,dtype='f')
    lower=np.maximum.reduce([DESK_Z-.072-z,z-DESK_Z,v[:,1]-.256])
    rim=np.maximum.reduce([np.hypot(*bowl[:,:2].T)-.109,bowl[:,2]-.038,-bowl[:,2]])
    wax=v-np.array(CANDLE,dtype='f')
    stick=np.maximum.reduce([np.hypot(*wax[:,:2].T)-.019,wax[:,2]-.32,.164-wax[:,2]])
    return dict(desk=nearest(lower,v),dish=nearest(rim,v),wax=nearest(stick,v),
                floor_mm=round(float(z.min())*1000.,3))


class Separation:
    """両手の指先間。指頭よりも細かい間隔で評価後の皮膚の近傍を測る。"""
    def __init__(self,skin,surface):
        # 指を開いた時の小指や中指を固定範囲で除かない。各時刻の評価後頂点で囲う。
        self.lo=surface.min(axis=0)-.022
        self.hi=surface.max(axis=0)+.022
        self.left=BVHTree.FromObject(skin,bpy.context.evaluated_depsgraph_get())

    def __call__(self,cloud,stride=4):
        # 右の押さえ指が左掌の中の点なら法線との内積が負。
        mask=np.all((cloud>=self.lo)&(cloud<=self.hi),axis=1)
        best=.022
        nearest_point=None
        for p in cloud[mask][::stride]:
            xyz,normal,_,d=self.left.find_nearest(p,.022)
            if d is None:
                continue
            gap = d if normal.dot(Vector(p)-xyz)>=0. else -d
            if gap < best:
                best=gap
                nearest_point=[round(float(k)*1000,3) for k in p]
        if nearest_point is None:
            return None
        return dict(mm=round(best*1000,3),left_mm=nearest_point)


def linen_grasp(tree,v):
    """評価後の布の外面から右手の指先まで。指腹のわずかな沈みを負のmmで残す。"""
    # 二本の指の間の摘みと底の押し分けを同じ座標で調べる。
    found={}
    for k,x,y,z in [('index',3.9,8.1,11.68),('middle',.1,-8.94,11.76),
                    ('thumb',-13.68,21.86,16.5)]:
        q=np.array((x,y,z))*.001
        near=v[np.einsum('ij,ij->i',v-q,v-q)<.0115**2]
        best=.012
        here=None
        for p in near:
            point,normal,_,dist=tree.find_nearest(p,.012)
            if point is None:
                continue
            gap=dist if normal.dot(Vector(p)-point)>=0. else -dist
            if gap<best:
                best=gap
                here=[round(1000.*float(t),3) for t in p]
        found[k]=dict(mm=round(best*1e3,4),at=here)
    return found


def guard(v):
    """正面の磨き板、縁、頭飾りと、台から立つ金具を覆う外接形状。"""
    from bench.reflection import CENTRE,BASIS
    from bench.candle import CANDLE
    p=v-np.array(CENTRE,dtype='f')
    local=p@np.array(BASIS,dtype='f')
    shield=np.abs(local-np.array([.0,.0015,.001]))-np.array([.0215,.004,.041])
    cap=np.array(BASIS,dtype='f')@np.array([.0,.002,-.031])
    z=p[:,2]
    stem=np.maximum.reduce([np.abs(p[:,0]-cap[0]+.0021)-.0066,np.abs(p[:,1]-cap[1])-.0034,
                            z-cap[2]-.0031,-.135-z])
    base=v-np.array(CANDLE,dtype='f')
    rail=np.maximum.reduce([np.abs(base[:,0]+.038)-.029,np.abs(base[:,1])-.014,
                            np.abs(base[:,2]-.199)-.005])
    return nearest(np.minimum.reduce([shield.max(axis=1),stem,rail]),v)


def cheek(head,disc,glove,spacing):
    """眼・髭の表面とガラス・左手の距離。衣の袖口を除くため頭部ウェイトを選ぶ。"""
    p=points(head,disc.inverted())
    gap=np.maximum(np.abs(p[:,1])-.0071,np.hypot(p[:,0],p[:,2])-.0392)
    return dict(glass=nearest(gap,head),hand=spacing(points(head,glove.inverted())))


def patch(v,base):
    """指腹が研削縁の0.1mm以内を覆う範囲。頂点のばらつきと前後の幅も残す。"""
    rho=np.hypot(v[:,0],v[:,2])
    distance=np.hypot(rho-(RADIUS-BEVEL),np.maximum(.0,np.abs(v[:,1])-.5*RIM))-BEVEL
    result={}
    for name,sign in (('index',1.),('thumb',-1.)):
        region=v[(distance<=.0001)&(rho>RADIUS-BEVEL)&(sign*base[:,2]>.031)]
        if len(region)<2:
            result[name]=dict(count=len(region),length_mm=.0,depth_mm=.0)
            continue
        angle=np.unwrap(np.arctan2(region[:,0],region[:,2]))
        result[name]=dict(count=len(region),length_mm=round(float(np.ptp(angle)*RADIUS*1e3),4),
                          depth_mm=round(float(np.ptp(region[:,1])*1e3),4))
    return result


def flame_screen(g,tree,glove):
    """指が炎を覆わないか、炎の根元から先まで直進光路で測る。屈折後の像は別に rays.py で測る。"""
    from bench.look import framing
    inverse=glove.inverted()
    start=inverse@framing(g)[0]
    hidden,total=0,0
    for z in range(-16,25,2):
        for x in range(-4,5,2):
            if abs(x)>=5.6-.139*max(0,z):
                continue
            ray=inverse@(LIGHT+Vector((x*.001,0.,z*.001)))-start
            hit=tree.ray_cast(start,ray.normalized(),ray.length)[0]
            hidden+=int(hit is not None)
            total+=1
    return dict(hidden=hidden,total=total)


def pinch_view(g,glove,tree):
    """持ち上げる左手が自分の指先を隠していないか。透過や他の物体は試写で確かめる。"""
    from bench.look import framing
    cam,at,mm,_,_=framing(g)
    start=glove.inverted()@cam
    camera=(at-cam).to_track_quat('-Z','Y').inverted()
    def samples(name):
        joint=PINCH[name][0]
        tip=Vector(joint[:3])*.001
        radius=joint[3]*.001
        axes=(tip-start).to_track_quat('-Z','Y')
        step=.8*radius/6.
        reached=0
        count=0
        for u in range(-6,7):
            for v in range(-6,7):
                if u*u+v*v>36:
                    continue
                mark=tip+axes@Vector((u*step,v*step,0.))
                hit,*_=tree.ray_cast(start,(mark-start).normalized())
                count+=1
                # 指腹の圧縮と標本円の端を見込む。隣の節までは拾わない。
                if hit is not None and (hit-tip).length<1.45*radius:
                    reached+=1
        x,y,z=camera@(glove@tip-cam)
        check(z<-.01,f'指先が撮影機の後ろ G{g}')
        px=-1280.*mm/36./z
        return dict(rays=count,reached=reached,centre=[round(640.+x*px,3),round(360.-y*px,3)])
    return {key:samples(key) for key in ('thumb','index')}


def pupil_margin(g,skin,glove,spacing,cuffs,body,eye):
    """左眼の位置から撮影機へ一本の光線を飛ばして指の遮蔽を判定。
    投影余裕は640幅での最寄りの頂点まで。体幹は眉・鼻を除くため手前65mmで打切り。
    """
    from bench.look import framing
    cam,target,mm,_,_=framing(g)
    start=glove.inverted()@cam
    direction=glove.inverted()@Vector(eye)-start
    hit,*_=spacing.left.ray_cast(start,direction.normalized(),direction.length)
    back=np.array((cam-target).normalized())
    x=np.cross([.0,.0,1.],back)
    x/=np.linalg.norm(x)
    rot=np.column_stack([x,np.cross(back,x),-back]).astype('f')
    centre=(np.array(eye)-np.array(cam))@rot
    px=640.*mm/36.
    pupil=centre[:2]*(px/centre[2])
    def gap(v,leeway=.0):
        q=(v-np.array(cam,dtype='f'))@rot
        q=q[(q[:,2]>.0)&(q[:,2]<centre[2]-leeway)]
        if len(q)==0:
            return None
        delta=q[:,:2]*(px/q[:,2,None])-pupil
        return round(float(np.sqrt(np.min(np.sum(delta*delta,axis=1)))),3)
    return dict(visible=hit is None,finger_px=gap(points(skin,glove)),
                cuff_px=gap(cuffs),sleeve_px=gap(body,.065),
                pupil_px=[round(float(320+pupil[0]),2),round(float(180-pupil[1]),2)])


def stock(disc):
    """ガラス中心から口金中心までの軸方向距離、偏芯、法線間の角。"""
    delta=disc.translation-TUBE_MOUTH
    forward=TUBE_AXIS.dot(delta)
    side=(delta-TUBE_AXIS*forward).length
    axis=disc.to_3x3()@Vector((.0,-1.,.0))
    normal=max(.0,min(1.,abs(axis.dot(TUBE_AXIS))))
    return dict(forward_mm=round(1000.*forward,3),lateral_mm=round(1000.*side,3),
                angle_deg=round(float(np.degrees(np.arccos(normal))),3))


def hem(skin,root,relation):
    """動かした手に対し、袖の外側20段を一周ずつ測る。裏側の縫い代は除く。"""
    sleeve=next(o for o in root.children if o.name.startswith('Sleeve • pleated'))
    outer=vertices(sleeve).reshape(-1,128,3)
    ring=outer[4:24]
    p=points(ring.reshape(-1,3),relation.inverted()@root.matrix_world)
    bvh=BVHTree.FromObject(skin,bpy.context.evaluated_depsgraph_get())
    def gap(pt):
        close,normal,_,d=bvh.find_nearest(pt)
        return d if normal.dot(Vector(pt)-close)>=0. else -d
    gaps=np.array([gap(pt) for pt in p]).reshape(-1,128)*1000.
    k=np.unravel_index(gaps.argmin(),gaps.shape)
    # 飛び越して乗り上げるひだだけ。縫い目（隣接ポリゴン）の重複は除外。
    t=BVHTree.FromObject(sleeve,bpy.context.evaluated_depsgraph_get())
    hits=[(a,b) for a,b in t.overlap(t) if 3<=a//128<=23 and 3<=b//128<=23 and abs(a//128-b//128)>1]
    return dict(overlap=len(hits),min_mm=round(float(gaps.min()),3),
                at=[int(k[0])+4,int(k[1])],inside=int((gaps<0.).sum()),
                bands_mm=np.round(gaps.min(axis=1)[::3],1).tolist())


def run(args):
    folder=OUT/"Pattern13"/"Bench"/args.take
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/"contacts.json"
    check(not path.exists(),"別の検証名を指定")
    draft=not args.full_mesh
    sc=s.reset(320,2,cpu=True)  # 露光しない立体計測。GPUは撮影に残す。
    class Survey:
        root=s.obj("Contact sheet")
    rig=Scholar(Survey,draft,measure=True)
    hold=s.obj("Optical centre",parent=Survey.root)
    glass=build_lens(hold,draft)
    skin=build_hand(hold, draft, PINCH, PALM, NAILS)
    pinch(skin)
    from bench.support import fit
    fit(skin)
    cloth=s.obj("Cloth",parent=Survey.root)
    wiping=build_rubbing(cloth,draft)
    rig.cuffs.fit(skin,wiping)
    bpy.context.view_layer.update()
    from bench.saddle import install
    from bench.aperture import inspect as inspect_opening
    install(Survey,TUBE_MOUTH,TUBE_AXIS)
    cell=inspect_opening(bpy.data.objects["Objective • trial cell"])
    disc_points=points(vertices(glass),glass.matrix_local)
    portrait=[v.index for v in rig.actor.body.data.vertices
              if any(rig.actor.body.vertex_groups[w.group].name.endswith("Head") and
                     w.weight>.41 for w in v.groups)]
    rows={}
    bpy.context.view_layer.update()
    right_tree=BVHTree.FromObject(wiping,bpy.context.evaluated_depsgraph_get())
    # 炎の前を通るG1711〜1743の手は同じ形状。中指が動き始める前の表面を使う。
    hand_tree=BVHTree.FromObject(skin,bpy.context.evaluated_depsgraph_get())
    # 袖は前コマの向きから連続回転させる。採寸範囲にかかわらず撮影と同じ助走を使う。
    picks=set(frames(args.picks,1711,2010))
    for g in range(1709,max(picks)+1):
        rig.pose(g)
        animate_pads(cloth,g)
        if g not in picks:
            continue
        disc=transform(*holding(g))
        flex=transform(*knuckles(g))
        glove=disc@flex
        linen=transform(*polishing(g))
        sc.frame_set(g)
        bpy.context.view_layer.update()
        state=rig.actor.stats
        left,right=vertices(skin),vertices(wiping)
        spacing=Separation(skin,left) if g>=1780 else None
        body=points(vertices(rig.actor.body),rig.actor.body.matrix_world)
        cuffs=np.vstack([points(vertices(o),o.matrix_world)
                         for root in rig.cuffs.cuffs.values() for o in root.children
                         if o.name.startswith("Sleeve • pleated")])
        fit=robe(body)
        fit['roll']=roll(body)
        pads=np.vstack([vertices(o) for o in cloth.children if o.name.startswith('Rag • loose')])
        if fit["desk"]["mm"]<.5:
            i=int(np.argmin(np.linalg.norm(body*1000.-fit['desk']['at'],axis=1)))
            vertex=rig.actor.body.data.vertices[i]
            fit["desk"]["index"]=i
            fit["desk"]["rest"]=list(vertex.co)
            fit["desk"]["weights"]={rig.actor.body.vertex_groups[a.group].name:round(a.weight,4) for a in vertex.groups if a.weight>.05}
        near=None
        if g>=1950:
            near=dict(lens=tube(points(disc_points,disc)),skin=tube(points(left,glove)),
                      bearing_glass=gaps(points(disc_points,disc),TUBE_MOUTH,TUBE_AXIS),
                      bearing_hand=gaps(points(left,glove),TUBE_MOUTH,TUBE_AXIS),
                      robe=tube(body),cuff=tube(cuffs),offer=stock(disc),
                      retainer_lens=retainer(points(disc_points,disc)),retainer_skin=retainer(points(left,glove)))
        profile=rig.cards[g]
        shade=None
        facial=None
        if g<=1876:
            shade=dict(lens=guard(points(disc_points,disc)),skin=guard(points(left,glove)),
                       robe=guard(body),cuff=guard(cuffs))
        if 1780<=g<=1877 and portrait:
            facial=cheek(body[portrait],disc,glove,spacing)
            if 1780<=g<=1865:
                facial['line']=pupil_margin(g,left,glove,spacing,cuffs,body,profile['points']['eye.L'])
        skin_in_lens=points(left,flex)
        forearm=Vector(profile['points']['elbow.L'])-Vector(profile['points']['wrist.L'])
        palm=glove.to_3x3()@Vector((.058,.029,-.043))
        bend=round(float(np.degrees(forearm.angle(palm))),3)
        hems=dict(L=hem(skin,rig.cuffs.cuffs['L'],glove),R=hem(wiping,rig.cuffs.cuffs['R'],linen))
        rows[g]=dict(hem_trace_mm=rig.cuffs.trace(),hems=hems,posture=state,palm_angle_deg=bend,tube=near,shield=shade,face=facial,robe=fit,cuffs=robe(cuffs),eyes=profile['eyes'],
                     blink=profile['blink'],pupils={side:profile['points']['eye.'+side] for side in 'RL'},
                     flame_screen=flame_screen(g,hand_tree,glove) if g<=1743 else None,
                     lens=[list(row) for row in disc],source=list(LIGHT),
                     surface=dict(curve=CURVE,polished=RADIUS-BEVEL,edge=RIM+2.*BEVEL,ior=IOR),
                     grip=grip(skin_in_lens,left),patch=patch(skin_in_lens,left),stick=approach(left,glove),
                     crown=approach(disc_points,disc),bed=clearance(disc_points,disc),
                     holding=clearance(left,glove),polishing=clearance(right,linen),
                     pad_mm=cover(right,linen,disc),rag=clearance(pads,linen),
                     cotton=linen_grasp(right_tree,pads) if 1863<=g<=1987 else None,
                     rag_to_glass_mm=cover(pads,linen,disc),
                     pinch_view=pinch_view(g,glove,spacing.left) if 1950<=g<=1967 else None,
                     cloth_mm=[round(v*1000.,6) for v in (linen.translation-REST)[:2]],
                     pad_to_hold=spacing(points(pads,glove.inverted()@linen),stride=1) if 1863<=g<=1987 else None,
                     hands=spacing(points(right,glove.inverted()@linen)) if g>=1880 else None)
        if (g-1710)%30==0:
            print(g,rows[g]['robe'],rows[g]['hands'],flush=True)
    code={base:sha(HERE/base) for base in ['hand.py','lens_grip.py','support.py','contacts.py','action.py','saddle.py','aperture.py','polish.py','player.py','audit.py',
                          'cuff.py','fitting.py','glass.py','linen.py','instruments.py','candle.py','detail.py',
                          'tracking.py','lantern.py','look.py','scratches.py','pursuit.py','reflection.py','../people/actor.py','../people/binding.py','../people/elder.py']}
    save(path,dict(draft=draft,code=code,rows=rows,cell=cell))
    print("DONE",len(rows),path)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("take")
    cli.add_argument("--picks",default="1711..2010")
    cli.add_argument("--full-mesh",action="store_true")
    options=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    check(bool(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*",options.take)),"検証名")
    run(options)
