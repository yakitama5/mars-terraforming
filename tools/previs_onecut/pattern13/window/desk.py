"""窓の傍らにある記録台。手前の灯と、奥の月との距離が移動の目印になる。"""
from types import SimpleNamespace
import stage as s
import craft as c
from bench.candle import build_candle
from bench.folios import volume, pen
from bench.study import scroll


def build(room):
    h=.894
    x,y=1.228,-.29
    p=room.root
    # 柱の右側に三枚矧ぎの天板。足を張っても立ち位置を空けておく。
    for i in range(3):
        top=(x,y+(i-1)*.174,h-.025)
        c.box("Ledger • walnut",top,(.546,.173,.05),room.timbers[i],p,.0026)
    for u in (-.214,.214):
        for v in (-.211,.211):
            c.box("Ledger • turned leg",(x+u,y+v,(h-.05)*.5),(.062,.062,h-.05),
                  room.timbers[2],p,.0031)
            for z in (.737,.809):
                c.box("Ledger • pegged",(x+u,y+v,z),(.073,.073,.016),room.timbers[1],p,.0016)
        c.box("Ledger • rail",(x+u,y,.788),(.048,.425,.123),room.timbers[0],p,.0028)
    c.box("Ledger • face",(x,y-.219,.797),(.449,.041,.102),room.timbers[1],p,.003)
    # 机の見開きとは別の向きに置く。ペン先と燭芯は作業面の対角。
    for fn,title,where,yaw in ((volume,"Astronomy • open folio",(1.246,-.408),.097),
                                (pen,"Scribe • gall ink",(1.072,-.151),.49)):
        study=SimpleNamespace(**vars(room))
        node=study.root=s.obj("Ledger • stationery",parent=p)
        fn(study)
        piece=next(o for o in node.children if o.name.startswith(title))
        piece.location=(*where,h+.0002)
        piece.rotation_euler.z=yaw
    scroll(p,room.paper,(1.208,-.251,h+.00039),.311,.0194,-.056)
    candle=build_candle((1.384,-.155,h+.0002))
    candle.root.parent=p
    bounce=s.light("Folio • witness light","AREA",(1.,.516,.196),1.24,
                   (1.382,-.14,1.219),(1.21,-.32,.894),(.23,.155))
    bounce.visible_glossy=False
    return candle
