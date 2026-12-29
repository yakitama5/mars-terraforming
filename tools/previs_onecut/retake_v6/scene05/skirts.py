"""機体に固定した翼のかぶせ縁と、台の水膜から分離して飛ぶ二次の飛沫。"""
from mathutils import Vector
import numpy as np
import bpy
from structure import rivet
from ascent import smooth
import spray
import scud
import deluge,drizzle


def taper(shot):
    alloy=rivet('Fairing | burnished nickel',(.27,.232,.208),.319,.884,352)
    black=rivet('Fairing | blued return',(.126,.137,.142),.448,.572,351)
    lip=rivet('Fairing | exposed bevel',(.526,.459,.378),.316,.648,353)
    shot.straps=[]
    count=0
    for side in (-1,1):
        part=shot.sc.objects['Section 1 '+str(side)]
        key=part.data.shape_keys.key_blocks['Machined shroud']
        original=[v.co.copy()for v in part.data.vertices]
        # 組み立て完了時の翼端を実際の塔の内側へ収める。根元はそのまま。
        # 原板の横方向は1.30倍、塔の床の最近端は機軸から10.32m。
        # 縁取りも修正後の頂点で作る。組立前の原板は変えず、上昇中は剛体。
        tips=0
        for i,pt in enumerate(original):
            axis=int(abs(pt[1])>abs(pt[0]))
            if abs(abs(pt[axis])-10.10)<.025 and pt.z<7.:
                key.data[i].co[axis]=np.copysign(7.32,pt[axis])
                tips+=1
        assert tips>0
        exposed=[v.co.copy()for v in key.data]
        verts,faces,base,colors=[],[],[],[]
        for poly in part.data.polygons:
            ids=list(poly.vertices)
            if not any(abs(max(abs(original[i][0]),abs(original[i][1]))-10.10)<.025 and original[i].z<7. for i in ids):continue
            pts=[exposed[i]for i in ids]
            center=sum(pts,Vector())/len(pts)
            n=(pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
            if n.dot(poly.normal)<0:n=-n
            underside=n.z<-.76
            if not underside and (abs(n.z)>.76 or n.xy.length<.5):continue
            # 元形状の頂点を基準に、上縁・端面・下縁の折り返しと段差を個別に付ける。
            for a,b in zip(pts,pts[1:]+pts[:1]):
                v=b-a
                if v.length<.344:continue
                inward=n.cross(v).normalized()
                if (center-a).dot(inward)<0:inward=-inward
                if max(a.xy.length,b.xy.length)<7.27 or min(a.xy.length,b.xy.length)<2.:continue
                width=min(.171,max(.024,.156*(center-a).dot(inward)))
                count+=1
                # 折返しは剛性の必要な根元だけ広く、翼端で薄くなる。縁の一部でのみニッケル面を露出。
                strips=[(.004,.996,width*1.23,.035,0 if underside else 1),
                        (.039,.957,width*.172,.046,2 if n.z<.32 else 0)]
                for start,stop,w,z,idx in strips:
                    origin=len(verts)
                    sections=(start,.19,.48,.77,stop)
                    for k,t in enumerate(sections):
                        pt=a+v*t
                        spread=min(1.,max(0.,(pt.xy.length-5.16)/2.16))
                        breadth=w*(1.23-.853*spread)*(.875+.125*np.sin(t*3.14))
                        rise=z*(1.178-.62*spread)
                        for offset,height in [(0.,-.032),(.007,rise*.69),(.022,rise),
                                (breadth+.022,rise*(.27+.63*spread)),(breadth+.03,-.046)]:
                            verts.append(pt+inward*offset+n*height)
                            base.append(pt+inward*offset-n*.029)
                    for k in range(len(sections)-1):
                        for j in range(4):
                            lo=origin+5*k+j
                            face=(lo,lo+5,lo+6,lo+1)
                            if v.cross(inward).dot(n)<0:face=face[::-1]
                            faces.append(face)
                            colors.append(0 if idx==2 and (j!=1 or k==0) else idx)
        if not verts:continue
        me=bpy.data.meshes.new('Tapered aerofoil | skin')
        me.from_pydata(verts,[],faces)
        me.update()
        item=bpy.data.objects.new(me.name,me)
        part.users_collection[0].objects.link(item)
        item.parent=part
        me.materials.append(alloy);me.materials.append(black);me.materials.append(lip)
        me.polygons.foreach_set('material_index',np.array(colors,'i'))
        item.shape_key_add(name='Cladding')
        k=item.shape_key_add(name='Bed')
        k.data.foreach_set('co',np.asarray(base,'f').ravel())
        shot.straps.append((item,k))
    print('VERIFIED fin returns',count,flush=True)
    assert count>=4
    return count


class Rebound:
    def __init__(self,shot):
        rng=np.random.default_rng(79903)
        n=20612
        feed=spray.OUTLETS
        self.frames=spray.Flecks(shot.sc,shot.cape.root,'Deck strike | second impact',n,shot.deluge.water)
        ix=rng.choice([0,1,4,5,6,7],n,p=[.072,.072,.176,.176,.252,.252])
        source=feed[ix,:3].copy()
        surge=feed[ix,3:]*(1.+rng.normal(size=(n,1))*.098)
        surge[:,2]*=.819
        surge+=rng.normal(size=(n,3))*[.65,.765,.616]
        lo=np.zeros(n)
        hi=np.full(n,3.1)
        for i in range(20):
            mid=(lo+hi)*.5
            pts,v=spray.travel(source,surge,mid)
            plus=pts[:,2]>.037
            lo=np.where(plus,mid,lo)
            hi=np.where(plus,hi,mid)
        assert np.abs(pts[:,2]-.037).max()<.0001
        normal=pts[:,:2]/np.maximum(.1,np.linalg.norm(pts[:,:2],axis=1))[:,None]
        # 水平方向に残る勢いと排気の半径方向の力。床に当たるまでの飛行時間も保持。
        v[:,:2]+=(rng.uniform(3.24,9.72,n)[:,None]*normal+rng.normal(size=(n,2))*1.14)
        v[:,2]*=-rng.uniform(.169,.695,n)
        self.bounds=mid
        self.p=pts
        self.v=v
        self.epoch=rng.uniform(0.,1.,n)
        self.period=rng.uniform(.673,1.03,n)
        self.radius=np.clip(rng.lognormal(-4.12,.493,n),.003,.036)
        self.port=ix
        # 打ち返す水の面積を流入側の面積に合わせる。塔の真下へ集中する2系統は
        # 流量を面積で割り、飛沫の大きさを稜線・噴出口に沿って変化させる。
        self.capture=np.bincount(ix,minlength=len(feed))[ix]/n
        self.cohesion=rng.random(n)
        self.landed=spray.value_noise((np.linalg.norm(pts[:,:2],axis=1)-7.75)*3.)
    def update(self,f):
        self.audit={}
        if f<=253 or f>=479:return self.frames.show(f)
        t=np.mod(f/30.+self.epoch*self.period,self.period)
        velocity,wet=scud.pattern(self.p,self.v,t,f)
        velocity,spread=scud.ballistic(self,t,f,velocity)
        p,v=spray.travel(self.p,velocity,t,1.23)
        flux=smooth(f,253,288)*(1.-smooth(f,400,479))
        pulse=np.clip((f-391-30*(t+self.bounds))/45.,0.,1.)
        intensity=(1.-pulse**2*(3.-2.*pulse))*.88+.12
        density=flux*intensity*spray.value_noise((p[:,2]-.016)*24.)*spray.value_noise((self.period-t)*21.)
        sizes=self.radius*self.landed*density*wet*spread
        sizes=deluge.absorb('rebound',f,t,sizes)
        self.audit=drizzle.sample(p,v,sizes,t)
        return self.frames.show(f,p,v,sizes,1.36+2.74*np.exp(-7.8*t))
