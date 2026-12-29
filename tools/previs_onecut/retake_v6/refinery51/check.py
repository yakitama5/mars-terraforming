"""原板は読み取り専用。小さな検査用シーンで追加灯、材質経路、露光の時系列を確認。"""
import sys, json
import numpy as np
from math import pi
from pathlib import Path
from types import SimpleNamespace as Items
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
R = Path(__file__).resolve().parents[1]
P = R.parent
V = P/'assets/v6_retake_assets'
OUT = V/'refinery51'
OUT.mkdir(exist_ok=True)
sys.path[:0] = [str(R), str(R/'scene05'), str(P/'v3'), str(V/'reference/kit')]
from refinery51 import rims
from ignition26 import service
from ascent import height
import structure, skin_metal
from materials import material

def simple(name):
    m,s,out = material(name)
    p = s.node('BsdfPrincipled')
    s.out(out, 'Surface', p.outputs[0])
    return m

sc = bpy.context.scene
sc.cycles.device = 'CPU'
def part(name, parent=None, mat=None, curve=False):
    data = bpy.data.curves.new(name,'CURVE') if curve else bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, data)
    sc.collection.objects.link(obj)
    obj.parent = parent
    if mat:
        obj.data.materials.append(mat)
    return obj

root = part('root')
hero = part('hero',root)
ports = [part(f'F1 port {i}',hero) for i in range(5)]
metal = skin_metal.bell()
for p in ports:
    part('Inconel wall',p,metal)
    for _ in range(15):
        part('Bell rib',p,metal)
for side in [-1,1]:
    obj = part('Section 1 '+str(side),hero)
    for i in range(3):
        obj.data.materials.append(simple('paint'))
plates = part('plates',root)
for i in range(4):
    plates.data.materials.append(structure.rivet('plate',(.22,.12,.07),.42,.61,76+i))
shoe = simple('shoe')
pistons = [part('piston',part('clamp',root,shoe)) for i in range(4)]
detail = [part('tube',ports[0],simple('tube'),True) for i in range(3)]
shot = Items(sc=sc, dawn=bpy.context.view_layer, cape=Items(root=root,hero=hero,ports=ports),
             structural=(plates,None), straps=[], detail=Items(detail=detail), pistons=pistons)
shot.bay_log = service.mount(shot,OUT)
assert shot.bay_log['geometry'] == json.loads((V/'scene05/launch26B/frames/0442.json').read_text())['screening']['construction']['geometry']
build = rims.build(shot)
assert len(shot.rim_finish)==14,build
assert all(lamp.data.energy==0 and not lamp.visible_volume_scatter and lamp.data.volume_factor==0
           and lamp.light_linking.receiver_collection for lamp in shot.rim_lights)
for mat in build['materials']:
    tree = bpy.data.materials[mat].node_tree
    assert all(l.is_valid for l in tree.links)
    assert not any(n.type=='EMISSION' for n in tree.nodes)
def step(f):
    path = V/f'scene05/launch26B/frames/{f:04}.json'
    ev = json.loads(path.read_text())['camera']['exposure_ev'] if path.exists() else -1.10
    sc.view_settings.exposure = ev
    hero.location.z = height(f)
    row = rims.update(shot,f)
    if f<=195 or f>=602:
        assert row['watts']==[0.]*3 and all(v.default_value==0 for v in shot.rim_finish)
    if f<=219:
        assert row['watts'][1:]==[0.,0.]
    assert all(w>=0 for w in row['watts'])
    for lamp in shot.rim_lights:
        tgt = Vector((0.,2.,5.) if lamp.parent==root else (0.,1.,3.24))
        assert (lamp.rotation_euler.to_matrix()@Vector((0.,0.,-1.))).dot((tgt-lamp.location).normalized())>.9999
    return row

frames = [195,219,237,265,309,345,419,442,481,527,595,602,626]
rows = {f:step(f) for f in frames}
for f in reversed(frames):
    assert rows[f]==step(f)
# 全コマの灯量に対して露光の変化を切り離した試験も行う。
sc.view_settings.exposure = -1.1
series = [rims.update(shot,f)['watts'] for f in range(1,748)]
peak = [max(values) for values in zip(*series)]
slope = [max(abs(b-a) for a,b in zip(values,values[1:])) for values in zip(*series)]
assert peak[0]<2500 and peak[1]<1200 and peak[2]<950
# 8K配管群を囲む4つの箱の全頂点が、移動する面光源の半径より内側にあるか。
xyz = np.load(OUT/'manifolds.npy').reshape(4,-1,3)
corners = np.concatenate([[np.where(mask, group.min(0), group.max(0))
                           for mask in np.ndindex(2,2,2)] for group in xyz])
margin = float('inf')
for f in range(220,602):
    rims.update(shot,f)
    for lamp in shot.rim_lights[1:]:
        point = np.array(lamp.location)+[0.,0.,height(f)]
        axis = point[:2]/np.linalg.norm(point[:2])
        r = np.array(lamp.rotation_euler.to_matrix())
        extent = np.abs(axis@r[:2,:2])@[lamp.data.size/2,lamp.data.size_y/2]
        margin = min(margin,float(((point-corners)[:,:2]@axis).min()-extent))
assert margin>0.,margin

def estimate(lamp, point, normal):
    # 面を32×32に分けた無遮蔽・単色の幾何積分。色・BSDF・多重散乱は含まない。
    r = np.asarray(lamp.rotation_euler.to_matrix())
    u,v = np.mgrid[-.5:.5:32j,-.5:.5:32j]
    delta = np.array(lamp.location)-point+u[...,None]*r[:,0]*lamp.data.size+v[...,None]*r[:,1]*lamp.data.size_y
    r2 = (delta**2).sum(axis=-1)
    cos = np.maximum(0.,delta@normal)*np.maximum(0.,delta@r[:,2])/r2
    return float(lamp.data.energy/pi*np.mean(cos/r2))
step(442)
probe = {}
for name, point, normal in [('outer', [0.,7.055,1.6], [0.,.9285,.3714]),
                            ('band', [0.,7.055,1.6], [0.,0.,-1.]),
                            ('feed', [0.,6.9,3.3], [0.,1.,0.]),
                            ('body', [0.,6.68,6.], [0.,1.,0.])]:
    probe[name] = [estimate(o,point,normal) for o in shot.rim_lights[1:]]
assert 0.<sum(probe['outer'])<sum(probe['band'])
print('PROBE',probe,'MARGIN',margin)
result = dict(blender=bpy.app.version_string, build=build, geometry=shot.bay_log['geometry'],
              frames=rows, margin_m=margin, warm_irradiance=probe, fixed_exposure_peak=peak, fixed_exposure_delta=slope)
(OUT/'verified.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('RIMS VERIFIED',peak,slope,rows[442])
