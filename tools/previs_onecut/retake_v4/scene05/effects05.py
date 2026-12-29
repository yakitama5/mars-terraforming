"""旧物理時計と実シャッターの併用。射場の光と煙の光を分け、再開時の順序を固定。"""
from smoke05 import *
import plume,spray,skirt

def offset_new(actions):
    records={}
    for act in sorted(actions,key=lambda a:a.name):
        rec=[]
        for fc in curves(act):
            for p in fc.keyframe_points:
                x,a,b=p.co.x,p.handle_left.x,p.handle_right.x
                p.co.x=x-97
                p.handle_left.x=a-97
                p.handle_right.x=b-97
                assert p.interpolation=='LINEAR'
            fc.update()
            rec.append([fc.data_path,fc.array_index,len(fc.keyframe_points),fc.keyframe_points[0].co.x,fc.keyframe_points[-1].co.x])
        records[act.name]=rec
        act.update_tag()
    return records

def mount(shot,folder):
    sc,c=shot.sc,shot.cape
    sc.cycles.use_light_tree=True
    link.set_time(shot,47)
    known=set(bpy.data.actions)
    old=set(sc.objects)
    shot.burn=plume.Ignition(sc,c)
    moved=offset_new(set(bpy.data.actions)-known)
    shot.deluge=spray.Firemain(sc,c.root)
    shot.detail=skirt.Hardware(c)
    # 旧形状補間の終端はn95。現在は半殻が閉じるまで元のアセットを使う。
    for panel in c.panels[:2]:
        keys=panel.data.shape_keys
        keys.animation_data_clear()
        tip=keys.key_blocks['Machined shroud']
        for j in range(24,49):
            tip.value=curve(j,25,22)
            tip.keyframe_insert('value',frame=j)
        linear(keys)
    shot.additional=[o for o in sc.objects if o not in old]
    shot.radius={o:o.data.shadow_soft_size for o in shot.additional if o.type=='LIGHT'}
    shot.eclipse=Eclipse(shot)
    shot.ash=shot.eclipse.ash
    shot.dawn.update()
    lamps=[o.name for o in shot.dawn.objects if o.type=='LIGHT']
    assert len(set(lamps))==len(lamps) and len([o for o in shot.dawn.objects if o.type=='LIGHT'and o.data.type=='SUN'])==3,lamps
    config=dict(lamps=lamps,added=[o.name for o in shot.additional],emission=shot.eclipse.orders,
        fire=moved,root=shot.ash.state(),objects=[o.name for o in shot.ash.root.children_recursive],water=spray.OUTLETS.tolist(),
        port=liftoff.PORTS,source=shot.input)
    shot.order_launch=seal(folder/'launch_order.json',config)
    shot.sc.cycles.texture_limit_render='8192'
    print('STEP VFX',len(moved),len(lamps),len(shot.additional),flush=True)
def controls(shot,group,f):
    n=f+97
    cy=shot.sc.cycles
    cy.use_light_tree=True
    cy.sample_clamp_direct=13.
    cy.sample_clamp_indirect=6.
    cy.diffuse_bounces=2
    cy.volume_bounces=8
    cy.volume_biased=True
    cy.volume_step_rate=.35
    cy.volume_max_steps=88
    cy.max_bounces=10
    cy.glossy_bounces=3
    cy.transmission_bounces=4
    cy.transparent_max_bounces=8
    cy.samples=14 if shot.preview else 32
    cy.adaptive_min_samples=6 if shot.preview else 8
    cy.adaptive_threshold=.055 if shot.preview else .031
    cy.use_adaptive_sampling=True
    if group.startswith('macro'):
        cy.samples=24
    if shot.mode=='transfer':
        cy.use_adaptive_sampling=False
        cy.sample_clamp_direct=0.
def site(shot,group,f):
    n=f+97
    gain=curve(f,16,32)
    for o in shot.additional:
        if o.hide_render!=o.hide_viewport:o.hide_render=o.hide_viewport
    s=pr.scale(636+f)
    burn=shot.burn
    state=burn.update(n)
    for lamp,radius in shot.radius.items():
        lamp.data.energy*=s*s*gain
        lamp.data.shadow_soft_size=radius*s
    burn.cells.shaders['purge'][1].default_value*=gain
    state.update(pressure=float(spray.wet(n)),particles=shot.deluge.update(n),detail=shot.detail.update(n),start=gain)
    if f<48:
        k=curve(f,26,22)
        for b in shot.detail.taper:b.width*=k
        for pinch,melt in shot.detail.skins:pinch.default_value*=k
        shot.detail.proximity.default_value*=curve(f,16,31)
    if f<30:
        for o in shot.detail.detail:o.hide_render=o.hide_viewport=True
        state['detail']=0
    # 本線では地平と機体を最後まで維持。幕の裏を外す対照のみ別途指定する。
    mask=group in ('masked','front','sparks','noveil')or shot.mode=='transfer'
    state['day']=shot.eclipse.dusk(n,mask)
    if mask:
        for o in shot.additional:o.hide_render=True
    if group=='dry':
        d=shot.deluge
        for o in [d.sheet.obj,d.fan.obj,d.cloud.object,d.frag.object,d.splash.object,burn.water.field]:o.hide_render=True
    return state
def update(shot,group,f):
    n=f+97
    sc=shot.sc
    controls(shot,group,f)
    state=site(shot,group,f)
    sc.frame_set(f)
    shot.dawn.update()
    state['front']=shot.eclipse.front(f)
    state['film']=film(shot,f,group=='clean')
    if group=='sparks':
        for o in [shot.ash.sheet,*shot.ash.coal.layers,shot.ash.coal.far]:o.hide_render=True
    if group=='noveil':
        for o in shot.eclipse.upper:o.hide_render=True
    shot.dawn.update()
    if f>=47 and f<=49:state['attachment']=shot.cape.verify_latched(shot.dawn.depsgraph)
    if f>=31:state['joint_mm']=shot.cape.gaps(shot.dawn.depsgraph)['maximum_gap_mm']
    assert abs(shot.cape.hero.matrix_basis.translation.z-liftoff.altitude(n))<.0001
    state['height']=shot.cape.hero.matrix_basis.translation.z
    state['surface_count']=sum(not o.hide_render for o in shot.cape.surface)
    state['flow']={o.name:array_hash(np.array(o.matrix_world))for o in shot.eclipse.upper if not o.hide_render}
    assert shot.exposure.goal.links[0].from_node.bl_idname=='ShaderNodeMix'
    return state
