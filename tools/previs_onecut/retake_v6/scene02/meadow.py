"""I01m 株元の位置で遠景になじませる草。画角と露光に依存しない。"""
import numpy as np
from footing import get_xyz
from materials import Shader
import blade

ATTRIBUTE='Blade fold and depth'
NEAR=1.75
FAR=3.85

def profile(mesh,steps,group):
    # 斜面を縦断する y 方向で草丈が変わる。遠くの群落が始まる前に旧遠景と連続にする。
    # 株元の固定値を全頂点に与え、風のたびに色が揺れたり踏まれて質感が変わったりしないようにする。
    p=get_xyz(mesh.shape_keys.key_blocks[0].data).reshape(-1,steps+1,2,3)
    roots=p[:,0].mean(1)
    assert len(roots)%group==0
    y=roots[:,1].reshape(-1,group).mean(1)
    t=np.clip((y-NEAR)/(FAR-NEAR),0.,1.)
    close=np.repeat(1.-t*t*t*(10.+t*(-15.+6.*t)),group).clip(0.,1.)
    # 葉ごとの丸まりと横向きのねじれ。照り返しが縦一列にならないように先端で変える。
    rng=np.random.default_rng(9512+steps)
    span=np.linspace(0.,1.,steps+1)[None,:]
    phase=rng.uniform(0.,np.pi*2,(len(roots),1))
    curl=(.25+.63*span)*np.sin(phase+span*3.05)*rng.uniform(.13,.45,phase.shape)
    rib=.72+.45*rng.random(phase.shape)+.15*np.cos(phase+span*4.7)
    attrs=np.stack([np.broadcast_to(close[:,None],curl.shape),curl,rib],2)
    blade.put(mesh,ATTRIBUTE,np.repeat(attrs,2,axis=1))
    return close

def adjust(mat):
    tree=mat.node_tree
    s=Shader(tree)
    output=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    mix=output.inputs['Surface'].links[0].from_node
    camera=mix.inputs[0].links[0].from_socket
    src=s.node('Attribute',attribute_name=ATTRIBUTE)
    close,curl,rib=s.node('SeparateXYZ',src.outputs['Vector']).outputs
    s.out(mix,0,s.mul(close,camera))
    # blade.shader の中肋・縁の凹凸に、葉幅を横切る緩い曲率を重ねる。
    bump=next(n for n in tree.nodes if n.type=='BUMP')
    x=s.node('SeparateXYZ',s.node('Attribute',attribute_name=blade.SLOTS[1]).outputs['Vector']).outputs['X']
    original=bump.inputs['Height'].links[0].from_socket
    roll=s.mul(curl,s.add(s.mul(x,x),s.mul(.6,x)))
    s.out(bump,'Height',s.add(s.mul(original,rib),roll))

def apply(sc):
    mats={}
    report={'transition_y_m':[NEAR,FAR]}
    for i,steps,group in ((0,6,12),(1,5,10)):
        name=f'Steppe {i}'
        mesh=sc.objects[name].data
        close=profile(mesh,steps,group)
        ids=np.arange(len(close)//group)
        data=blade.prepare(sc,name,steps,group,ids,mats)
        data.update(full=int(np.count_nonzero(close>=1.)),blend=int(np.count_nonzero((close>0)&(close<1))),
                    distant=int(np.count_nonzero(close<=0.)))
        assert data['blades']==data['total']
        report[name]=data
    for mat in mats.values():adjust(mat)
    report['bank']=blade.bank(sc)
    return report
