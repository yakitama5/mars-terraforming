"""星空の撮影経路、時刻と原画上の変化を調べる。Blenderでは画像を生成しない。"""
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
V4 = BASE/'assets/v4_retake_assets'
V5 = BASE/'assets/v5_retake_assets/scene01'
OUT = V5/'star_probe'


def save(path, data):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/path).write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))


def value(x):
    if isinstance(x, (int, float, str, bool)) or x is None:
        return x
    try:
        return list(x)
    except TypeError:
        return str(x)


def attrs(x, props):
    return {k: value(getattr(x, k)) for k in props.split() if hasattr(x, k)}


def node_record(n):
    about = attrs(n,'type label operation interpolation projection extension blend_type mute')
    about['inputs'] = [(i.name, [(e.from_node.name,e.from_socket.name) for e in i.links]
                        if i.is_linked else value(getattr(i, 'default_value', None))) for i in n.inputs]
    if n.type == 'VALUE':
        about['value'] = n.outputs[0].default_value
    if getattr(n, 'image', None):
        about['image'] = attrs(n.image, 'name size filepath source alpha_mode')
        about['space'] = n.image.colorspace_settings.name
    return about


def world():
    sys.path.insert(0, str(HERE))
    import bridge
    import dual_rail
    sc,ship,cfg = bridge.setup()
    cam = sc.camera
    s,T = bridge.s,bridge.T
    cameras=[bridge.read(V5/name/'inputs.json') for name in ('start01','return01')]
    plan=dual_rail.construct(cameras,bridge.read(V4/'scene01/final01/handoff.json')['analytic'])
    dual_rail.replace(cam,T,plan)
    if s == 2:
        # 不要な地上のメッシュ・体積をプレビューからだけ外す。
        for ob in sc.objects:
            if ob.type in ('MESH','VOLUME','CURVE') and ob.name not in ('Mars','title'):
                ob.hide_viewport = True
    bridge.legacy.look.optics(sc)
    sc.frame_set(T)
    tree = sc.world.node_tree
    record = dict(
        source=cfg['source'], sky=cfg['sky'], world=sc.world.name,
        world_settings=attrs(sc.world.cycles,'sampling_method sample_map_resolution max_bounces'),
        world_nodes={n.name:node_record(n) for n in tree.nodes},
        render=attrs(sc.render,'resolution_x resolution_y pixel_aspect_x pixel_aspect_y filter_size use_simplify simplify_subdivision use_motion_blur motion_blur_shutter use_persistent_data film_transparent dither_intensity'),
        cycles=attrs(sc.cycles,'samples seed use_animated_seed scramble_distance sampling_pattern pixel_filter_type filter_width use_adaptive_sampling adaptive_threshold adaptive_min_samples max_bounces transparent_max_bounces use_light_tree denoiser denoising_use_gpu denoising_input_passes denoising_prefilter denoising_quality use_denoising sample_clamp_direct sample_clamp_indirect texture_limit texture_limit_render use_auto_scrambling_distance'),
        compositor={n.name:node_record(n) for n in sc.compositing_node_group.nodes},
        optics=attrs(cam.data,'lens clip_start clip_end sensor_width sensor_fit shift_x shift_y'),
        dof=attrs(cam.data.dof,'use_dof focus_distance aperture_fstop aperture_blades aperture_ratio'),
        view=attrs(sc.view_settings,'view_transform look exposure gamma'),
        lights={o.name:dict(**attrs(o.data,'type energy angle color'),visible=not o.hide_render) for o in sc.objects if o.type=='LIGHT'},
        values={},curves={})
    if tree.animation_data:
        ad=tree.animation_data
        for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
            record['curves'][fc.data_path+str(fc.array_index)]=[list(k.co) for k in fc.keyframe_points]
    if s==2:
        for f in range(0,301):
            # 旧Worldの時刻を追い、カメラは各原画に付いた撮影記録を使う。
            record['values'][f]={fc.data_path:fc.evaluate(f)
                for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves}
    save(f'world{s}.json',record)
    print('VERIFIED world',s,record['cycles'],flush=True)


def raw():
    import bpy, os
    assert os.environ['MARS_SERIAL_LOCK']==str(V5.parent/'cycles.lock')
    sc=bpy.context.scene
    k=1 if Path(bpy.data.filepath).name=='scene01.blend' else 2
    record=dict(path=bpy.data.filepath, render=attrs(sc.render,'use_simplify simplify_subdivision simplify_subdivision_render'),
                cycles=attrs(sc.cycles,'texture_limit texture_limit_render'),
                allowed=[p.identifier for p in sc.cycles.bl_rna.properties['texture_limit_render'].enum_items],
                textures={x.name:list(x.size) for x in bpy.data.images if x.has_data and max(x.size)>4096})
    print('VERIFIED archive',record,flush=True)
    save(f'raw{k}.json',record)


def read(path):
    return json.loads(path.read_text())


def orientation(data):
    nodes = data['world_nodes']
    atlas = next(n for n in nodes.values() if n.get('image',{}).get('name')=='eso0932a_milky_way.jpg')
    axis = nodes[atlas['inputs'][0][1][0][0]]
    return [nodes[x[1][0][0]]['inputs'][1][1] for x in axis['inputs']]


