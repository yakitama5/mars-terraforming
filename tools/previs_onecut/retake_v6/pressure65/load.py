"""定規に着いた指腹を支点に、末節を寝かせて手前の節を起こす。"""
import numpy as np
from designer_source import BODY
from frame04 import ROTATION
from knuckle40 import fingers
from palm56.hand import ease, bell


def install(shot):
    body = shot.sc.objects[BODY]
    mesh = body.data
    groups = [g.name for g in body.vertex_groups]
    tags = np.array([groups[max(v.groups, key=lambda w:w.weight).group]
                     if v.groups else '' for v in mesh.vertices])
    x,pip,dip = fingers.read(mesh,'NB joint').T
    side,_,_ = fingers.read(mesh,'NB phalanx').T
    # 机上 F307 の基節から末節までの水平投影方向。各指の甲の側、
    # 指腹の両側を分け、定規と接した場所では横に滑らせない。
    axes = np.array(body.matrix_world.to_3x3().inverted() @ ROTATION.to_matrix())*.001
    up = axes[:,2]
    tree = body.modifiers['K40 Profile'].node_group
    new = tree.nodes.new
    def plug(n,i,v):
        if hasattr(v,'is_output'):
            tree.links.new(v,n.inputs[i])
        else:
            n.inputs[i].default_value=v
    def calc(op,a,b):
        n = new('ShaderNodeMath')
        n.operation=op
        plug(n,0,a)
        plug(n,1,b)
        return n.outputs[0]
    def vec(op,a,b):
        n = new('ShaderNodeVectorMath')
        n.operation=op
        plug(n,0,a)
        plug(n,'Scale' if op=='SCALE' else 1,b)
        return n.outputs[0]
    def ramp(x,a,b):
        n = new('ShaderNodeMapRange')
        n.interpolation_type='SMOOTHERSTEP'
        for i,v in enumerate((x,a,b)):plug(n,i,v)
        return n.outputs[0]
    def field(name,data):
        attr=mesh.attributes.new('P65 '+name,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',np.ascontiguousarray(data,'f').ravel())
        n=new('GeometryNodeInputNamedAttribute')
        n.data_type='FLOAT_VECTOR'
        plug(n,'Name',attr.name)
        return n.outputs['Attribute']
    def mul(a,b):return calc('MULTIPLY',a,b)
    def add(a,b):return calc('ADD',a,b)
    def shift(a,b):return vec('ADD',a,b)
    def scale(a,b):return vec('SCALE',a,b)
    frame = new('GeometryNodeInputSceneTime').outputs['Frame']
    # 面取りの斜面までの距離で押し込むと縁の外側で過圧縮になる。
    # motion12 で平行移動する定規の上面を延長し、全指腹を同じ面で支える。
    rule=fingers.subjects(shot.sc)['rule']
    target=next(n for n in tree.nodes if n.bl_idname=='GeometryNodeObjectInfo'
                and n.inputs['Object'].default_value==rule)
    xyz=fingers.read(rule.data,'position')
    top=1000.*np.max(xyz@np.array(rule.matrix_world.to_3x3()).T@np.array(ROTATION.to_matrix())[:,2])
    rel=vec('SUBTRACT',new('GeometryNodeInputPosition').outputs[0],target.outputs['Location'])
    dot=new('ShaderNodeVectorMath')
    dot.operation='DOT_PRODUCT'
    plug(dot,0,rel)
    plug(dot,1,up/np.dot(up,up))
    d=add(dot.outputs['Value'],-top)
    # 定規から離れた中指は圧縮を解く。押し込む深さと指腹の膨らみが連動。
    offsets=[]
    for name,angle,depth,lift,start,stop in [
        ('Index',-.693,3.7,2.3,239,331),('Mid',-.526,2.35,3.35,247,315)]:
        mask=np.char.startswith(tags,'L_'+name)
        along=axes@np.array([np.cos(angle),np.sin(angle),0.])
        across=axes@np.array([-np.sin(angle),np.cos(angle),0.])
        curl = bell(dip,19.)*ease((pip+10.)/27.)
        peak = bell(pip,17.)*ease((pip+32.)/24.)
        bend = np.outer(peak,lift*up) + np.outer(curl,depth*(1.15*along-.77*up))
        pad = ease((dip+9.)/19.)
        spread = np.outer(pad*np.tanh(side/6.),across*depth*.84)
        t = mul(ramp(frame,start,start+22),ramp(frame,stop,stop-12))
        if name=='Mid':
            t=mul(t,add(.74,mul(.26,ramp(frame,266,287))))
        else:
            t=mul(t,add(.81,mul(.19,ramp(frame,286,304))))
        lateral = scale(field(name+' spread',spread*mask[:,None]),ramp(d,1.,8.))
        # 皮膚が接触平面に近づくにつれて、法線方向の移動を制限する。
        sink = calc('MINIMUM',depth,mul(.968,calc('MAXIMUM',0.,add(d,-.075))))
        press = scale(field(name+' sole',np.outer(mask,-up)),sink)
        sole = scale(shift(lateral,press),ramp(d,20.,8.))
        arch = scale(field(name+' arch',bend*mask[:,None]),ramp(d,6.,19.))
        offsets.append(scale(shift(sole,arch),t))
    # 最初に支持姿勢を作り、既存の K40 の表面仕上げ、距離保護、検査を順に適用。
    store = next(n for n in tree.nodes if n.bl_idname=='GeometryNodeStoreNamedAttribute'
                 and n.inputs['Name'].default_value=='K40 before')
    move=new('GeometryNodeSetPosition')
    plug(move,'Geometry',store.inputs['Geometry'].links[0].from_socket)
    plug(move,'Offset',shift(*offsets))
    plug(store,'Geometry',move.outputs[0])
    assert all(l.is_valid for l in tree.links)
    tree.update_tag()
    body.update_tag()
    mesh.update()
    shot.office.update()
