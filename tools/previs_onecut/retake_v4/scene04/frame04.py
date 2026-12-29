"""工房と海岸を同じ光学系に載せる。波、雲、外板には固有の物理時刻を渡す。"""
from rail04 import *
import erection,designer_bank
from designer_source import BODY,RIG,GROUP
import desk_check
from flight import curve
def resolve_textures():
    # 原板で相対パスだった4枚を、支給FBXに対応する照合済みの絶対パスへ戻す。
    expected=read(HAND/'original.json')['original']['source']
    found={}
    for path,digest in expected.items():
        file=BASE/path
        assert sha(file)==digest
        if file.suffix.lower()!='.jpg':continue
        img,=[o for o in bpy.data.images if Path(o.filepath).name==file.name]
        img.filepath=str(file)
        img.reload()
        size=list(img.size)
        assert min(size)>=4096,(file,size)
        found[path]=dict(sha256=digest,size=size,space=img.colorspace_settings.name)
    assert len(found)==4
    return found

def refine_scale(root):
    # 相似倍率はカメラと同じ刻みで評価。K636の両側を解析勾配の同符号量子化で接続。
    u=(N-634)/47
    ds=-math.log(pr.MODEL)*pr.scale(N)*(30*u*u*(1-u)**2/47)
    for fc in curves(root.animation_data.action):
        if fc.data_path!='scale':continue
        pts=fc.keyframe_points
        pts.clear()
        arr=np.asarray([[i/8,pr.scale(i/8)]for i in range(509*8,692*8+1)],'f')
        pts.add(len(arr))
        pts.foreach_set('co',arr.ravel())
        for k in pts:k.interpolation='LINEAR'
        fc.update()
        p,a,b,c,q=c1.local(fc,N,.125)
        a.interpolation=b.interpolation='BEZIER'
        a.handle_right_type=b.handle_left_type=b.handle_right_type=c.handle_left_type='FREE'
        for end,near,side in [(a,p,'handle_right'),(c,q,'handle_left')]:
            dx,dy=end.co.x-near.co.x,end.co.y-near.co.y
            z=.5 if float(np.float32(end.co.y+.5*dy))-end.co.y==.5*dy else 1.
            setattr(end,side,(end.co.x+dx*z,end.co.y+dy*z))
        step=float(np.spacing(np.float32(b.co.y+ds/16)))
        delta=round(ds/16/step)*step
        b.handle_left=(N-1/16,b.co.y-delta)
        b.handle_right=(N+1/16,b.co.y+delta)
        fc.update()
        assert c1.slope(b.handle_left,b.co,30)==c1.slope(b.co,b.handle_right,30)
    root.animation_data.action.update_tag()
def evidence(shot):
    sc=shot.sc
    rd=sc.render
    cy=sc.cycles
    proof=read(HAND/'animated.json')
    assert sha(HAND/'original.blend')==proof['source']
    for p,v in proof['files'].items():assert sha(BASE/p)==v,p
    for p,v in proof['inputs'].items():assert sha(HAND/p)==v,p
    base=read(STAGE/'room.json')
    assert sha(STAGE/'room.blend')==base['room'] and sha(ORIG)==base['source']
    assert sha(room.BANK)==read(HAND/'complete_spec.json')['mesh_source']
    inputs=[HAND/'original.json',HAND/'animated.json',HAND/'complete_spec.json',HAND/'complete.jsonl',room.BANK,
            STAGE/'room.json',STAGE/'room.blend',SURVEY/'trace.json',SURVEY/'controls.json',SURVEY/'track.json',
            PREVIOUS/'settings.json',PREVIOUS/'handoff.json',TRACK,HANDLES,*shot.cape.inputs]
    names=(*coastal.FILES,*designer_bank.FILES,'portrait.py','detail04.py','erection.py')
    sources=[LOCAL/f'{key}.py'for key in ('launch04','basis04','stage04','check04','rail04','frame04','still04','survey04','stage_test04','guard04')]
    sources+=[BASE/'v3'/p for p in names]
    sources+=[LOCAL.parent/'scene03/transfer03.py']
    inputs.extend([BASE/key for key in shot.textures])
    sources.extend([LOCAL.parent/'camera_c1.py',LOCAL.parent/'camera_trace.py',LOCAL.parent/'scene03/bridge03.py'])
    row=dict(blender=bpy.app.version_string,resolution=[rd.resolution_x,rd.resolution_y],pixel=[rd.pixel_aspect_x,rd.pixel_aspect_y],
           fps=rd.fps,shutter=rd.motion_blur_shutter,center=rd.motion_blur_position,view=sc.view_settings.view_transform,
           look=sc.view_settings.look,device=cy.device,denoise=cy.denoiser,oidn_gpu=cy.denoising_use_gpu,
           light_tree=cy.use_light_tree,persistent=rd.use_persistent_data,seed=cy.seed,preview=shot.preview,
           scripts={str(x.relative_to(BASE)):sha(x)for x in sorted(set(sources))},inputs={str(x.relative_to(BASE)):sha(x)for x in inputs},
           source=sha(Path(bpy.data.filepath)),count=N,global_start=G0,stage_start=0,patch=shot.patch['sha256'],
           atmosphere=shot.bridge.config,maps=shot.textures,hair=shot.study.hair.name,armature=RIG,tool=designer_bank.PENCIL)
    path=shot.folder/'settings.json'
    if path.exists():assert read(path)==row
    else:dump(path,row)
    return sha(path)
