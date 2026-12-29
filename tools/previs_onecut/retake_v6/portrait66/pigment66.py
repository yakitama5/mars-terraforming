"""支給原画の眉山と唇の赤みを局所的に戻す。色入力だけを変更する。"""
import bpy
import numpy as np
from designer_source import BODY
from materials import Shader
from workshop import drive


def fade(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def masks(strands):
    # portrait41 と同じ向き。原画の R が170/255を下回る上縁を左右別に採寸。
    field = np.zeros((1000, 900, 4), 'f')
    crown, tips, lip, alpha = field.transpose(2, 0, 1)
    alpha[:] = 1
    x = np.arange(900) + .5
    y = np.arange(1000)[:, None] + .5
    for start, heights in [
        (145, [449,444,440,436,431,426,423,420,418,419,426,430,
               430,434,438,441,444,448,450,451,452,453,454,458]),
        (505, [463,460,456,453,452,449,447,445,441,438,433,432,
               433,420,418,421,425,430,435,440,446,453,462]),
    ]:
        xs = start + 10*np.arange(len(heights))
        edge = np.interp(x, xs, heights)
        d = y - edge
        ends = fade((x-start+6)/19)*fade((xs[-1]+6-x)/19)
        # 既存の毛先を不均一に持ち上げる。眉山の二束の隙間は残す。
        lift = np.interp(x, xs[::2], [12,19,11,16,10,17,12,9,16,11,18,10])
        row = np.minimum(y.astype(int) + lift.round().astype(int), 959)
        hair = strands[row, np.arange(900)]
        crown += ends*fade((d+18)/15)*fade((30-d)/22)
        tips += ends*fade((d+16)/11)*fade((14-d)/14)*fade(hair/.41)

    # 唇の合わせ目の暗部を20画素間隔で計測。口角ほど薄くし、人中には掛けない。
    seam = np.interp(x, np.arange(160, 701, 20),
                     [832,847,860,863,870,878,888,896,905,914,919,933,946,955,
                      962,955,948,941,927,927,922,913,900,891,885,877,869,861])
    depth = np.interp(x, [160,235,280,380,440,510,585,650,700],
                      [5,14,32,23,17,21,32,15,5])
    lip[:] = (fade((x-170)/56)*fade((705-x)/52)
              *fade((y-seam+depth+4)/12)*fade((seam+8-y)/10))
    return field


def install(shot):
    s = Shader(shot.sc.objects[BODY].active_material.node_tree)
    p = s.tree.nodes['Principled BSDF']
    assert sum(n.label == 'C57 lamp' for n in s.tree.nodes) == 2
    assert not any(n.label == 'P66 pigment' for n in s.tree.nodes)
    source, = {n.image for n in s.tree.nodes if n.type == 'TEX_IMAGE' and n.image
               and n.image.name.startswith('tripo_image_fda613f5_0')}
    assert tuple(source.size) == (8192,8192) and source.colorspace_settings.name == 'sRGB'
    original, = [n for n in s.tree.nodes if n.type == 'TEX_IMAGE' and n.image
                 and n.image.name.startswith('Portrait local masks')]
    data = np.empty((960,900,4), 'f')
    original.image.pixels.foreach_get(data.ravel())
    field = masks(data[:,:,0])
    im = bpy.data.images.new('P66 local masks',900,1000,float_buffer=True,is_data=True)
    im.pixels.foreach_set(field.ravel())
    im.update()
    uv = s.node('TexCoord').outputs['UV']
    px = s.plus(s.vec('MULTIPLY',uv,(-8192,8192,0)),(5250,-6312,0))
    coords = s.vec('MULTIPLY',px,(1/900,1/1000,0))
    mask = s.node('TexImage',coords,image=im,extension='CLIP',label='P66 pigment')
    crown, tips, lip = s.node('SeparateXYZ',mask.outputs[0]).outputs
    face = s.range(s.node('Attribute',attribute_name='Portrait head').outputs['Fac'],.55,.98)
    old = drive(p,'Base Color')
    raw = s.node('TexImage',uv,image=source).outputs[0]
    red, green, _ = s.node('SeparateXYZ',raw).outputs
    # 均一な眉の地色を原画の濃淡に寄せる。既存の毛束が濃い場所は保持。
    hair = s.node('SeparateXYZ',original.outputs[0]).outputs[0]
    weight = s.mul(s.mul(face,crown),s.range(hair,.01,.33,.55,.07))
    color = s.mix(weight,old,s.scale(raw,.57))
    color = s.mix(s.mul(face,tips),color,(.041,.019,.011))
    # 線形G/R。支給の地肌は約.42、唇中央は.31、左右の山は.23。
    blush = s.range(s.calc('DIVIDE',green,red),.37,.235)
    color = s.mix(s.mul(face,s.mul(lip,blush)),color,(.81,.61,.79),op='MULTIPLY')
    s.set(p,Base_Color=color)
    s.tree.update_tag()
    assert all(l.is_valid for l in s.tree.links)
    return dict(zip(('crown','tips','lip'),[int((a>.3).sum()) for a in field.transpose(2,0,1)[:3]]))
