"""鉛筆の実ノードをCPUで照合。露光・散乱と紙目テクスチャは含めない。"""
from motion10Pressure import np,profile
def check(shot):
    t=shot.sc.objects['WS_Blueprint_Sheet'].active_material.node_tree
    nodes={n.label:n for n in t.nodes if n.label}
    # 黒鉛の乗算マスクだけを辿り、直線と紙目の入力を試験値に置換。
    length=shot.drawn
    def eval_node(socket):
        if not socket.is_output:
            if not socket.is_linked:return float(socket.default_value)
            socket=socket.links[0].from_socket
        if socket==length:return .1582
        if socket==shot.study.ink:return 0.
        n=socket.node
        if n.type=='TEX_NOISE':return .5
        if n.type=='VECT_MATH':
            assert n.operation=='DOT_PRODUCT'
            axis=np.array(n.inputs[1].default_value)
            from frame04 import ROTATION
            from drafting import guide
            origin,u=guide()
            return along if np.dot(axis,ROTATION@(-u))>.95 else across
        if n.type=='MATH':
            a=eval_node(n.inputs[0])
            if n.operation=='SQRT':return np.sqrt(a)
            b=eval_node(n.inputs[1])
            return {'MULTIPLY':np.multiply,'ADD':np.add,'SUBTRACT':np.subtract,'DIVIDE':np.divide,'MAXIMUM':np.maximum}[n.operation](a,b)
        if n.type=='MAP_RANGE':
            assert n.interpolation_type=='SMOOTHERSTEP'
            a,x,y,u,v=[eval_node(n.inputs[i])for i in range(5)]
            z=np.clip((a-x)/(y-x),0.,1.)
            return u+(v-u)*z**3*(10.+z*(-15.+6.*z))
        raise AssertionError((n.name,n.type))
    positions=np.array([-1.,-.4,-.2,0.,.4,1.,2.,3.,4.,79.,150.,152.,154.,156.,157.,158.,158.2,158.3,158.4])
    along=positions[:,None]*.001
    across=np.arange(0.,.81,.001)[None,:]*.001
    width=1.05*eval_node(nodes['Pressure width'].outputs[0])
    value=eval_node(nodes['Pressure density'].outputs[0])
    mask=eval_node(nodes['Graphite deposit'].outputs[0])
    radial=1000*eval_node(nodes['Finite line distance'].outputs[0])
    expected,dark=profile(positions)
    assert abs(expected-width[:,0]).max()<.0001 and abs(dark-value[:,0]).max()<.0001
    assert not mask[0].any() and not mask[-1].any()
    assert mask[2,0]>0 and mask[2,300]<mask[2,0] and mask[-2,0]>0
    return [dict(along_mm=x,width_mm=w[0],density=v[0],center=m[0],radius_mm=r[0],
                 at_300um=m[300],at_525um=m[525])for x,w,v,m,r in zip(positions,width,value,mask,radial)]