def mesh_probe(shot,f):
    path=HAND/'mesh'/('%07d.npz'%round(32*f))
    if not path.exists():return None
    shot.office.update()
    dg=shot.office.depsgraph
    sc=shot.sc
    def tool(name):return next(o for o in sc.objects[name].children_recursive if o.type=='MESH')
    source=np.load(path)
    diff={}
    for k,ob in [('xyz',sc.objects[BODY]),('pen',tool(room.PENCIL)),('rule',tool(room.RULER))]:
        obj=ob.evaluated_get(dg)
        xyz=desk_check.coords(obj.data,obj.matrix_world)
        pts=(xyz-np.array(LOCATION))@np.asarray(ROTATION.to_matrix())
        diff[k]=float(1000*np.max(np.linalg.norm(pts-source[k],axis=1)))
        if diff[k]>.001:raise ValueError((f,k,diff[k]))
    return diff

class Shot:
    def __init__(self,sc,folder):
        self.sc=sc
        self.folder=folder
        self.details=False
        self.bridge,self.patch,outgoing=receive(sc,folder)
        self.preview=self.bridge.preview
        assert self.patch['sha256']==read(SURVEY/'controls.json')['sha256']
        assert outgoing==read(SURVEY/'track.json')
        self.reference={v['frame']:v for v in read(SURVEY/'trace.json')['rows']}
        self.cam=sc.camera
        self.sky=self.bridge.sky
        self.water=self.bridge.water
        self.office=sc.view_layers[0]
        self.night=room.group(sc,'Moonlit bay',[self.water.obj,self.sky.orb,self.sky.lamp,*(o for o,_ in self.sky.banks)])
        self.study=mount_room(sc)
        # 支持検査と同じ順で単精度化。角軸の直接変換とEuler経由の差が制御骨に累積するため。
        from mathutils import Euler
        self.study.room.rotation_quaternion=Euler((0.,0.,math.radians(63.)),'XYZ').to_quaternion()
        self.textures=resolve_textures()
        self.eyes=detail04.Eyes(sc)
        self.cape=coastal.Cape(sc)
        self.build=erection.Erection(self.cape)
        refine_scale(self.cape.root)
        self.dawn=sc.view_layers.new('Cape')
        self.dawn.world_override=self.cape.sky
        self.exposure=erection.Exposure(sc,self.office,self.dawn)
        self.sea_settings=(sc.cycles.diffuse_bounces,sc.cycles.max_bounces,sc.cycles.texture_limit_render,sc.render.use_simplify)
        for layer in (self.office,self.dawn):
            for col in (self.bridge.land,self.night,*self.study.collections,*self.build.collections):
                room.available(layer,col,False)
        self.config=evidence(self)
        print('VERIFIED SET',self.config,self.sea_settings,flush=True)
    def put(self,n,group='frames'):
        sc=self.sc
        sc.camera=self.cam
        self.details=group in ('hands','thumb','side','jaw','point','lamp','wide','palms','eye','rear')
        self.office.use=n<room.DAY_CUT
        self.dawn.use=n>574
        layer=self.office if self.office.use else self.dawn
        if bpy.context.window.view_layer!=layer:bpy.context.window.view_layer=layer
        self.exposure.change(n)
        launch=self.build.update(self.office,self.dawn,n)
        channel=self.cape.channel.update(n)if n>574 else None
        # 窓はF8で通過。室内物を画外のうちに一緒に配置し、夜の灯を滑らかに点灯。
        interior=n>=1
        if group=='bare':interior=False
        if group=='furnished':interior=True
        k=max(n,36)if interior else 0
        study=self.study.update(self.office,k)
        toggles={'with_actor':(1,True),'no_actor':(1,False),'with_tools':(2,True),'no_tools':(2,False),
                 'with_props':(3,True),'no_props':(3,False)}
        if group in toggles:
            i,state=toggles[group]
            room.available(self.office,self.study.collections[i],state)
            study=list(study);study[i]=state
        intensity=curve(n,0.,12.)
        if group=='furnished':intensity=1.
        for o,_ in self.study.lamps.values():o.data.energy*=intensity
        weather=self.sky.update(300+n,'frames')
        open_sea=n<294
        if group=='bay':open_sea=True
        if group=='no_bay':open_sea=False
        room.available(self.office,self.night,open_sea)
        wave=self.water.update(n+420,n,open_sea)
        self.bridge.grain(G0+int(n))
        cy,rd=sc.cycles,sc.render
        if interior:
            cy.diffuse_bounces=2;cy.max_bounces=7
            cy.texture_limit_render='8192'
            rd.use_simplify=False
        else:
            cy.diffuse_bounces,cy.max_bounces,cy.texture_limit_render,rd.use_simplify=self.sea_settings
        cy.samples=16 if self.preview else 32
        cy.adaptive_min_samples=6 if self.preview else 8
        cy.adaptive_threshold=.055 if self.preview else .031
        pose=frame(sc,n)
        target=self.reference[n]
        for k in ('camera_world','lens_mm','focus_m','fstop','exposure_ev','shutter_frames','shutter_position','global_time_s'):
            assert pose[k]==target[k],(n,k,pose[k],target[k])
        assert np.max(np.abs(np.subtract(pose['projection'],target['projection'])))<2.e-5
        probes=mesh_probe(self,n)if study[1] and study[2] else None
        if n>=620:
            layer.update()
            dg=layer.depsgraph
            channel['horizon']=self.cape.channel.skyline(self.cape.root.evaluated_get(dg),self.cam.evaluated_get(dg))
        if open_sea:
            weather.update(center=list(self.sky.orb.matrix_world.translation),radius=self.sky.orb.scale.x,
                   matrices=[[list(r)for r in o.matrix_world]for o,_ in self.sky.banks])
        lights={o.name:o.data.energy for o in layer.objects if o.type=='LIGHT'and not o.hide_render}
        if study[0]:assert set(self.study.lamps).issubset(lights),lights
        return dict(frame=n,global_frame=G0+n,variant=group,camera=pose,room=study,sky=weather,sea=wave,
            launch=launch,channel=channel,framing=self.eyes.marks(self,n)if study[1] else None,mesh_error_mm=probes,
            lights=lights,grain=G0+int(n),samples=cy.samples,min_samples=cy.adaptive_min_samples,
            threshold=cy.adaptive_threshold,light_tree=cy.use_light_tree,persistent=rd.use_persistent_data,
            oidn_gpu=cy.denoising_use_gpu,device=cy.device,denoiser=cy.denoiser,texture_limit=cy.texture_limit_render,
            bounces=[cy.diffuse_bounces,cy.max_bounces],clamp=[cy.sample_clamp_direct,cy.sample_clamp_indirect],
            volume_rate=cy.volume_step_rate,volume_steps=cy.volume_max_steps,settings=self.config)
