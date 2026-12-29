"""第1章。円筒の展開面で張りを変え、折返しの片側へ反射を逃がす。"""
import hashlib
import os
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'cladding32'))
import silver
from materials import Shader

original = silver.clothe
seal = silver.seal
W, H = 1536, 512
CIRC = 4*np.pi  # 半径2m、長さ5m、物体座標のZが機軸


def atlas():
    """赤は円周接線への傾斜、緑は折り込みの深さ、青は粗さ。"""
    rng = np.random.default_rng(628)
    u = (np.arange(W)+.5)*CIRC/W
    z = (np.arange(H)[:, None]+.5)*5/H
    tilt, valley, rough = np.zeros((3,H,W))

    def smooth(x):
        t = np.clip(x, 0., 1.)
        return t*t*(3-2*t)

    gaps = rng.uniform(.32, .69, 26)
    for k, anchor in enumerate(gaps.cumsum()*CIRC/gaps.sum()):
        # 長い重ね代と、その張力が隣へ逃げる短い枝。周期境界をまたぐ。
        side = rng.choice([-1, 1])
        tension = rng.uniform(.7, 1.)
        end = rng.uniform(2.8, 5.8)
        bend = rng.uniform(-.14, .14)
        path = anchor + bend*(z/5-.5) + rng.uniform(-.055,.055)*np.abs(z-2.4)
        path += np.interp(z, np.linspace(0,5,7), rng.uniform(-.033,.033,7))
        for branch in range(2):
            if branch:
                start = rng.uniform(.2, 3.4)
                length = rng.uniform(.62, 1.8)
                weight = smooth((z-start)/.32)*smooth((start+length-z)/.45)
                center = path - side*(z-start)*rng.uniform(.14,.29)
                width = rng.uniform(.039,.074)
                amount = -.23
            else:
                weight = smooth((end-(z if k%2 else 5-z))/.85) if k%3 else 1.
                center = path
                width = rng.uniform(.11,.22)*(.72+.28*weight)
                amount = rng.uniform(.36,.65)
            d = side*((u-center+CIRC/2)%CIRC-CIRC/2)
            face = smooth(d/(width*.17)+.4)*smooth((width-d)/(width*.42))
            fold = face*weight*tension
            tilt += side*amount*fold
            valley = np.maximum(valley, smooth(1-np.abs(d)/(.32*width))*weight)
            rough = np.maximum(rough, fold)
    data = np.ones((H,W,4), np.float32)
    data[:,:,0] = .5+.5*np.clip(tilt,-.8,.8)
    data[:,:,1] = valley
    data[:,:,2] = rough
    return data


def clothe(sc):
    result = original(sc)
    ob = sc.objects[silver.NAME]
    assert np.allclose(ob.data.texspace_size, (2,2,2.5))
    assert np.allclose(ob.data.texspace_location, 0)
    mat = ob.active_material
    s = Shader(mat.node_tree)
    craft = silver.shuttle.craft
    bs = craft.principled(mat)
    welt = bs.inputs['Normal'].links[0].from_node
    assert welt.type == 'BUMP'
    welt.inputs['Strength'].default_value = .28
    data = atlas()
    image = silver.bpy.data.images.new('MLI return', W, H, float_buffer=True, is_data=True)
    image.pixels.foreach_set(data.ravel())
    image.update()
    uvw = s.node('TexCoord').outputs['Generated']
    x, y, z = s.node('SeparateXYZ', uvw).outputs
    angle = s.calc('ARCTAN2', s.add(y,-.5), s.add(x,-.5))
    u = s.add(.5, s.mul(angle, 1/(2*np.pi)))
    uv = s.node('CombineXYZ', u, s.add(.5/H,s.mul(z,1-1/H)), 0.).outputs[0]
    texture = s.node('TexImage', uv, image=image, extension='REPEAT')
    slope, valley, fold = s.node('SeparateXYZ', texture.outputs['Color']).outputs
    tangent = s.node('CombineXYZ',s.mul(-1.,s.calc('SINE',angle)),s.calc('COSINE',angle),0.).outputs[0]
    world = s.node('VectorTransform',tangent,vector_type='VECTOR',
                   convert_from='OBJECT',convert_to='WORLD').outputs[0]
    axis = s.node('VectorMath',world,operation='NORMALIZE').outputs[0]
    shifted = s.plus(welt.outputs['Normal'],s.scale(axis,s.add(-1.,s.mul(2.,slope))))
    normal = s.node('VectorMath',shifted,operation='NORMALIZE').outputs[0]
    # 張りの変化は広い面だけ。小粒なノイズを粗さや反射の閾値に使わない。
    drift = craft._noise(s.tree, 3.4, detail=1., seed=6.,
                         coords=s.vec('MULTIPLY',uvw,(1.,1.,.42))).outputs['Fac']
    gloss = s.add(s.range(drift,.27,.73,.39,.51),s.add(s.mul(.13,fold),s.mul(.15,valley)))
    color = bs.inputs['Base Color'].links[0].from_socket
    s.set(bs, Normal=normal, Roughness=gloss, Coat_Normal=normal, Coat_Roughness=s.mul(.84,gloss),
          Base_Color=s.scale(color,s.add(1.,s.mul(-.46,valley))))
    assert all(link.is_valid for link in s.tree.links)
    s.tree.update_tag()
    return dict(result, pleats=hashlib.sha256(data.tobytes()).hexdigest())


def proof(path, obj):
    if path.name == 'recipe.json':
        for script in (HERE/'run.py', HERE/'pleats.py'):
            obj['scripts'][str(script.relative_to(silver.BASE))] = silver.digest(script)
    return seal(path,obj)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    silver.clothe = clothe
    silver.seal = proof
    scene = silver.bpy.context.scene
    if args == ['verify']:
        scene.cycles.device = 'CPU'
        folder = silver.OUT/'folds53/probe'
        folder.mkdir(parents=True,exist_ok=True)
        ship, _, info = silver.prepare(scene,folder)
        sys.path.insert(0,str(HERE))
        from check import probe
        probe(scene, ship, silver, folder, info, atlas())
    else:
        assert os.environ['MARS_SERIAL_LOCK'] == str(silver.OUT/'cycles.lock')
        folder = Path(args[0])
        assert folder.parent == silver.OUT/'cladding32' and args[2:] == ['--cycles-device','METAL']
        silver.render(scene,folder,list(map(int,args[1].split(','))))
