"""接写の手とレンズ。評価後の皮膚面と実ガラスの距離・蝋柱への余裕を別々に残す。"""
import bpy
import numpy as np

from bench.glass import RADIUS, RIM, BEVEL, CURVE
from bench.candle import LIGHT


def vertices(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    buf = np.zeros((len(evaluated.data.vertices), 3), dtype='f')
    evaluated.data.vertices.foreach_get('co',buf.ravel())
    return buf


def grip(v, labels=None):
    rho = np.hypot(v[:,0],v[:,2])
    height = np.abs(v[:,1])
    extent = np.sqrt(CURVE**2-np.minimum(rho,RADIUS-BEVEL)**2)
    base = np.sqrt(CURVE**2-(RADIUS-BEVEL)**2)
    axial = height-RIM*.5-BEVEL-(extent-base)
    edge = np.hypot(np.maximum(0.,rho-(RADIUS-BEVEL)), np.maximum(0.,height-.5*RIM))-BEVEL
    dist = np.where(rho<RADIUS-BEVEL,axial,edge)
    z = (v if labels is None else labels)[:,2]
    masks = {'index': z>.031, 'thumb':z<-.031, 'other':abs(z)<=.031}
    return {k:round(float(dist[mask].min())*1000.,5) for k,mask in masks.items()}


def approach(v, matrix):
    rot = np.array(matrix.to_3x3(),dtype='f')
    delta = np.array(matrix.translation-LIGHT,dtype='f')
    p = v@rot.T+delta
    radius = np.hypot(p[:,0],p[:,1])
    # 保守的に蝋受けと巻き蝋の外接円筒、炎は揺れ幅込みの円筒とする。
    wax = np.maximum(radius-.0178,p[:,2]+.012)
    flame = np.maximum(radius-.009,abs(p[:,2]-.004)-.025)
    return dict(wax_mm=round(float(wax.min())*1000.,4),flame_mm=round(float(flame.min())*1000.,4))


def clearance(verts,matrix):
    from bench.instruments import DISH, REST
    from bench.candle import DESK_Z
    pos = verts @ np.array(matrix.to_3x3(), dtype='f').T + np.array(matrix.translation,dtype='f')
    offset = pos - np.array(DISH,dtype='f')
    rho = np.hypot(offset[:,0],offset[:,1])
    z = offset[:,2]
    rim = np.maximum(abs(rho-.1015)-.0075,.0) + np.maximum(z-.038,.0)
    rim = np.where((z<.038)&(abs(rho-.1015)<.0075),np.maximum(abs(rho-.1015)-.0075,z-.038),rim)
    sand = np.maximum(rho-.094, z-(.02858-.0042*np.minimum(1.,rho/.049)**3+.004*(rho/.094)**5))
    return dict(table_mm=round(float(pos[:,2].min()-DESK_Z)*1000.,3),
                rim_mm=round(float(rim.min())*1000.,3), sand_mm=round(float(sand.min())*1000.,3))


def cover(verts,matrix,disc):
    """第二の手とレンズの接近距離。レンズの外周外の手は面の判定から除く。"""
    view=disc.inverted() @ matrix
    p=verts @ np.array(view.to_3x3(),dtype='f').T + np.array(view.translation,dtype='f')
    rho=np.hypot(p[:,0],p[:,2])
    mask=rho<RADIUS-BEVEL
    if mask.any():
        height=np.sqrt(CURVE**2-rho[mask]**2)-np.sqrt(CURVE**2-(RADIUS-BEVEL)**2)+RIM*.5+BEVEL
        return round(float((abs(p[mask,1])-height).min())*1000.,3)
    return None
