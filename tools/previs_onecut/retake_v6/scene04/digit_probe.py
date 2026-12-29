"""右中指に限った照明の切り分け。同じF307で影と拡散、法線を別々に見比べる。"""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import studio as u
from materials import Shader

def run(folder,tests):
    import ready07,ready09,motion10Ready,motion11Ready,motion12Ready
    for mod in (ready07,ready09,motion10Ready,motion11Ready,motion12Ready):mod.await_input()
    shot=u.fixed04.Fixed(u.bpy.context.scene,folder)
    # 対照実験では改修前の円盤位置に必ず戻す。撮影本体には適用しない。
    import lighting
    original=lighting.night
    def baseline(shot,folder):
        original(shot,folder)
        shot.study.lamps['Ivory bounce'][0].location=(.03,.47,.842)
    lighting.night=baseline
    try:u.shoot(shot,folder,7,'lift:307')
    finally:lighting.night=original
    sc=shot.sc
    actor=sc.objects[u.BODY]
    mat=actor.active_material
    s=Shader(mat.node_tree)
    mixed=next(n for n in s.tree.nodes if n.label=='NB midshaft light')
    skin=next(n for n in s.tree.nodes if n.label=='NB middle dermis')
    remain=mixed.inputs[2]
    micro=skin.inputs['Normal'].links[0].from_socket
    dermis=skin.inputs['Base Color'].links[0].from_socket
    n=s.node('NewGeometry').outputs['Normal']
    diffuse=s.node('BsdfDiffuse')
    s.set(diffuse,Color=(.421,.14,.084),Roughness=.56,Normal=n)
    color=s.node('BsdfDiffuse')
    s.set(color,Color=dermis,Roughness=.56,Normal=micro)
    position=s.node('NewGeometry').outputs['Position']
    normal=s.node('Emission',s.plus((.5,.5,.5),s.scale(n,.42)))
    plain=s.node('Emission',dermis)
    active=actor.cycles
    offset=active.shadow_terminator_geometry_offset
    shading=active.shadow_terminator_offset
    old=actor.visible_shadow
    dl=sc.render
    assert sc.frame_current==307 and dl.use_motion_blur
    meta=u.read(folder/'lift/0307.json')
    ivory=shot.study.lamps['Ivory bounce'][0]
    base=ivory.location.copy()
    rotation=ivory.rotation_euler.copy()
    watts=ivory.data.energy
    for code in ['noIvory','west','raised','wideRoom','raisedFill',*tests.split(',')]:
        start=time.monotonic()
        print('BEGIN_FRAME',code,307,flush=True)
        active.shadow_terminator_geometry_offset=.85 if code in ('wide','offset') else offset
        active.shadow_terminator_offset=.16 if code=='offset'else shading
        actor.visible_shadow=False if code=='unshadowed'else old
        ivory.location=base.copy()
        ivory.rotation_euler=rotation.copy()
        ivory.data.energy=0. if code=='noIvory' else watts
        if code=='west':ivory.location.x-=.120
        if code=='wideRoom':ivory.location=u.Vector((-.36,.47,1.047))
        if code in ('raised','raisedFill'):ivory.location=u.Vector((-.27,.47,1.047))
        if code=='raisedFill':ivory.data.energy=1.48*watts
        ivory.update_tag()
        target={'noIvory':skin,'west':skin,'raised':skin,'raisedFill':skin,'wideRoom':skin,
                'flat':diffuse,'matte':color,'unshadowed':diffuse,'wide':diffuse,
                'offset':diffuse,'normal':normal,'albedo':plain}[code]
        s.tree.links.new(target.outputs[0],remain)
        mat.node_tree.update_tag()
        actor.update_tag()
        shot.office.update()
        dest=folder/code/'0307.png'
        dest.parent.mkdir(exist_ok=True)
        dl.filepath=str(dest)
        assert 'FINISHED' in u.bpy.ops.render.render(write_still=True)
        record=dict(meta,group=code,test=code,visible_shadow=actor.visible_shadow,
             ivory=dict(loc=list(ivory.location),rot=list(ivory.rotation_euler),W=ivory.data.energy),
             offset=active.shadow_terminator_geometry_offset,shading=active.shadow_terminator_offset,
             script=u.sha(Path(__file__)),sha256=u.sha(dest),seconds=time.monotonic()-start)
        u.dump(dest.with_suffix('.json'),record)
        print('SHOT',code,307,round(record['seconds'],3),flush=True)

if __name__=='__main__':
    i=sys.argv.index('--')
    run(Path(sys.argv[i+1]),sys.argv[i+2])
