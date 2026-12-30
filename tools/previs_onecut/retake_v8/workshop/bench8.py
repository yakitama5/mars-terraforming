"""本撮影前に実機のBlenderでキー復元と変更の順序を往復検査。GPUは起動しない。"""
from pathlib import Path
from types import SimpleNamespace
import sys
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import BASE, OUT, ref, ENTRY, RAIL, EXIT, TESTS, RETURN, load, write
from blocking8 import read_depth
from relay8 import optics
sys.path.insert(0,str(BASE/'retake_v4/scene04'))
from rail04 import frame
from workshop import illumination


def small_room(sc):
    sc.render.resolution_x,sc.render.resolution_y = 1280,720
    sc.render.fps = 30
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = .5
    cam = sc.camera
    data = cam.data
    data.dof.use_dof = True
    data.sensor_fit = 'HORIZONTAL'
    lights = illumination(sc,None)
    return SimpleNamespace(sc=sc,cam=cam,office=bpy.context.view_layer,
                           study=SimpleNamespace(lamps=lights))


def inserted(shot, row):
    data = shot.cam.data
    k = row['frame']
    data.lens = row['lens_mm']
    data.dof.focus_distance = row['focus_m']
    data.dof.aperture_fstop = row['fstop']
    for path in ('dof.focus_distance','dof.aperture_fstop','lens'):
        data.keyframe_insert(data_path=path,frame=k)


def bench(shot):
    depth = read_depth()
    overhead = shot.cam.copy()
    overhead.data = shot.cam.data.copy()
    overhead.name = 'Into the blueprint'
    shot.sc.collection.objects.link(overhead)
    for k in range(ENTRY,EXIT+1):
        source = load(ref(k)/f'frames/{k:04}.json')['camera']
        inserted(shot,source)
        if k>=RAIL:
            inserted(SimpleNamespace(cam=overhead),source)

    def stage(k,group):
        shot.sc.camera = shot.cam
        for ob, power in shot.study.lamps.values():
            ob.data.energy = power
        result = frame(shot.sc,k)
        assert result['lens_mm']==depth[k]['lens']
        lights = {o.name:o.data.energy for o in shot.office.objects if o.type=='LIGHT'}
        return dict(camera=result,lights=lights)

    shot.put = stage
    optics(shot,RETURN)
    values = {}
    for k in (*TESTS,374,RAIL,EXIT, *range(ENTRY,EXIT+1), *reversed(TESTS),RAIL,377,EXIT):
        row = shot.put(k)
        result = row['camera']
        focus = row['focus8']
        record = dict(focus_m=result['focus_m'], fstop=result['fstop'], lens=result['lens_mm'],
                      print_weight=focus['pool']['weight'], coc_px=focus['coc_px'])
        if k in values:
            assert values[k]==record
        values[k] = record
    assert len(values)==EXIT-ENTRY+1
    write(OUT/'bench.json',values)


if __name__=='__main__':
    shot = small_room(bpy.context.scene)
    bench(shot)
    print('VERIFIED リハーサル',flush=True)
