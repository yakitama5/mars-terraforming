"""船首の泡が肩へ回る部分。水の膜がちぎれ、細かい粒で内側の暗い船体を切る。"""
import bpy
import numpy as np

import stage as s
import tide
from sea import spume


def packet(level,x,t,dt,side,layer,scatter=0.):
    # 飛んでいる水の軌跡は水面から離れた瞬間の状態に依存する。
    fired=t-dt
    phase=.314*side+layer*2.71
    front=7.917+1.106*np.sin(4.68*fired+phase*.27)
    shoulder=np.exp(-np.square((x-front)/2.799))
    edge=np.clip((10.78-x)*1.16,0.,1.)*np.clip((x-2.51)*.476,0.,1.)
    swell=.603+.269*np.cos(4.13*(fired+1.084)+.74*(x-8.31))+.124*np.cos(7.94*fired+1.3*x)
    broken=.47*np.sin(6.387*x+8.63*fired+phase)+.319*np.sin(12.53*x+2.16*phase+8.12*fired)
    broken+=.163*np.sin(31.57*x+phase+5.23*fired)+.109*np.sin(61.57*x-1.48*phase+3.447*fired)
    band=shoulder*(.724+.476*swell)+.129
    impact=band*edge
    y=tide.half_beam(x)+.677+.089*(11.43-x)+.126*layer+.186*broken+.147*scatter
    pressure=tide.track(x,y)[0]+.589*np.exp(-np.square((x-8.7)/4.1))
    # 全体が沈む瞬間に、同じ量の白い粒を中空へ放出し続けない。
    # 船首に当たった波の高さで初速と放出量を決め、飛び出した後は固定する。
    crest=level(10.,2.45,fired)
    take=np.clip((crest+.126)*1.816,.0,1.)
    wash=take*take*(3.-2.*take)
    z=level(x,side*y,fired)+pressure-.369
    v=1.21+1.587*impact+.984*broken+.392*layer+.559*scatter+.604*wash
    # 水は舷側へ向かって後退しつつ、滑らかな流れから霧に変わる。速度はm/s。
    a=x-dt*(tide.SPEED+.684+.664*swell+.848*broken+.956*scatter)
    b=y+dt*(1.492+.517*layer+.779*broken+.847*scatter+.512*swell)
    h=z+dt*(v-4.905*dt)
    return a,b*side,h,impact*(.497+.62*wash),broken


def water(level):
    material=spume.material()
    bs=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    s.feed(material,bs,'Emission Strength',.214)
    x=np.linspace(2.478,10.739,275)[None,:]
    age=np.linspace(.0,1.,29)[:,None]
    sheets=[]
    for i in range(3):
        span=.633+.054*i+.109*np.sin(12.48*x+.418*i)+.074*np.cos(4.86*x+2.49*i)
        mesh=s.grid('Breaking • shoulder',np.zeros((len(age),x.size,3),'f'),material)
        mesh.visible_shadow=False
        mesh.visible_glossy=False
        mesh.data.attributes.new('Flow','FLOAT_VECTOR','POINT')
        mesh.data.attributes.new('Spume','FLOAT','POINT')
        sheets.append((mesh.data,span*age))
    foam,bs,_=s.pigment('Embedded air',(.719,.839,.871),.0,.471)
    s.feed(foam,bs,'Emission Color',(.48,.636,.802,1.))
    s.feed(foam,bs,'Emission Strength',.206)
    rng=np.random.default_rng(7618)
    count=19820
    verts=np.array([[1.,0.,0.],[-.5,.867,0.],[-.5,-.867,0.],[0.,0.,1.51],[0.,0.,-1.19]],'f')
    faces=np.array([(0,1,3),(1,2,3),(2,0,3),(1,0,4),(2,1,4),(0,2,4)],'i')
    indices=(faces[None,:,:]+np.arange(count,dtype='i')[:,None,None]*5).reshape(-1,3)
    mesh=bpy.data.meshes.new('Shearing water')
    mesh.from_pydata(np.zeros((count*5,3),'f').tolist(),[],indices.tolist())
    mesh.materials.append(foam)
    mesh.shade_smooth()
    drops=s.obj('Breaking • spray',mesh)
    drops.visible_shadow=False
    drops.visible_glossy=False
    # 飛沫の消長は周期を個別に分けて、画面に粒が一斉に出入りしないようにする。
    rate=rng.uniform(.86,1.27,count)
    phase=rng.random(count)
    root=rng.uniform(3.11,10.614,count)
    spread=rng.normal(size=count).clip(-1.94,1.94)
    sides=np.where(rng.random(count)<.823,1.,-1.)
    scale=.0047+.023*rng.random(count)**2.21

    def set_mesh(obj,p):
        obj.vertices.foreach_set("co",np.ascontiguousarray(p,'f').ravel())
        obj.update()

    def simulate(t):
        for i,(part,dt) in enumerate(sheets):
            a,b,h,drive,grain=packet(level,x,t,dt,1.,i)
            values=np.maximum(0.,(.84+.328*grain)*drive*(1.-age**1.42)*(.947-.256*i))
            flow=np.stack((x+.417*(t-dt),dt+i*1.73,h*.386+b*.242),axis=-1)
            part.attributes['Flow'].data.foreach_set("vector",np.ascontiguousarray(flow,'f').ravel())
            part.attributes['Spume'].data.foreach_set("value",np.ascontiguousarray(values,'f').ravel())
            set_mesh(part,np.stack((a,b,h),axis=-1))
        life=(phase+rate*t)%1.
        a,b,h,drive,grain=packet(level,root,t,life/rate,sides,1.63,spread)
        mid=np.stack((a,b,h),axis=-1)
        # 水膜が割れた筋へまとめる。粒が舷側に並ぶときも隙間から暗い水を残す。
        wind=.263*np.sin(3.58*root+7.1*(t-life/rate))+.181*grain
        scale_here=scale*np.clip(.829+wind,.31,1.17)
        size=scale_here*np.minimum(1.,np.minimum(life,1.-life)*6.56)*np.clip(.157+.77*drive,0.,1.)
        set_mesh(mesh,mid[:,None,:]+verts[None,:,:]*size[:,None,None])
    return simulate
