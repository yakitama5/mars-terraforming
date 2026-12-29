"""カウントの各前後3f。可動部の実三角形を同じフレームの画面へ落とす。"""
from pathlib import Path
import sys
# basis04の初期化後もローカルの撮影器を使い、v3の同名モジュールと区別する。
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shoot05
assert Path(shoot05.__file__).parent==Path(__file__).resolve().parent
from shoot05 import *
import spray
def plane(o,cam,dg):
    node=o.evaluated_get(dg)
    m=node.to_mesh()
    if not m or not m.polygons:
        node.to_mesh_clear()
        return None
    view=np.linalg.inv(np.array(cam.matrix_world))@np.array(node.matrix_world)
    p=np.empty(len(m.vertices)*3,'f')
    m.vertices.foreach_get('co',p)
    xyz=p.reshape(-1,3)@view[:3,:3].T+view[:3,3]
    screen=xyz[:,:2]/xyz[:,2:]*[-1.,1.]*(1280*cam.data.lens/36)+[640.,360.]
    m.calc_loop_triangles()
    ids=np.empty(3*len(m.loop_triangles),'i')
    m.loop_triangles.foreach_get('vertices',ids)
    node.to_mesh_clear()
    tri=ids.reshape(-1,3)
    good=(xyz[tri,2]<-cam.data.clip_start).all(axis=1)
    tri=tri[good]
    return screen[tri].astype('f')
def evaluate(shot,folder):
    sc=shot.sc
    c=shot.cape
    gauges=folder/'gauges'
    gauges.mkdir(exist_ok=True)
    out=[]
    for beat in [-6,24,54,84,114,144]:
        for f in range(beat-3,beat+4):
            k=636+f;n=97+f
            sc.camera=shot.cam
            sc.frame_set(f)
            # f−9〜−3は射場側だけを再評価。画像の明度は承認済み前作の合成原画で測る。
            start=shot.build.update(shot.office,shot.dawn,k)
            if f>=24:
                shot.detail.update(n)
            if beat==84:shot.deluge.sheet.update(n)
            sc.frame_set(f)
            shot.dawn.update()
            if beat==-6:items=[c.panels[1]]
            elif beat==24:items=[c.panels[0]]
            elif beat==54:items=[sc.objects['Swing arm 88.0']]
            elif beat==84:items=[shot.deluge.sheet.obj]
            else:items=[sc.objects[f'Pad_Clamp_{i}1']for i in range(4)]
            dg=shot.dawn.depsgraph
            if beat==54 and items[0].type=='EMPTY':
                items=[o for o in items[0].children_recursive if o.type in ('MESH','CURVE')]
            objects=[o for o in items if not o.hide_render]
            inv=np.linalg.inv(np.array(c.root.matrix_world))
            triangles=[]
            for o in objects:
                tri=plane(o,shot.cam,dg)
                if tri is not None:triangles.append(tri)
            path=gauges/f'{f}.npy'
            np.save(path,np.concatenate(triangles,axis=0)if triangles else np.empty((0,3,2),'f'))
            out.append(dict(f=f,beat=beat,G=G5+f,n=n,active=[o.name for o in objects],phase=start,xyz=[(inv@np.array(o.matrix_world))[:3,3].tolist() for o in objects],
               wall_x=c.panels[0].matrix_basis.translation.x,arm_z=sc.objects['Swing arm 88.0'].rotation_euler.z,water=float(spray.wet(n)),
               turn=shot.hinges[0].rotation_euler.z,thrust=liftoff.thrust(n),sha=sha(path)))
            print('STEP beat',f,len(objects),len(triangles),flush=True)
    dump(folder/'beats.json',out)
def execute():
    i=sys.argv.index('--')
    if sys.argv[i+2].startswith('frames_control:'):
        sys.argv[i+2]=sys.argv[i+2].removeprefix('frames_control:')
        from macro05 import diagnostic
        return diagnostic()
    folder=Path(sys.argv[i+1])
    shot=rig(bpy.context.scene,folder,'launch')
    evaluate(shot,folder)
    shoot(shot,folder,sys.argv[i+2])
    from post05 import probe
    probe(shot,folder)
