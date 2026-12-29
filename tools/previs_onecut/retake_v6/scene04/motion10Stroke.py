"""定規の実三角形を紙面へ投影。累積描線に垂直な幅を長手方向の0.05mm毎に採取。"""
from bearing08 import *
from compare import compare
from performance_review import extent

def lengths(data):
    x=np.maximum(0.,np.minimum(37.5,np.asarray(data)-270.))
    return 158.2*np.where(x<5.,x*x/325.,np.where(x<=32.5,(x-2.5)/32.5,1.-(37.5-x)**2/325.))
def exposure(p,t,f,camera,pressure,take='gesture06'):
    pos,view,pixel=eye(camera,take)
    q=(pos+(p-pos)*((.7825-pos[2])/(p[:,2]-pos[2]))[:,None])*1000
    n=np.array([.286,1.,0.]);n/=np.linalg.norm(n)
    a=np.cross([0.,0.,1.],n)
    origin=np.array([205.,397.,782.5])
    edges=(q-origin)@np.stack([a,n],1)
    # 凸な尺の各断面で投影上の上端と下端を求め、筆線幅と交わる部分を取る。
    length=max(.05,float(lengths(f)))
    s=np.arange(.025,length,.05)
    lo=np.full_like(s,np.inf);hi=-lo
    for i,j in zip(t.ravel(),np.roll(t,1,axis=1).ravel()):
        x,y=edges[i]
        u,v=edges[j]
        if abs(u-x)<1.e-8:continue
        l,r=np.searchsorted(s,[min(x,u),max(x,u)])
        h=slice(l,r)
        y0=y+(v-y)*(s[h]-x)/(u-x)
        lo[h]=np.minimum(lo[h],y0)
        hi[h]=np.maximum(hi[h],y0)
    from motion10Pressure import profile
    widths,amount=profile(s)if pressure else (np.full_like(s,1.05),np.ones_like(s))
    shown=widths-np.maximum(0.,np.minimum(widths*.5,hi)-np.maximum(-widths*.5,lo))
    def proj(y):
        p=(origin+a*length*.5+n*y)*.001
        local=(p-pos)@view
        return local[:2]*pixel/local[2]
    size=np.linalg.norm(proj(.5)-proj(-.5))
    return dict(f=f,camera=camera,length_mm=length,min_width_mm=shown.min(),mean_width_mm=shown.mean(),
        half_or_more=float(np.mean(shown>=.525)),visible_area_ratio=shown.mean()/widths.mean(),
        nominal_area_ratio=shown.mean()/1.05,full_width_mm=widths.mean(),deposit_ratio=np.dot(amount,shown)/np.dot(amount,widths),
        hidden_center_mm=.05*int(np.sum((lo<0)&(hi>0))),mean_width_px=shown.mean()*size)
def study(take,cam='gesture06'):
    result={}
    for name in ('motion09',take):
        folder=ROOT/name
        rows=json.loads((folder/'report.json').read_text())
        samples={r['f']:r for r in rows}
        def points(r):
            return np.asarray(r['ruler'][0]),rotation(r['ruler'][1])
        t=np.load(OLD/'topology.npz')['ruler']
        p=np.load(folder/'0009280.npz')['rule'].astype('d')
        m,u=points(samples[290])
        local=(p-m)@u
        cuts={}
        for f in (270,290,307,312,315,318,325,330,340,350,356,358,359,360,361,362,365,370,381):
            a=samples[f];o,r=points(a)
            path=folder/f'{f*32:07}.npz'
            q=local@r.T+o
            if path.exists():
                real=np.load(path)['rule'].astype('d')
                assert np.max(np.linalg.norm(q-real,axis=1))<.000024
                q=real
            chosen=f if (ROOT/cam/f'frames/{f:04}.json').is_file() else 350
            cuts[f]=exposure(q,t,f,chosen,name==take,cam)
        def between(a,b,fn):return extent(fn(r)for r in rows if a<=r['f']<=b)
        def travel(key,f,end):
            vals=[np.array(samples[i]['arms'][key][0])for i in (f,end)]
            return round(float(np.linalg.norm(vals[1]-vals[0])*1000),4)
        sweep=[]
        for row in rows:
            f=row['f']
            if not 352<f<366:continue
            o,r=points(row)
            sweep.append(exposure(local@r.T+o,t,f,350,name==take,cam))
        result[name]=dict(cuts=cuts,worst_fixed350=min(sweep,key=lambda row:row['visible_area_ratio']),
              draw_motion_mm={k:travel(k,269,307.5)for k in ('Head','R_Upperarm','R_Forearm','R_Hand')},
              lift_motion_mm={k:travel(k,307.5,325)for k in ('Head','R_Upperarm','R_Forearm','R_Hand','L_Hand')},
              left_elbow_mm=between(110,130,lambda r:r['floor']['paper/LElbow'][0]),
              supports_mm=between(269,307.5,lambda r:min(v[0]for k,v in r['floor'].items()if k.endswith(('/RArm','/RElbow','/band')))),
              flexion_range={k:between(307.5,325.,lambda r:r['angles'][k][0])for k in ('L_Ring2','L_Pinky2','R_Ring2','R_Pinky2')},
              support=between(191,381,lambda r:r['d']['LLimb/ruler']),
              guide_speed_mm_s=between(311,381,lambda r:r['sweep_mm']['ruler']/r['sweep_s']))
        if name==take:
            result[name].update(draw_digit_mm={k:between(269,307.5,lambda r:r['pads'][k])for k in ['Ring3','Pinky3']},
               edge_y_min_mm=min(r['rule_y_min']for r in rows),
               release_digit_mm={k:between(307.5,325,lambda r:r['pads'][k])for k in ['Ring3','Pinky3']})
        print(name,[(f,round(v['mean_width_px'],3),round(v['visible_area_ratio'],3))for f,v in cuts.items()])
        print(result[name]['worst_fixed350'])
    out=ROOT/take
    assert take.startswith('motion10')
    (out/f'width_{cam}.json').write_text(json.dumps(result,indent=2))
    return result
if __name__=='__main__':study(*sys.argv[1:])
