"""人物別の立ち、着座、視線、袖、屈曲試験。G末尾で各検査点を指定する。"""
import bpy
from math import radians
from mathutils import Quaternion,Vector
from people.actor import Actor,X,Y,Z
from people.measure import HEIGHTS
from people.plate import frame,lights
import stage as s


def build(sc,draft,picks):
    person='navigator' if picks[0]<1700 else 'astronomer'
    lights(sc)
    nav=person=='navigator'
    detail=picks[0]%100>=20
    trim=() if detail else ('R','L')
    actor=Actor(person,height=HEIGHTS[person],trim=trim,detail=detail)
    elder=None
    if detail and not nav:
        from people.elder import Elder
        elder=Elder(actor)
    stats={}
    for g in picks:
        mode=g%10
        params={}
        if not detail:
            if mode in (1,2,3,4,5):
                params.update(shift=(0.,.021,-.047),head=Quaternion(X,-.39),
                      chest=Quaternion(X,.09)@Quaternion(Z,-.202),
                      right=((-0.17,-.311,1.59),None,(-.69,-.32,1.18)),
                      left=((.038,-.417,1.42),None,(.49,-.365,1.061)))
            if mode in (6,7,8,9):
                params.update(seated=not nav,head=Quaternion(Z,-.384)@Quaternion(X,.18),
                    chest=Quaternion(X,.213),
                    right=((-0.12,-.444,1.144 if nav else .83),None,(-.44,-.1,.97)),
                    left=((.211,-.374,1.244 if nav else .91),None,(.63,-.4,.912)))
        else:
            blink=1. if mode in (4,5) else .31 if mode==8 else 0.
            params.update(head=Quaternion(Z,.05 if mode in (2,4,5) else -.08),
                          gaze=(.43,-1.8,2.105) if mode not in (6,7) else (-1.,-2.,1.32),
                          blink=blink,wonder=.53 if mode in (2,7) else .08)
        state=actor.pose(g,**params)
        if elder:elder.play(g,1.-params['wonder'],params['wonder'])
        stats[g]=dict(rest=actor.record,pose=state,
                      fixed={k:list(actor.landmark(k)) for k in ("eye.R","eye.L","head",
                                "shoulder.R","wrist.R","elbow.R","wrist.L","elbow.L","ankle.L")})
    def setup(g):
        m=g%10
        if detail:
            eye=Vector(stats[g]['fixed']['eye.R'])
            eye.x+=.031
            frame(sc, [0.,0.,-31.,64.,0.,-56.,0.,-59.,0.,87.][m],eye,
                  [.691,.215,.299,.533,.194,.164,.236,.594,.162,.283][m])
        else:
            z=1.32 if nav or m<6 else .962
            frame(sc,[0.,0.,85.,-90.,-24.,-139.,0.,-60.,92.,165.][m],(0.,-.082,z),
                  1.94 if m!=4 else 1.415)
    return setup,lambda sc,g:stats[g]
