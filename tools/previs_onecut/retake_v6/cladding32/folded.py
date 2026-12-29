"""第1章。元の銀箔の谷、広い面と折返しの反射幅を分離。"""
from pathlib import Path
import sys,os
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import silver
from materials import Shader

initial=silver.clothe
def clothe(sc):
    result=initial(sc)
    mat=sc.objects[silver.NAME].active_material
    s=Shader(mat.node_tree)
    bs=silver.shuttle.craft.principled(mat)
    relief=bs.inputs['Normal'].links[0].from_node
    assert relief.type=='BUMP'
    height=relief.inputs['Height'].links[0].from_socket
    # 広い部分のうねりと貼り合わせの丸い縁は同一の実在する法線に結びつける。
    # 細かい潰れが残る谷は光を散らし、張った頂部だけ細い照りを受ける。
    rough=s.range(height,.351,.591,.754,.201)
    seam=s.range(height,.671,.967)
    flat=s.range(height,.383,.467)
    micro=s.vec('MULTIPLY',s.node('TexCoord').outputs['Generated'],(1.16,.41,1.22))
    crimp=silver.shuttle.craft._noise(s.tree,16.78,detail=2.,coords=micro,rough=.52,seed=6.).outputs['Fac']
    wrinkle=s.range(crimp,.326,.637,-.126,.214)
    folded=s.add(rough,s.mul(flat,wrinkle))
    finish=s.mix(seam,folded,s.range(crimp,.344,.627,.367,.552))
    s.set(bs,Roughness=finish,Coat_Roughness=s.mix(.279,finish,.374))
    assert all(l.is_valid for l in mat.node_tree.links)
    mat.node_tree.update_tag()
    return dict(result,folded=True)
seal=silver.seal
def proof(p,obj):
    if p.name=='recipe.json':
        for nm in ('folded.py','second.py'):
            script=here/nm
            obj['scripts'][str(script.relative_to(silver.BASE))]=silver.digest(script)
    return seal(p,obj)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    assert os.environ['MARS_SERIAL_LOCK']==str(silver.OUT/'cycles.lock')
    folder=Path(args[0])
    assert folder.parent==silver.OUT/'cladding32' and args[2:]==['--cycles-device','METAL']
    silver.clothe=clothe
    silver.seal=proof
    silver.render(silver.bpy.context.scene,folder,list(map(int,args[1].split(','))))
