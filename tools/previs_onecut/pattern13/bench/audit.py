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
from bench.action import holding,polishing,knuckles
from bench.candle import CANDLE,DESK_Z,LIGHT
from bench.contacts import vertices,approach,grip,clearance,cover
from bench.instruments import DISH
from bench.hand import build_hand
from bench.glass import build_lens,RADIUS,BEVEL,CURVE,RIM,IOR
from bench.polish import build_rubbing,animate_pads
from bench.player import Scholar
from bench.fitting import pinch


def transform(p,q):
    return Matrix.Translation(p) @ q.to_matrix().to_4x4()


def points(buf,space):
    return buf@np.array(space.to_3x3(),dtype='f').T+np.array(space.translation,dtype='f')


def nearest(a, b):
    j = np.argmin(a)
    return dict(mm=round(float(a[j])*1000.,3),at=np.round(b[j]*1000,2).tolist())


def tube(v):
    base=np.array((.704,-.117,DESK_Z+.028247),dtype='f')
    axis=np.array((-.948,-.317,.022715),dtype='f')
    axis/=np.linalg.norm(axis)
    diff=v-base
    axial=diff@axis
    radial=np.sqrt(np.maximum(.0,np.sum(diff*diff,axis=1)-axial**2))
    # 鏡筒を最も太い口金半径の外接円筒で測る。
    return nearest(np.maximum.reduce((radial-.0415,-axial-.003,axial-.6055)),v)


def roll(v):
    # 卓上右奥の巻紙を外接する円筒。折り返す上腕の裏が食い込まないかを検査。
    x,y,z=(v-np.array((.532,.221,DESK_Z+.027),dtype='f')).T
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
    def __init__(self,skin):
        self.left=BVHTree.FromObject(skin,bpy.context.evaluated_depsgraph_get())

    def __call__(self,cloud):
        # 右の押さえ指が左掌の中の点なら法線との内積が負。
        mask=np.logical_and.reduce([cloud[:,0]>-.014,cloud[:,0]<.143,
                                    cloud[:,1]>-.019,cloud[:,1]<.093,
                                    cloud[:,2]>-.091,cloud[:,2]<.071])
        best=.022
        nearest_point=None
        for p in cloud[mask][::4]:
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


def run(args):
    folder=OUT/"Pattern13"/"Bench"/args.take
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/"contacts.json"
    check(not path.exists(),"別の検証名を指定")
    draft=not args.full_mesh
    sc=s.reset(320,2)
    class Survey:
        root=s.obj("Contact sheet")
    rig=Scholar(Survey,draft)
    hold=s.obj("Optical centre",parent=Survey.root)
    glass=build_lens(hold,draft)
    skin=build_hand(hold,draft)
    pinch(skin)
    cloth=s.obj("Cloth",parent=Survey.root)
    wiping=build_rubbing(cloth,draft)
    rig.cuffs.fit(skin,wiping)
    bpy.context.view_layer.update()
    disc_points=points(vertices(glass),glass.matrix_local)
    rows={}
    for g in frames(args.picks,1711,2010):
        disc=transform(*holding(g))
        flex=transform(*knuckles(g))
        glove=disc@flex
        linen=transform(*polishing(g))
        rig.pose(g)
        animate_pads(cloth,g)
        sc.frame_set(g)
        bpy.context.view_layer.update()
        state=rig.actor.stats
        left,right=vertices(skin),vertices(wiping)
        spacing=Separation(skin) if g>=1880 else None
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
                      robe=tube(body),cuff=tube(cuffs))
        profile=rig.cards[g]
        rows[g]=dict(posture=state,tube=near,robe=fit,cuffs=robe(cuffs),eyes=profile['eyes'],
                     blink=profile['blink'],pupils={side:profile['points']['eye.'+side] for side in 'RL'},
                     lens=[list(row) for row in disc],source=list(LIGHT),
                     surface=dict(curve=CURVE,polished=RADIUS-BEVEL,edge=RIM+2.*BEVEL,ior=IOR),
                     grip=grip(points(left,flex),left),stick=approach(left,glove),
                     crown=approach(disc_points,disc),bed=clearance(disc_points,disc),
                     holding=clearance(left,glove),polishing=clearance(right,linen),
                     pad_mm=cover(right,linen,disc),rag=clearance(pads,linen),
                     rag_to_glass_mm=cover(pads,linen,disc),
                     hands=spacing(points(right,glove.inverted()@linen)) if g>=1880 else None)
        if (g-1710)%30==0:
            print(g,rows[g]['robe'],rows[g]['hands'],flush=True)
    code={base:sha(HERE/base) for base in ['hand.py','contacts.py','action.py','polish.py','player.py','audit.py',
                          'cuff.py','fitting.py','glass.py','linen.py','instruments.py','candle.py','detail.py',
                          'tracking.py','lantern.py','../people/actor.py','../people/elder.py']}
    save(path,dict(draft=draft,code=code,rows=rows))
    print("DONE",len(rows),path)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("take")
    cli.add_argument("--picks",default="1711..2010")
    cli.add_argument("--full-mesh",action="store_true")
    options=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    check(bool(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*",options.take)),"検証名")
    run(options)
