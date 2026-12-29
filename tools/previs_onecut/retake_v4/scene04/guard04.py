"""同時刻の夜空・波・粒状性と紙からの光路転換、相似拡大の実接線。"""
from frame04 import *
from transfer03 import array_hash,matrix
def bay(shot,folder):
    rows=[]
    before=read(PREVIOUS/'qa/shift.json')['environment']
    for expected in before:
        t=expected['f']
        shot.put(t)
        sc=shot.sc
        sea=shot.water
        air=shot.sky
        # 負のガード期間は同じ海のみ。G1417から窓の手前に室内を置く。
        p,v,foam,jac=sea.wave.solve(previous.swell.seconds(420+t))
        keys={k:array_hash(x)for k,x in zip(('position','velocity','foam','jacobian'),(p,v,foam,jac))}
        assert keys==expected['grid']
        obj=sea.obj.evaluated_get(shot.office.depsgraph)
        q=np.empty(len(obj.data.vertices)*3,'f')
        obj.data.vertices.foreach_get('co',q)
        assert np.array_equal(q[:3*sea.limit].reshape(p.shape),p)
        assert matrix(sea.obj)==expected['world']
        a=float(np.max(np.abs(np.subtract(matrix(air.orb),expected['orb']))))
        light=float(np.max(np.abs(np.subtract(matrix(air.lamp),expected['light']['matrix']))))
        cloud=[float(np.max(np.abs(np.subtract(matrix(o),r['matrix'])))) for (o,_),r in zip(air.banks,expected['banks'])]
        assert a<.0001 and light<.00001 and max(cloud)<.001
        assert air.lamp.data.energy==expected['light']['energy']
        image=next(n.image for n in sc.compositing_node_group.nodes if n.bl_idname=='CompositorNodeImage'and n.image.name.startswith('Lens response'))
        rgba=np.empty(len(image.pixels),'f')
        image.pixels.foreach_get(rgba)
        h=array_hash(rgba)
        assert h==expected['optics']['rgba_sha256']
        rows.append(dict(frame=t,global_frame=G0+t,grid=keys,moon_error=a,cloud_error=cloud,lamp_error=light,grain=h))
    dump(folder/'bay.json',dict(previous=sha(PREVIOUS/'qa/shift.json'),guard=rows))
    print('VERIFIED BAY',len(rows),max(max(r['cloud_error'])for r in rows),flush=True)
def scale_slope(shot):
    channels={}
    for fc in curves(shot.cape.root.animation_data.action):
        if fc.data_path!='scale':continue
        p,a,b,c,q=c1.local(fc,N,.125)
        dy=c1.slope(b.handle_left,b.co,30)
        assert dy==c1.slope(b.co,b.handle_right,30)
        channels[fc.array_index]=dict(value=b.co.y,left=dy,right=dy,keys=[c1.record(k)for k in [p,a,b,c,q]])
    assert len(channels)==3
    return channels
def launch_guard(shot,folder):
    c=shot.cape
    names={o.name:o for o in [c.hero,*c.stages,*c.panels,*c.ports,*[o for o in c.coast.objects if o.name.startswith(('Swing arm ','Clamp hinge','floodlight ','Pad_Sun_','pad_shoe ','S04_Red_LUT_Tower'))]]}
    guard=[]
    for i in range(620*8,652*8+1):
        f=i/8
        if not i%8:shot.put(int(f))
        sc=shot.sc
        sample=frame(sc,f)
        dg=shot.dawn.depsgraph
        pad=c.root.evaluated_get(dg)
        view=shot.cam.evaluated_get(dg)
        scale=pad.scale.x
        assert abs(scale-pr.scale(f))<1.e-7
        current=pad.matrix_world.inverted()@view.matrix_world
        data={k:dict(local=[list(r)for r in o.evaluated_get(dg).matrix_basis],
                    hide_render=bool(o.hide_render),parent=o.parent.name if o.parent else None)for k,o in names.items()}
        guard.append(dict(frame=f,S5_f=f-N,G=G0+f,source_gfx_clock=f-N+97,
               pad_to_world=matrix(pad),camera_world=sample['camera_world'],pad_position=list(current.translation),
               scale=scale,formula_scale=pr.scale(f),parts=data))
    dump(folder/'launch_guard.json',dict(origin=list(FOOT),rotation=list(ORBIT),rows=guard,scale=scale_slope(shot)))
    print('VERIFIED EXPANSION',len(guard),guard[128]['pad_position'],len(names),flush=True)
