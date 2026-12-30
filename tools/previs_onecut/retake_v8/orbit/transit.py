"""探査船の接近・離脱。左右に短くトラックし、手前の翼を居住区の前に通す。"""
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock8 import BASE, OUT, V6

HULL = BASE/'retake_v7/hull'
sys.path.insert(0,str(HULL))
import takes
takes.STORE = OUT/'orbit'
from takes import SILVER, EARLY, LATE

SPAN = {SILVER:(61,213), EARLY:(185,270), LATE:(271,419)}
PROBE = {SILVER:(70,79,89,98,105,121,151,182,209),
         EARLY:(187,200,218,230,246,262,270),
         LATE:(271,278,296,331,371,410)}


def launch(name,key,selection):
    from shoot import launch04, SOURCES
    assert os.environ['MARS_SERIAL_LOCK']==str(V6/'cycles.lock')
    launch04.LOCAL = HERE
    for unit in SPAN if key=='both' else (key,):
        a,b = SPAN[unit]
        frames = PROBE[unit] if selection=='picks' else takes.frames(unit,
                f'{a}..{b}' if selection=='all' else selection)
        assert a<=min(frames)<=max(frames)<=b
        spec = ','.join(map(str,frames))
        dest = takes.folder(name)/unit
        if unit==SILVER:
            asset = BASE/'assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend'
            launch04.work('transit',asset,dest,[spec])
        else:
            launch04.work('transit',BASE/'assets'/SOURCES[7],dest,['native','frames:'+spec])


def ease(f,a,b):
    u = max(0.,min(1.,(f-a)/(b-a)))
    return u**3*(10.-15.*u+6.*u*u)


def rail(f,scene):
    # 第7章側は月の実寸を保つため14.5倍で組まれた同一モデル。
    if scene==1:
        u = ease(f,62,106)*ease(f,166,106)
        focus = ease(f,67,97)*ease(f,159,117)
        return .54*u,-.244*u,focus,-5.85*focus,1.31
    u = ease(f,196,267)*ease(f,312,267)
    focus = ease(f,193,241)*ease(f,312,276)
    return .415*u,-.207*u,focus,-1.34*focus,1.99


def dolly(camera,scene,dest,seal):
    import numpy as np
    from mathutils import Quaternion, Vector
    assert camera.parent is None and camera.rotation_mode=='QUATERNION'
    assert camera.data.dof.use_dof and not camera.data.dof.focus_object
    assert max(abs(x) for x in camera.delta_location)==0
    first,last = (60,170) if scene==1 else (182,317)
    scale = 1. if scene==1 else 14.5

    def channels(owner):
        ad = owner.animation_data
        return {(fc.data_path,fc.array_index):fc for fc in
                ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves}

    motion = channels(camera)
    lens = channels(camera.data)
    distance,iris = 'dof.focus_distance','dof.aperture_fstop'
    times = np.arange(first*8,last*8+1)/8
    records = []
    for t in times:
        f = float(t)
        q = Quaternion([motion['rotation_quaternion',i].evaluate(f) for i in range(4)])
        q.normalize()
        dx,dy,pull,shift,aperture = rail(f,scene)
        lateral = q @ Vector((dx*scale,dy*scale,0.))
        focus = lens[distance,0].evaluate(f)
        fstop = lens[iris,0].evaluate(f)
        # 直径を補間し、シャッター前後にも同じ連続軌道を使う。
        stop = 1./((1.-pull)/fstop+pull*scale/aperture)
        records.append([f,*lateral,focus+scale*shift,stop,focus,fstop])
    rows = np.array(records)
    assert rows[:,4].min()>0 and rows[:,5].min()>.1
    assert np.linalg.norm(rows[:,1:4],axis=1).max()<.61*scale
    camera.keyframe_insert(data_path='delta_location',frame=first)
    motion = channels(camera)
    for fc,values in [(motion['delta_location',i],rows[:,i+1]) for i in range(3)]+[
            (lens[distance,0],rows[:,4]), (lens[iris,0],rows[:,5])]:
        assert not fc.modifiers
        prior = [tuple(k.co) for k in fc.keyframe_points if k.co.x<first or k.co.x>last]
        coords = np.array(sorted(prior+list(zip(times,values))),'f')
        pts = fc.keyframe_points
        pts.clear()
        pts.add(len(coords))
        pts.foreach_set('co',coords.ravel())
        for k in pts:
            k.interpolation = 'LINEAR'
        fc.update()
        assert max(abs(fc.evaluate(float(x))-v) for x,v in zip(times,values))<.00025
    for owner in (camera,camera.data):
        owner.animation_data.action.update_tag()
    settings = dict(scene=scene,scale=scale,fields=['frame','x','y','z','focus','iris','old_focus','old_iris'],
                    records=records)
    seal(dest/'rail.json',settings)
    print('STEP TRACK',scene,len(rows),min(rows[:,5]),flush=True)


def expose(dest):
    import runpy
    assert os.environ['MARS_SERIAL_LOCK']==str(V6/'cycles.lock')
    assert dest.parents[1]==takes.STORE and dest.name in SPAN
    sys.path.append(str(BASE/'v3'))
    import coatings
    from laminate import fit
    install,scripts = coatings.install,coatings.scripts
    coatings.scripts = lambda:(*scripts(),HERE/'transit.py',HERE/'laminate.py')

    def finish(items,shuttle,scene):
        result = install(items,shuttle,scene)
        result['return_light'] = fit(items,shuttle,scene)
        if scene==7:
            import shoot07_local as shot
            prepare = shot.prepare

            def route(stage):
                dolly(stage.cam,scene,dest,shot.seal)
                return prepare(stage)

            shot.prepare = route
        return result

    coatings.install = finish
    if dest.name==SILVER:
        sys.path.insert(0,str(takes.V6/'cladding32'))
        import silver
        prepare = silver.prepare

        def route(sc,folder):
            ship,grain,receipt = prepare(sc,folder)
            dolly(sc.camera,1,dest,silver.seal)
            receipt['rail'] = silver.digest(dest/'rail.json')
            return ship,grain,receipt

        silver.prepare = route
    runpy.run_path(str(HULL/('leaving.py' if dest.name==SILVER else 'returning.py')),run_name='__main__')


if __name__=='__main__':
    if '--' in sys.argv:
        sys.dont_write_bytecode = True
        sys.path.insert(0,str(HERE))
        expose(Path(sys.argv[sys.argv.index('--')+1]))
    else:
        sys.path.insert(1,str(BASE/'retake_v6'))
        launch(*sys.argv[1:])
