"""第1章。翼座と金帯から張った銀箔の反射。"""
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
sys.path.insert(0, str(HERE))
from relief import W, H, atlas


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
    welt.inputs['Strength'].default_value = .39
    data = atlas()
    image = silver.bpy.data.images.new('MLI relief', W, H, float_buffer=True, is_data=True)
    image.pixels.foreach_set(data.ravel())
    image.update()
    uvw = s.node('TexCoord').outputs['Generated']
    x, y, z = s.node('SeparateXYZ', uvw).outputs
    angle = s.calc('ARCTAN2', s.add(y,-.5), s.add(x,-.5))
    u = s.add(.5, s.mul(angle, 1/(2*np.pi)))
    uv = s.node('CombineXYZ', u, s.add(.5/H,s.mul(z,1-1/H)), 0.).outputs[0]
    texture = s.node('TexImage', uv, image=image, extension='REPEAT')
    du, dz, valley = s.node('SeparateXYZ', texture.outputs['Color']).outputs
    tangent = s.node('CombineXYZ',s.mul(-1.,s.calc('SINE',angle)),s.calc('COSINE',angle),0.).outputs[0]

    def direction(vector):
        world = s.node('VectorTransform',vector,vector_type='VECTOR',
                       convert_from='OBJECT',convert_to='WORLD').outputs[0]
        return s.node('VectorMath',world,operation='NORMALIZE').outputs[0]

    pu, pz = (s.add(-1.,s.mul(2.,value)) for value in (du,dz))
    shift = s.plus(s.scale(direction(tangent),pu),s.scale(direction((0.,0.,1.)),pz))
    shifted = s.plus(welt.outputs['Normal'],shift)
    fold = s.calc('MINIMUM',1.,s.mul(2.,s.calc('SQRT',s.add(s.mul(pu,pu),s.mul(pz,pz)))))
    normal = s.node('VectorMath',shifted,operation='NORMALIZE').outputs[0]
    # 張りの変化は広い面だけ。小粒なノイズを粗さや反射の閾値に使わない。
    drift = craft._noise(s.tree, 3.4, detail=1., seed=6.,
                         coords=s.vec('MULTIPLY',uvw,(1.,1.,.42))).outputs['Fac']
    gloss = s.add(s.range(drift,.27,.73,.36,.48),s.add(s.mul(.09,fold),s.mul(.085,valley)))
    color = bs.inputs['Base Color'].links[0].from_socket
    s.set(bs, Normal=normal, Roughness=gloss, Coat_Normal=normal, Coat_Roughness=s.mul(.84,gloss),
          Base_Color=s.scale(color,s.add(1.,s.mul(-.28,valley))))
    assert all(link.is_valid for link in s.tree.links)
    s.tree.update_tag()
    return dict(result, relief=hashlib.sha256(data.tobytes()).hexdigest())


def proof(path, obj):
    if path.name == 'recipe.json':
        for script in (HERE/'run.py', HERE/'foil.py', HERE/'relief.py'):
            obj['scripts'][str(script.relative_to(silver.BASE))] = silver.digest(script)
    return seal(path,obj)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    silver.clothe = clothe
    silver.seal = proof
    scene = silver.bpy.context.scene
    if args == ['verify']:
        scene.cycles.device = 'CPU'
        folder = silver.OUT/'blanket60/probe'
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
