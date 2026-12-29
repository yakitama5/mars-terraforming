"""既存の前腕と一緒に動く、巻いた袖の折り返し。細分後の面に縫い位置を記録。"""
from sections import ROOT, OLD, np, json, regions, section

def bind(pattern="turnbackC"):
    f=325
    source=ROOT/'survey'
    mesh=np.load(source/f'{f*32:07}.npz')
    record=next(r for r in json.loads((source/'report.json').read_text())if r['f']==f)
    e,w,s=np.array([record['arms'][k][0]for k in ['R_Forearm','R_Hand','R_Upperarm']])
    labels=np.load(OLD/'topology.npz')['labels']
    tri=mesh['tri']
    skin,_=regions(labels,tri)
    tri=tri[skin[tri[:,0]]]
    z,u,v=section(mesh['xyz'],e,w,s)
    tri=tri[(z[tri].max(1)>-55)&(z[tri].min(1)<95)]
    p=np.column_stack((z,u,v))[tri]
    a,b,c=p.transpose((1,0,2))
    b,c=b-a,c-a
    # 断面の長手方向（mm）と折返しの厚み。芯側は薄く、二つの山と外側のかえし。
    profile=[(12,1.4),(12,3.5),(14,6.4),(18,7.7),(24,7.3),(31,5.8),(36,4.2),
             (38,4.5),(39,6.1),(41,7.2),(45,7.9),(52,7.5),(57,6.9),
             (59,7.5),(60,7.6),(61,7.3),(62,5.),(62.5,3.),(61.5,2.),(59.,1.6)]
    # 原型の袖口の内側まで、前腕の開始位置に沿わせる。
    profile=[(0,1.95),(2,4.1),(4,5.55),(6,6.4),(8,7.3),(10,7.18),
             (12,6.8),(13,6.3),(14,6.82),*profile[3:]]
    reach=[]
    indices=[]
    weights=[]
    heights=[]
    faces=[]
    count=80
    for j,(axial,offset) in enumerate(profile):
        for i in range(count):
            t=2*np.pi*i/count
            axis=np.array([0.,np.cos(t),np.sin(t)])
            h=np.cross(axis,c)
            inv=1./(np.sum(b*h,1)+1.e-19)
            start=axial+max(0.,6.-.2*(axial-12))+np.sin(2*t+.14)*1.66+np.cos(3*t-.05*axial)*1.2-.079*axial*np.sin(t)
            if j==0:
                valid=19.
                for k in np.arange(18.,-27.,-1.):
                    d=[k,0.,0.]-a
                    q=np.cross(d,b)
                    x=np.sum(d*h,1)*inv
                    y=q@axis*inv
                    dist=np.sum(c*q,1)*inv
                    if not ((x>=0)&(y>=0)&(x+y<=1)&(dist>18)).any():break
                    valid=k
                reach.append(min(valid+1.25,19.))
            if j<9:
                start=reach[i]+j/9.*(21.6+np.sin(2*t+.14)*1.66+np.cos(3*t-.9)*1.2-1.422*np.sin(t)-reach[i])
            # 前腕下面の接点を残す。肘内側で折り返しを潰し、袖の長手に馴染む斜めの皺を入れる。
            protect=np.clip((abs(i-56.)-8.)/7.,0.,1.)
            blend=protect*protect*(3.-2.*protect)
            g=np.clip((axial-19.)/44.,0.,1.)
            warp=9.6*np.sin(2*t-.64)+5.4*np.cos(3*t+.12)+3.4*np.sin(5*t-.39)
            start+=blend*g*(warp-7.6+2.1*np.sin(6*t+.034*axial))
            if pattern in ('turnbackD','turnbackE','turnbackF'):
                # F325の袖検査投影。谷は環状インデックス9、16、25を横切る。
                valley=sum(strength*np.exp(-((i-pos-.027*(axial-23))/width)**2)
                    for pos,width,strength in ((9,1.6,1.),(16,1.4,.74),(25,2.1,.65)))
                start+=g*(-7.8*valley+2.3*np.sin(9*t-.3))*blend
            d=[start,0.,0.]-a
            q=np.cross(d,b)
            x=np.sum(d*h,1)*inv
            y=q@axis*inv
            dist=np.sum(c*q,1)*inv
            hit=np.flatnonzero((x>=0)&(y>=0)&(x+y<=1)&(dist>16))
            assert len(hit),(i,j,start)
            k=hit[dist[hit].argmax()]
            indices.append(tri[k])
            weights.append([1.-x[k]-y[k],x[k],y[k]])
            base=offset*(1.+.08*np.cos(4*t+.095*axial)+.047*np.sin(7*t-.031*axial))
            pleat=np.sin(5*t+.057*axial)+.47*np.sin(8*t+.091*axial)+.54*np.sin(2*t-.031*axial)
            ripple=1.68*np.cos(.168*axial+3.*t)
            if j<23:
                puff=1.6*np.exp(-((axial-19.)/16.)**2)
                shaped=base+blend*(.4+.17*np.sin(3*t)+puff+1.61*pleat+ripple+(1.94 if j==12 else 0.))
                base=max(2.95 if j>1 else 1.7,shaped)
            if pattern in ('turnbackD','turnbackE','turnbackF'):
                loft=np.clip((axial-12.)/25.,0.,1.)
                if j<=22:
                    base=max(2.55 if j>1 else 1.6,base+blend*(loft*(1.1-3.5*valley)+1.01*np.cos(8*t-.03*axial)))
            if pattern in ('turnbackE','turnbackF'):
                # 上袖に隠れる層の稜が半月状に突き抜けた箇所を寝かせる。
                seat=np.exp(-((i-11.)/3.7)**2-((j-9.)/3.4)**2)
                base=max(1.9 if j>1 else 1.6,base-(5.4 if pattern=='turnbackE' else 6.6)*seat)
            heights.append(base)
            if j>0:
                m=j*count+i
                n=j*count+(i+1)%count
                faces.append((m-count,n-count,n,m))
    np.savez(ROOT/(pattern+'.npz'),ix=indices,weights=weights,height=heights,faces=faces)
    print(len(faces),len(indices),len(tri))
if __name__=='__main__':bind()
