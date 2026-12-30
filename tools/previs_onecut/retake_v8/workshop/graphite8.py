"""製図線を光に透かした時の黒鉛と紙の応答。線の長さ・幅・筆圧は従来どおり。"""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import HERE, BASE, OUT, ASSETS, RETURN, load, write, sha
from lining8 import LINING
from blocking8 import lamp_plan

MARK = 'Mark01'
START_PEN, END_PEN = 270,366
PICKS = (337,291,309,318,326,350)


def plan(f):
    # 小さな卓上灯へ寄せた時の反射補正。筆記時の値は一定、灯りを元の配置へ
    # 戻すときに元の反射特性を引き継ぐ。繊維の位相・筆圧・形状は動かさない。
    assert START_PEN<=f<=END_PEN
    _,weight = lamp_plan(f,RETURN)
    return dict(weight=weight,low=.76+.182*weight,high=.945+.048*weight,
                return_ratio=1.-.514*weight)


def material(shot):
    from materials import Shader
    paper = shot.sc.objects['WS_Blueprint_Sheet'].active_material
    tree = paper.node_tree
    s = Shader(tree)
    p, = [n for n in tree.nodes if n.type=='BSDF_PRINCIPLED']
    deposit, = [n for n in tree.nodes if n.label=='Graphite deposit']
    density, = [n for n in tree.nodes if n.label=='Pressure density']
    mask = deposit.inputs[1].links[0].from_node
    coverage = mask.inputs[0].links[0].from_node
    edge = mask.inputs[1].links[0].from_node
    for n in (mask,coverage,deposit):
        assert n.type=='MATH' and n.operation=='MULTIPLY'
    assert coverage.inputs[1].links[0].from_node==density
    fibre = coverage.inputs[0].links[0].from_node
    assert fibre.type==edge.type=='MAP_RANGE'
    assert abs(edge.inputs[1].default_value-.000392)<1.e-8
    assert abs(edge.inputs[2].default_value-.000658)<1.e-8
    assert abs(fibre.inputs[3].default_value-.76)<1.e-6
    assert abs(fibre.inputs[4].default_value-.945)<1.e-6
    assert not fibre.inputs[3].is_linked and not fibre.inputs[4].is_linked
    mix, = [link.to_node for link in deposit.outputs[0].links if link.to_node.type=='MIX_RGB']
    graphite = mix.inputs[2].links[0].from_socket
    assert graphite.node.type=='VECT_MATH' and graphite.node.operation=='MULTIPLY'
    assert mix.inputs[1].links[0].from_socket==graphite.node.inputs[0].links[0].from_socket
    assert not p.inputs['Roughness'].is_linked and not p.inputs['Specular IOR Level'].is_linked
    rough = p.inputs['Roughness'].default_value
    spec = p.inputs['Specular IOR Level'].default_value
    # 黒鉛が紙の凹みに入った部分は紙の白い返りが減る。黒鉛の薄い照りだけを
    # 残す。既存の印刷や文字に使う色と、定規・手の遮蔽は変更しない。
    ratio = s.value('Graphite reflectance',1.)
    weight = s.value('Graphite grazing light',0.)
    s.out(mix,2,s.scale(graphite,ratio))
    here = s.mul(deposit.outputs[0],weight)
    s.set(p,Roughness=s.add(rough,s.mul(.521-rough,here)),
          Specular_IOR_Level=s.add(spec,s.mul(.105-spec,here)))
    assert all(link.is_valid for link in tree.links)
    tree.update_tag()

    def update(f):
        values = plan(f)
        weight.default_value = values['weight']
        ratio.default_value = values['return_ratio']
        fibre.inputs[3].default_value = values['low']
        fibre.inputs[4].default_value = values['high']
        tree.update_tag()
        return values
    return update


def expose():
    import relay8
    import lining8
    prior,hem = relay8.optics,lining8.LINING

    def install(shot,name):
        assert name==MARK
        deposit = material(shot)
        prior(shot,name)
        light = shot.put

        def frame(k, group='frames'):
            row = light(k,group)
            row['graphite8'] = deposit(k)
            assert row['focus8']['pool']['weight']==row['graphite8']['weight']
            shot.office.update()
            return row
        shot.put = frame

    try:
        relay8.optics = install
        lining8.LINING = MARK
        lining8.expose()
    finally:
        relay8.optics,lining8.LINING = prior,hem


def launch(take,spec):
    from run import frames
    requested = tuple(frames(spec))
    assert take==MARK and len(set(requested))==len(requested)
    assert START_PEN<=min(requested)<=max(requested)<=END_PEN
    path = OUT/take/'settings8.json'
    recipe = load(OUT/LINING/'settings8.json')
    for key,digest in recipe.items():
        assert sha(BASE/key)==digest
    for p in (HERE/'graphite8.py',BASE/'retake_v6/scene04/motion10Ink.py',
              BASE/'retake_v6/scene04/motion10Pressure.py'):
        recipe[str(p.relative_to(BASE))] = sha(p)
    if path.is_file():
        assert load(path)==recipe
    else:
        write(path,recipe)
    sys.path.insert(0,str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('graphite8',source,OUT/take,['7','frames:'+spec])


if __name__=='__main__':
    assert os.environ.get('MARS_SERIAL_LOCK')==str(ASSETS/'v6_retake_assets/cycles.lock')
    if '--' in sys.argv:
        assert Path(sys.argv[sys.argv.index('--')+1])==OUT/MARK
        expose()
    else:
        launch(*sys.argv[1:])
