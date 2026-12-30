"""白い塗膜、ガラス、銀箔の受光を同一の局所距離で測る。"""
from materials import Shader
import coatings as coat


def fit(items,shuttle,scene):
    scale = 1. if scene==1 else shuttle.S
    seen = set()
    notes = {}
    for tag in (*coat.HABITATS,*coat.WINGS,coat.SILVER):
        ob = coat.part(items[tag])
        mat = ob.active_material
        if mat in seen:
            continue
        seen.add(mat)
        bs = shuttle.craft.principled(mat)
        s = Shader(mat.node_tree)
        base = coat.channel(bs,'Base Color')
        # 近接する取付具や他の翼も遮蔽物に含める。塗装・箔・保護ガラスで回り込みを変える。
        glass = tag in coat.WINGS
        foil = tag==coat.SILVER
        distance = .63 if glass else (.434 if foil else .86)
        weight = .47 if glass else (.29 if foil else .61)
        ao = s.node('AmbientOcclusion',samples=6,only_local=False)
        s.set(ao,Distance=distance*scale)
        cavity = s.add(1.-weight,s.mul(weight,ao.outputs['AO']))
        color = s.scale(base,cavity)
        # 遠い受光面の正反射と、手前の斜入射で増す青い反射を区別する。
        facing = s.node('LayerWeight',.38).outputs['Facing']
        grazing = s.range(facing,.22,.89)
        if glass:
            light = s.mix(grazing,(.665,.784,.85),(.79,1.08,1.17))
            s.set(bs,Coat_Tint=(.789,.921,.985),Coat_IOR=1.48)
        elif foil:
            light = s.mix(grazing,(.92,.935,.968),(1.,1.04,1.086))
            # 白飛びしやすい銀箔の肩だけ少し広い光源を写す。
            a = coat.channel(bs,'Roughness')
            s.set(bs,Roughness=s.add(a,.036))
        else:
            light = s.mix(grazing,(1.055,1.012,.946),(.708,.852,.985))
            s.set(bs,Coat_Tint=(.795,.899,1.))
        s.set(bs,Base_Color=s.vec('MULTIPLY',color,light))
        assert all(link.is_valid for link in mat.node_tree.links)
        notes[mat.name] = dict(radius_m=distance,weight=weight,samples=ao.samples)
    assert len(notes)==4
    return notes
