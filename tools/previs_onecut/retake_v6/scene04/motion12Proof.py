"""顎を離す前と描線中の保持、定規の送りと指の動き、全時刻の近接を旧版と比較。"""
from motion12Ready import BASE as ROOT,manifest,await_input
from motion11Delta import read,np,json
from motion12Silhouette import tags,camera
from performance_review import stats
from fitting import Patches,rotation
from math import degrees,acos
folder=ROOT/'motion12'
old,new=map(read,('motion11','motion12'))
def span(xs):
    a=np.array(list(xs))
    return [round(float(a.min()),6),round(float(a.max()),6)]
def angle(a,b):
    return degrees(2*acos(min(1,abs(np.dot(a,b))/(np.linalg.norm(a)*np.linalg.norm(b)))))
def gap(r):
    return (np.array(r['bearing12'][3:])-r['ruler'][0])@rotation(r['ruler'][1])*1000
def finger(rows):
    slide=[r for t,r in rows.items() if 307.5<=t<=325]
    result={'samples':len(slide),'wrist_deg':span(r['wrist']['L']['bend']for r in slide)}
    for digit in ('Index','Thumb','Mid'):
        result[digit]=np.ptp([[r['angles']['L_'+digit+str(i)]for i in (1,2,3)]for r in slide],axis=0).round(4).tolist()
    for k in ('Index','Mid'):
        result[k+'_gap_mm']=span(r['d']['L'+k+'/ruler']for r in slide)
    result['thumb_height_mm']=span(r['pads']['Thumb3']for r in slide)
    result['pinky_tip_mm']=span(r['tips09']['R_Pinky3']for r in slide)
    result['mid_1mm']=next(r['f']for r in slide if r['d']['LMid/ruler']>1+slide[0]['d']['LMid/ruler'])
    result['thumb_1mm']=next(r['f']for r in slide if r['pads']['Thumb3']>1+slide[0]['pads']['Thumb3'])
    result['travel_mm']=np.linalg.norm(np.subtract(slide[-1]['ruler'][0],slide[0]['ruler'][0]))*1000
    result['left_elbow_mm']=span(r['floor']['paper/LElbow'][0]for t,r in rows.items()if 130<=t<=155)
    result['angle_speed_deg_s']={}
    for arm in ['L_Forearm','L_Hand','R_Forearm']:
        for a,b in ((130,180),(269,325)):
            points=[(t,r['arms'][arm][1])for t,r in rows.items()if a<=t<=b]
            result['angle_speed_deg_s'][f'{arm} F{a}..{b}']=span(30*angle(q,p)/(t-s)for (s,q),(t,p)in zip(points,points[1:]))
    return result
def examine():
    assert list(old)==list(new)
    report={k:dict(stats=stats(v),slide=finger(v))for k,v in [('motion11',old),('motion12',new)]}
    def compare(fn,a=80,b=407):
        return float(max(np.max(abs(np.subtract(fn(new[f]),fn(old[f]))))for f in new if a<=f<=b))
    delta=report['unchanged']={k:compare(lambda r:r[k])for k in ['length','tip','q','lateral','guide_mm']}
    delta['ruler']=max(compare(lambda r:r['ruler'][i])for i in [0,1])
    delta['head_shoulders_right']=max(compare(lambda r:r['arms'][k][i])for i in [0,1]for k in new[130]['arms']if k not in ('L_Forearm','L_Hand'))
    delta['elbow_origin']=compare(lambda r:r['arms']['L_Forearm'][0])
    delta['right_joints']=max(compare(lambda r:r['angles'][k])for k in new[130]['angles']if k.startswith('R_'))
    delta['during_drawing']=max(compare(lambda r:r['angles'][k],269,307.5)for k in new[130]['angles']if k.startswith('L_'))
    delta['eye']=max(compare(lambda r:r['gaze'][k])for k in new[130]['gaze'])
    delta['cuff']=compare(lambda r:r['d']['band/RArm'])
    print('delta',delta)
    missed=[f for f,r in new.items()if r['issues']or any(r['inside'].values())]
    report['faults']=missed
    for key in ('face12','left11'):
        rec=[r[key]for r in new.values()if key in r]
        report[key]=dict(count=len(rec),gaps={k:span(r[k][1]for r in rec)for k in rec[0]},
                         hits=sum(n for r in rec for n,v in r.values()))
    slide=[r for f,r in new.items()if 307.5<=f<=325]
    u=np.asarray([gap(r)for r in slide])
    separation=lambda r:np.linalg.norm(np.subtract(r['tips12']['L_Mid3'],r['tips12']['L_Thumb3'])[:2])*1000
    report['pad_on_ruler']=dict(xyz_mm=np.ptp(u,axis=0).tolist(),drift_from_start_mm=span(np.linalg.norm(u-u[0],axis=1)),
                                  mid_thumb_plan_mm=span(map(separation,slide)))
    report['hand']={r['f']:dict(index_contact=gap(r).tolist(),middle=r['d']['LMid/ruler'],thumb=r['pads']['Thumb3'],
                      plan_mm=separation(r),bend=r['wrist']['L']['bend'])for r in slide}
    report['macro']={}
    for f in (270,290,307,310,312,315,318,325):
        def take(k):return np.load(ROOT/k/f'{f*32:07}.npz')['xyz']
        p=take('motion12')
        q=take('motion11')
        loc,axis,focus=camera(f)
        def project(z):
            a=(z-loc)@axis
            return a[:,:2]/a[:,2:]*[-focus,focus]
        points={}
        for label in ('L_Index3','L_Mid3','L_Thumb3','L_Pinky3','L_Index1','L_Mid1'):
            pp,qq=[x[tags==label]for x in [p,q]]
            points[label]=dict(mm=((pp-qq).mean(0)*1000).tolist(),pixels=(project(pp)-project(qq)).mean(0).tolist())
        for key,x in [('old',q),('new',p)]:
            points[key]=np.linalg.norm(np.subtract(x[tags=='L_Thumb3'].mean(0),x[tags=='L_Mid3'].mean(0))[:2])*1000
        report['macro'][f]=points
    report['band_self_mm']={}
    for path in folder.glob('0*.npz'):
        m=np.load(path)
        obj=Patches(m['band_tri'],np.arange(len(m['band_tri'])))
        obj.update(m['band'].astype('d'))
        report['band_self_mm'][path.stem]=obj.gap(obj,True)
    for k in ('face12','left11','pad_on_ruler'):print(k,report[k])
    print('slide',report['motion12']['slide'])
    (folder/'regression.json').write_text(json.dumps(report,indent=2,default=float))
    assert not missed and not report['face12']['hits'] and not report['left11']['hits']
    assert max(delta.values())<.0001 and min(report['band_self_mm'].values())>=0
    m=folder/'input.json'
    if m.is_file():assert json.loads(m.read_text())==manifest()
    else:m.write_text(json.dumps(manifest(),indent=2))
    await_input()
if __name__=='__main__':examine()