def metrics():
    import cv2
    cv2.setNumThreads(1)
    a,b = [read(OUT/f'world{k}.json') for k in (1,2)]
    assert all(a[k]==b[k] for k in ('sky','optics','view','dof','world_settings'))
    assert orientation(a)==orientation(b) and a['lights']['Sun_Mars']==b['lights']['Sun_Mars']
    matrix = np.asarray(orientation(a))
    atlas = cv2.imread(str(BASE/'assets/cosmos/eso0932a_milky_way.jpg'),cv2.IMREAD_GRAYSCALE)
    assert atlas.shape==(3000,6000)
    textures=[cv2.resize(atlas,(x,x//2),interpolation=cv2.INTER_AREA) for x in (6000,4096,3000)]
    y,x=np.mgrid[:720,:248].astype('f')
    def collect(path,cam):
        image=cv2.imread(str(path))
        assert image.shape==(720,1280,3)
        camera=cam if isinstance(cam,dict) else read(cam)['camera']
        local=np.stack([x+.5-640,360-y-.5,np.full_like(y,-camera['lens_mm']*1280/36)],axis=2)
        v=local @ (matrix @ np.asarray(camera['camera_world'])[:3,:3]).T
        v/=np.linalg.norm(v,axis=2,keepdims=True)
        u=(.5-np.arctan2(v[:,:,1],v[:,:,0])/(2*np.pi)).astype('f')
        w=(.5-np.arcsin(v[:,:,2])/np.pi).astype('f')
        def lap(data):return cv2.Laplacian(data,cv2.CV_32F,ksize=1)
        mono=image.astype('f')@np.array([.0722,.7152,.2126],'f')
        lum=mono[:,:248]
        high=lap(lum)
        strip=high[300:480,:]
        r=dict(path=str(path.relative_to(BASE)),mean=float(lum.mean()),sd=float(lum.std()),
               lap=float(high.std()),band=float(strip.std()),peak=int((lum>80).sum()),atlas={},
               right_lap=float(lap(mono[:,-248:]).std()))
        for tex in textures:
            h,width=tex.shape
            reference=cv2.remap(tex,u*width-.5,w*h-.5,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP).astype('f')
            response=lap(reference)
            cov=((high-high.mean())*(response-response.mean())).mean()
            r['atlas'][str(width)]=dict(correlation=float(cov/(response.std()*high.std())),
                projected_sd=float(cov/response.std()))
        return r
    d={}
    def delta(m,n):
        first,second=(cv2.imread(str(BASE/d[name]['path'])).astype('f') for name in (m,n))
        diff=(first-second)@np.array([.0722,.7152,.2126],'f')
        def stats(data):
            a=np.abs(data)
            return dict(mean=float(data.mean()),mae=float(a.mean()),
                q99=float(np.percentile(a,99)),q999=float(np.percentile(a,99.9)),
                count_above_3=int((a>3).sum()),count_above_10=int((a>10).sum()))
        d[m].setdefault('compared_to',{})[n]=dict(full=stats(diff),left=stats(diff[:,:248]),
                                                    center=stats(diff[:,248:-248]),right=stats(diff[:,-248:]))
        if n.endswith('s1_360'):
            d[m]['compared_to'][n].update(title_box=stats(diff[250:340,400:880]),
                                           surface_box=stats(diff[360:540,440:840]))
    def inspect(name,path,cam=None):
        d[name]=collect(path,cam or path.with_suffix('.json'))
    s1cams={int(i['frame']):i for i in read(V4/'scene01/final01/camera.json')['rows'] if i['frame']==int(i['frame'])}
    for f in (344,350,359,360):
        p=V4/f'scene01/final01/frames/{f:04}.png'
        inspect(f'v4_s1_{f}',p,s1cams[f])
        inspect(f'v5_s1_{f}',V5/f'out03/frames/{f:04}.png')
    inspect('v4_s2_0',V4/'scene02/shared06/keys/0000.png')
    for f in [1,2,6,11,12,13,14,16,*range(20,301,5),66,83,96,133,184,191,244,261,298]:
        inspect(f'v4_s2_{f}',V4/f'scene02/final02/frames/{f:04}.png')
    delta('v4_s2_0','v4_s1_360')
    delta('v4_s2_1','v4_s1_360')
    for take in ['in01',*sys.argv[1:]]:
        assert take.isidentifier()
        for path in sorted((V5/take/'frames').glob('*.png')):
            if path.with_suffix('.json').is_file():
                f=int(path.stem)
                name=f'{take}_s2_{f}'
                inspect(name,path)
                if f in (0,1):delta(name,'v5_s1_360')
                if f<=12 and take!='in01':delta(name,f'in01_s2_{f}')
                if f>12:
                    for t in (f,f+1):
                        if f'v4_s2_{t}' not in d:inspect(f'v4_s2_{t}',V4/f'scene02/final02/frames/{t:04}.png')
                    delta(name,f'v4_s2_{f}')
                    delta(name,f'v4_s2_{f+1}')
                    delta(f'v4_s2_{f}',f'v4_s2_{f+1}')
    save('frequency.json',d)
    for name,r in d.items():
        print(name,' '.join(f'{i:.4f}' for i in [r['mean'],r['lap'],r['band'],r['peak'],
              *[q['correlation'] for q in r['atlas'].values()],r['atlas']['3000']['projected_sd']]))


if __name__=='__main__':
    if '--' not in sys.argv:metrics()
    elif 'raw' in sys.argv:raw()
    else:world()
