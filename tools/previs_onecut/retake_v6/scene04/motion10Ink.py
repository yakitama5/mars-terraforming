"""紙の材質に黒鉛の線を引き、朝の製図線の消失と合わせる。"""
from materials import Shader
from frame04 import LOCATION,ROTATION
from drafting import stroke,guide
from mathutils import Vector
from workshop import drive
from retime import curves

def setup(shot):
    paper=shot.sc.objects['WS_Blueprint_Sheet'].active_material
    s=Shader(paper.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    origin,axis=guide()
    point=s.node('NewGeometry').outputs['Position']
    start=LOCATION+ROTATION@origin
    delta=s.vec('SUBTRACT',point,start)
    along=s.vec('DOT_PRODUCT',delta,ROTATION@(-axis))
    across=s.vec('DOT_PRODUCT',delta,ROTATION@Vector((axis.y,-axis.x,0.)))
    shot.drawn=length=s.value('Graphite / metres',0.)
    for i in range(270*8,307*8+5):
        length.default_value=.1582*stroke(i/8.)
        length.keyframe_insert('default_value',frame=i/8.)
    for fc in curves(s.tree.animation_data.action):
        if fc.data_path==length.path_from_id('default_value'):
            for key in fc.keyframe_points:key.interpolation='LINEAR'
            fc.update()
    # 端の幅と濃さは紙上の位置で決め、筆を離した後に既存の黒鉛を変化させない。
    from motion10Pressure import START,END,R0,R1,INK0,INK1
    begin=s.range(along,0.,START*.001)
    finish=s.range(along,(158.2-END)*.001,.1582)
    def envelope(a,b):
        return s.mul(s.add(a,s.mul(1.-a,begin)),s.add(1.,s.mul(b-1.,finish)))
    width=envelope(R0,R1)
    value=envelope(INK0,INK1)
    # 線分への距離で丸い両端を作り、断面を紙の繊維に沿わせる。
    fibre=s.noise(s.node('TexCoord').outputs['UV'],731.,3,.61)
    grain=s.range(fibre,.16,.86,.939,1.061)
    dx=s.calc('MAXIMUM',0.,s.calc('MAXIMUM',s.mul(-1.,along),s.calc('SUBTRACT',along,length)))
    radius=s.calc('SQRT',s.add(s.mul(dx,dx),s.mul(across,across)))
    edge=s.range(s.calc('DIVIDE',radius,s.mul(width,grain)),.000392,.000658,1.,0.)
    density=s.mul(s.range(fibre,.19,.83,.76,.945),value)
    on=s.mul(s.range(length,0.,.00025),s.add(1.,s.mul(-1.,shot.study.ink)))
    mask=s.mul(on,s.mul(density,edge))
    width.node.label='Pressure width'
    value.node.label='Pressure density'
    radius.node.label='Finite line distance'
    mask.node.label='Graphite deposit'
    base=drive(p,'Base Color')
    graphite=s.vec('MULTIPLY',base,(.031,.038,.049))
    s.set(p,Base_Color=s.mix(mask,base,graphite))
    print('VERIFIED graphite',list(start),flush=True)

def current(shot,k):
    length=shot.drawn.default_value
    assert abs(length-.1582*stroke(k))<.00001,(k,length,stroke(k))
    result=dict(millimetres=length*1000.,opacity=1.-shot.study.ink.default_value)
    if 270<=k<=307:
        origin,axis=guide()
        tip=ROTATION.inverted()@(shot.sc.objects['Pencil socket'].matrix_world.translation-LOCATION)
        result['tip_error_mm']=(tip-(origin-axis*length)).length*1000
        assert result['tip_error_mm']<.02,result
    return result
