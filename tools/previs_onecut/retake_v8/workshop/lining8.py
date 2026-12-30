"""書斎の裏布の反射を Book01 と同じ照明で再露光する。"""
from pathlib import Path
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import HERE, BASE, OUT, ASSETS, RETURN, sha, load, write

LINING = 'Lining01'
PILOTS = (98, 101, 125, 165, 178, 219, 240, 264)
FAR, HIGH = 61., 1155.


def selected():
    rows = load(OUT/'lining/exposed.json')
    visible = {r['F'] for r in rows if r['hem']}
    assert visible==set(range(100,245))|set(range(261,269))|{309}
    return {t+d for t in visible for d in range(-2,3)}


def material(body):
    tree = body.active_material.node_tree
    glow = tree.nodes['Emission']
    add = glow.outputs[0].links[0].to_node
    select = add.outputs[0].links[0].to_node
    choose = select.inputs[0].links[0].from_socket
    assert add.type=='ADD_SHADER' and select.type=='MIX_SHADER'
    assert add==select.inputs[2].links[0].from_node
    assert choose.node.type=='NEW_GEOMETRY' and choose.name=='Backfacing'
    assert abs(glow.inputs['Strength'].default_value-.05)<1.e-6
    assert not glow.inputs['Strength'].is_linked
    return glow


def light(body):
    # 正面の肌・衣装や、首周りの裏地、拡散反射の結線には触れない。
    # 静止座標のmmを参照して、カメラが動いても裾と同じ場所に影を残す。
    from materials import Shader
    glow = material(body)
    tree = body.active_material.node_tree
    s = Shader(tree)
    rest = s.node('Attribute',attribute_name='NB rest').outputs['Vector']
    _,y,z = s.node('SeparateXYZ',rest).outputs
    below = s.range(z,HIGH,HIGH-15.)
    inside = s.range(y,FAR,FAR+16.)
    block = s.mul(inside,below)
    gain = s.add(1.,s.mul(-1.,block))
    s.set(glow,Strength=s.mul(glow.inputs['Strength'].default_value,gain))
    assert all(link.is_valid for link in tree.links)
    tree.update_tag()
    print('VERIFIED 裏布の受光',FAR,HIGH,flush=True)


def expose():
    import relay8
    before,plan = relay8.optics,relay8.lamp_plan

    def same_lamps(k,name):
        assert name==LINING
        return plan(k,RETURN)

    def install(shot,name):
        from designer_source import BODY
        assert name==LINING
        light(shot.sc.objects[BODY])
        shot.office.update()
        before(shot,name)

    previous = relay8.RETURN
    try:
        relay8.RETURN = LINING
        relay8.lamp_plan = same_lamps
        relay8.optics = install
        relay8.main()
    finally:
        relay8.optics,relay8.lamp_plan,relay8.RETURN = before,plan,previous


def launch(take,spec):
    from run import frames
    requested = tuple(frames(spec))
    assert take==LINING and requested and len(set(requested))==len(requested)
    assert set(requested)<=selected()
    path = OUT/take/'settings8.json'
    recipe = load(OUT/RETURN/'settings8.json')
    for key,digest in recipe.items():
        assert sha(BASE/key)==digest
    for p in (HERE/'lining8.py',HERE/'lining_probe8.py',OUT/'lining/exposed.json'):
        recipe[str(p.relative_to(BASE))] = sha(p)
    if path.is_file():
        assert load(path)==recipe
    else:
        write(path,recipe)
    sys.path.insert(0,str(BASE/'retake_v4/scene04'))
    import launch04
    launch04.LOCAL = HERE
    source = ASSETS/'v4_retake_assets/scene03/motion01/land.blend'
    launch04.work('lining8',source,OUT/take,['7','frames:'+spec])


if __name__=='__main__':
    assert os.environ.get('MARS_SERIAL_LOCK')==str(ASSETS/'v6_retake_assets/cycles.lock')
    if '--' in sys.argv:
        assert Path(sys.argv[sys.argv.index('--')+1])==OUT/LINING
        expose()
    else:
        launch(*sys.argv[1:])
