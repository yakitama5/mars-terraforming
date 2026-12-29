"""点火の前から動いている流体と、着火で初めて放射を始める混合気を分ける。"""
from materials import Shader
from ascent import smooth
from ignition26.countdown import SHIFT,IGNITION,thrust

def build(shot):
    mat=shot.burn.water.field.data.materials[0]
    tree=mat.node_tree
    s=Shader(tree)
    volume=next(n for n in tree.nodes if n.bl_idname=='ShaderNodeVolumePrincipled')
    socket=volume.inputs['Emission Strength']
    old=socket.links[0].from_socket
    value=s.value('Ignition clock for quench',0.)
    # 排炎路からは既存の切れ目で水蒸気だけが上がる。奥の高温成分は着火後に出す。
    s.set(volume,Emission_Strength=s.mul(old,value))
    shot.quench_gate=value

def update(shot,f):
    a=f-SHIFT
    burn=shot.burn
    h=smooth(a,IGNITION+4,IGNITION+41)
    head=smooth(a,IGNITION,IGNITION+11)
    tail=smooth(a,IGNITION+12,IGNITION+50)
    energy=(.29*h+.71*thrust(a))*tail
    shot.quench_gate.default_value=energy
    # 上の外壁を照らす間接光は高さで増え始める。補助灯にも着火の順を適用。
    for o in [shot.indirect,*shot.crossfeed]:
        o.data.energy*=head
    for gain,warm in shot.finish:
        warm.default_value=smooth(a,IGNITION,201)
    # 機体から離れた火球に見える大きな点光源の正反射を切り、濡れた地面は実際の噴射を映す。
    for o in [*burn.fires,burn.trench]:
        o.visible_glossy=False
        o.data.specular_factor=0.
    if a<=IGNITION:
        assert energy==0. and max(o.data.energy for o in [*burn.fires,*burn.kickers,burn.trench,*shot.lip])<.00001
    return dict(condensation=burn.water.gain.default_value,thermal=energy,light=shot.indirect.data.energy)
