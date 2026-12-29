"""出射部の下面、ヒンジと水蒸気の接続テスト。シーンや画像を保存せずに終える。"""
from pathlib import Path
from types import SimpleNamespace as Box
import sys
import bpy
R=Path(__file__).resolve().parent
sys.path[:0]=[str(R),str(R.parents[1]/'v3')]
from materials import material
import heatshield

def verify():
    root=bpy.context.scene.objects['Cube']
    root.name='Pad_Clamp_01'
    m,s,out=material('Worn locking shoe')
    p=s.node('BsdfPrincipled')
    pos=s.node('TexCoord').outputs['Object']
    s.set(p,Normal=s.node('NewGeometry').outputs['Normal'],Roughness=s.value('R',.42))
    s.out(out,'Surface',p.outputs[0])
    root.data.materials.clear()
    root.data.materials.append(m)
    heatshield.bottom(s,p,pos,s.value('Glaze',1.),s.value('Heat',1.))
    field=bpy.data.objects.new('Measured water',bpy.data.volumes.new('Water'))
    field.parent=root
    mat,t,o=material('Steam')
    field.data.materials.append(mat)
    vol=t.node('VolumePrincipled')
    t.set(vol,Color=t.value('Albedo',.34),Density=t.value('Density',1.))
    t.out(o,'Volume',vol.outputs[0])
    water=Box(wave=t.value('Time',0.),gain=t.value('Gate',1.),field=field)
    shot=Box(sc=bpy.context.scene,burn=Box(water=water))
    heatshield.lock(shot)
    heatshield.steam(shot)
    assert not any(n.type in ('MIX','MIX_RGB') for n in mat.node_tree.nodes)
    for f in (17,144,345,355,405,478,505,689,747):
        heatshield.advance(shot,f)
        assert all(k.is_valid for q in (m,mat)for k in q.node_tree.links)
    assert not bpy.app.is_job_running('RENDER')
    print('VERIFIED',len(m.node_tree.nodes),len(mat.node_tree.nodes))

if __name__=='__main__':verify()
