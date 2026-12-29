"""旧演技と同じ時刻の動作を照合し、近接中の角度・隙間・支持点と変位を記録する。"""
from motion11Ready import BASE as ROOT,manifest,await_input
from motion11Delta import read,np,json,compare
from motion10Review import OLD,project
from performance_review import stats
from fitting import Patches
from math import acos,degrees
folder=ROOT/'motion11'
old=read('motion10')
new=read('motion11')
def span(a):
    v=list(a)
    return [round(float(min(v)),6),round(float(max(v)),6)]
def angle(a,b):return degrees(2*acos(min(1,abs(np.dot(a,b))/(np.linalg.norm(a)*np.linalg.norm(b)))))
def support(rows):
    frozen=[r for f,r in rows.items()if 269<=f<=307.5]
    group=[r for f,r in rows.items()if 269<=f<=325]
    released=[r for f,r in rows.items()if 307.5<=f<=325]
    phase={}
    for k in ('Index','Mid','Thumb'):
        phase[k]={}
        for key,window in [('draw',frozen),('whole',group),('release',released)]:
            arr=np.array([[r['angles']['L_'+k+str(i)]for i in (1,2,3)]for r in window])
            phase[k][key]=np.ptp(arr,axis=0).round(5).tolist()
    def gap(k,group):return span(r['d']['L'+k+'/ruler'] for r in group)
    phase['index_draw']=gap('Index',frozen)
    phase['mid_draw']=gap('Mid',frozen)
    phase['index_release']=gap('Index',released)
    phase['mid_release']=gap('Mid',released)
    phase['hover_mm']=span(r['pads']['Thumb3'] for r in group)
    phase['thumb_1mm_rise']=next((r['f']for r in released if r['pads']['Thumb3']>1+rows[307.5]['pads']['Thumb3']),None)
    phase['mid_1mm_rise']=next((r['f']for r in released if r['d']['LMid/ruler']>1+rows[307.5]['d']['LMid/ruler']),None)
    phase['pencil_pinky_mm']=max(abs(r['floor']['paper/pencil'][0]-r['tips09']['R_Pinky3'])for r in released if r['f']<=312)
    phase['pinky_lift_n']=len([r for r in released if r['f']<=312])
    return phase
def anchor(k):
    tags=np.load(OLD/'topology.npz')['labels']
    idx=np.char.startswith(tags,'L_Thumb')|np.char.startswith(tags,'L_Index')
    box=[]
    pts={}
    for path in sorted((ROOT/k).glob('0*.npz')):
        t=int(path.stem)/32.
        if not 269<=t<=325:continue
        xyz=np.load(path)['xyz']
        box.append(project(xyz[idx],'anchor'))
        pts[t]={}
        for n in ('Thumb','Index','Mid'):
            for i in (2,3):
                key='L_'+n+str(i)
                ctr=xyz[tags==key].mean(0)
                part=xyz[tags==key]
                lowest=part[np.argmin(part[:,2])]
                pts[t][key]=dict(p=(ctr*1000).tolist(),low_mm=(1000*lowest).tolist(),xy=project(ctr[None,:],'anchor')[0].tolist())
    a=np.concatenate(box)
    return dict(bounds=[a.min(0).tolist(),a.max(0).tolist()],points=pts)
def verify():
    assert list(old)==list(new)
    info={}
    for k,r in [('motion10',old),('motion11',new)]:
        info[k]=dict(stats=stats(r),phase=compare(k),fingers=support(r),anchor=anchor(k))
    pt=[info[k]['anchor']['points']for k in ('motion10','motion11')]
    info['differences']={}
    for k in ('L_Index3','L_Thumb3','L_Mid3'):
        info['differences'][k]={t:dict(low_mm=np.subtract(pt[1][t][k]['low_mm'],pt[0][t][k]['low_mm']).round(4).tolist(),
            anchor_px=np.subtract(pt[1][t][k]['xy'],pt[0][t][k]['xy']).round(3).tolist())for t in pt[0]}
    keys=[k for k in old[130]['angles']if not k.startswith(('L_Mid','L_Index','L_Thumb'))]
    delta=info['delta']={k:max(float(np.max(abs(np.subtract(old[f][k],new[f][k])))) for f in old)for k in ('tip','length','lateral','q','guide_mm')}
    delta['other_fingers']=max(float(np.max(abs(np.subtract(old[f]['angles'][k],new[f]['angles'][k]))))for f in old for k in keys)
    delta['ruler']=max(float(np.max(abs(np.subtract(old[f]['ruler'][j],new[f]['ruler'][j]))))for f in old for j in (0,1))
    delta['limbs']=max(float(np.max(abs(np.subtract(old[f]['arms'][k][j],new[f]['arms'][k][j]))))for f in old for k in old[f]['arms']if k!='Head' for j in (0,1))
    print('delta',delta)
    mask=[r for r in new.values()if 'left11'in r]
    info['left']={k:dict(pair_hits=sum(r['left11'][k][0]for r in mask),gap_mm=span(r['left11'][k][1]for r in mask))for k in mask[0]['left11']}
    info['left_samples']=len(mask)
    info['inside_count']=sum(any(r['inside'].values())for r in new.values())
    info['speed_deg_s']={}
    for k in ('Head','L_Forearm','R_Forearm'):
        tick=[f for f in new if (125<=f<=178 if k=='Head'else 269<=f<=325)]
        info['speed_deg_s'][k]=span(30*angle(new[f]['arms'][k][1],new[g]['arms'][k][1])/(g-f)for f,g in zip(tick,tick[1:]))
    info['cuff_self_mm']={}
    for path in sorted(folder.glob('0*.npz')):
        mesh=np.load(path)
        t=mesh['band_tri']
        g=Patches(t,np.arange(len(t)))
        g.update(mesh['band'].astype(float))
        info['cuff_self_mm'][path.stem]=g.gap(g,True)
    print('left',info['left_samples'],info['left'])
    print('motion',info['motion11']['fingers'],info['speed_deg_s'])
    print('cuff',min(info['cuff_self_mm'].values()))
    (folder/'regression.json').write_text(json.dumps(info,indent=2))
    assert max(delta.values())<.0001 and min(info['cuff_self_mm'].values())>=0
    assert not any(v['pair_hits']for v in info['left'].values())
    p=folder/'input.json'
    if p.exists():assert json.loads(p.read_text())==manifest()
    else:p.write_text(json.dumps(manifest(),indent=2))
    await_input()
if __name__=='__main__':verify()
