"""眉の上縁を覆う P66 の毛先を、束の流れに沿って間引く。"""
import numpy as np


def shape(field):
    # 支給原画の局所座標。眉頭から眉山へ流れを寝かせ、先端を細める。
    # x, y, 水平移動/深さ, 半幅, 深さ, 間引き率
    cuts = [
        (356, 451, .51, 4, 14, .88),
        (329, 447, .85, 6, 15, .98),
        (320, 445, .92, 3, 10, .76),
        (291, 434, 1.32, 6, 14, .95),
        (249, 425, 1.65, 6, 12, .84),
        (521, 457, -.55, 4, 14, .88),
        (546, 449, -.82, 6, 17, .99),
        (555, 448, -.89, 3, 12, .84),
        (580, 440, -1.28, 7, 15, .97),
        (610, 432, -1.65, 6, 12, .87),
    ]
    y, x = np.mgrid[390:490,100:780].astype('f') + .5
    gap = np.zeros_like(x)
    for cx, cy, slope, width, depth, strength in cuts:
        t = (y-cy)/(depth*.78)
        u = (x-cx-slope*(y-cy))/(width*.72*np.clip(1-.44*t,.4,1.25))
        np.maximum(gap, strength*np.exp(-u*u-t**4), out=gap)
    mask = field[390:490,100:780,:2]
    mask *= 1-gap[:,:,None]*np.array([.65,.95], 'f')


def install(shot):
    from portrait66 import pigment66
    result = pigment66.install(shot)
    nodes = shot.sc.objects[pigment66.BODY].active_material.node_tree.nodes
    image, = [n.image for n in nodes if n.label == 'P66 pigment']
    field = np.empty((1000,900,4), 'f')
    image.pixels.foreach_get(field.ravel())
    shape(field)
    image.pixels.foreach_set(field.ravel())
    image.update()
    return {key: int((field[:,:,i]>.3).sum()) for i,key in enumerate(result)}
