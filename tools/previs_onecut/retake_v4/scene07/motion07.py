"""実カメラ・人・窓・尾灯の数値検査。指定窓外で投影不能な火星の接線は補わない。"""
from base07 import *
import numpy as np
def evaluate(folder):
    a=read(folder/'optical.json');rows=a['rows']
    trace=read(folder/'trace.json')
    assert np.array_equal([p['frame']for p in rows],np.arange(-130,4497)/8)
    t={p['frame']:p for p in rows}
    assert all(p['lens_mm']==t[p['frame']]['lens']and p['exposure_ev']==t[p['frame']]['exposure'] for p in trace['samples'])
    def window(i,j):return [p for p in rows if i<=p['frame']<=j]
    result={'n':len(t),'speed':a['measured'],'proof':a['shell'],'rays':[[r['frame'],r['tested'],r['rails'],len(r['panel'])] for r in a['rays']]}
    def bound(k,u,v,i=0,j=560,fn=None):
        z=[(float(fn(p)if fn else p[k]),p['frame']) for p in window(i,j)]
        low,high=min(z),max(z)
        result[k]=[low,high]
        assert low[0]>=u and high[0]<=v,(k,low,high)
    v=a['measured']['1']
    assert v['speed'][0]>.065 and v['turn'][2]<9 and v['pan'][2]<20 and v['head'][2]<=56
    r=a['rigid'];s=a['shell']
    assert s['clear_rays']==288 and s['azimuths']==96 and s['seating_min_mm']>=2.9 and s['forward_x'][0]>.18 and s['back_x'][1]<-.13
    assert len(r['bores'])==3 and max(r['bores'])<=.0002 and len(r['mount'])==4 and all(min(u)>0 for u in r['mount'].values())
    assert all(x>200 and y>0 and z>=(12 if f<=121 else 1)for f,x,y,z in result['rays'])
    bound('up',.95,1.01);bound('normal',.9999,1.0001);bound('shells',0,.000075)
    bound('actuator_mm',0,.2,69,560);bound('front_cos',.62,1.001,0,165)
    bound('center_hit_m',.53,1.45,50,143);bound('side_of_seal',1,1,50,143)
    bound('focus_offset_mm',-44,44,50,143);bound('visor_span',0,.69,50,143)
    bound('aim',0,.029,50,143,lambda p:max(abs(v-.5)for v in p['visor_xy']))
    bound('hull_m',.16,100,69,203);bound('silica_m',.12,100,69,203)
    bound('through_window',1,1,69,203);bound('obstruction',0,0,69,203);bound('role',.13,1,69,203)
    bound('gold_m',.55,3.2,0,120);bound('depth_reserve_m',0,140000,258,560)
    bound('yaw',-180,180,0,113,lambda p:math.degrees(math.atan2(*p['axis'][1::-1])))
    assert result['yaw'][1][0]-result['yaw'][0][0]>25 and result['visor_span'][1][0]>=.54
    nearest=result['gold_m'][0][1]
    assert all((p['gold_m']-t[p['frame']-.125]['gold_m'])*(1 if p['frame']>nearest else -1)>0 for p in window(.125,121))
    bound('disk',.914,.96,459,533);bound('offaxis',0,.03,459,533,lambda p:max(abs(u-.5)for u in p['planet_xy']))
    bound('extent_min',.003,.997,459,533,lambda p:min(p['atmosphere_bounds']))
    bound('extent_max',.003,.997,459,533,lambda p:max(p['atmosphere_bounds']))
    for k,fn in [('vessel_low',min),('vessel_high',max)]:
        bound(k,.008,.977,301,540,lambda p:fn(fn(x)for x in [p['nose'],*p['bells']]))
    assert all(x['nose'][0]>x['tail'][0] and x['nose'][1]<x['tail'][1]for x in window(301,540))
    result['first']=next(f for f,p in t.items() if f%1==0 and 'disk_bounds'in p and min(p['disk_bounds'])>=0 and max(p['disk_bounds'])<=1)
    assert result['first']<=433
    bound('ds',.75,1.3,168,560,lambda p:8*(p['clock'][1]-t[p['frame']-.125]['clock'][1]))
    bound('retreat',.0001,100,432,562,lambda p:240*(p['range']-t[p['frame']-.125]['range']))
    def length(p):return np.linalg.norm(np.subtract(p['nose'],p['tail'])*[1280,720])
    bound('shrink_px_s',-100,0,432,562,lambda p:240*(length(p)-length(t[p['frame']-.125])))
    result['tracking']={k:t[k] for k in [0,16,19,27,35,45,54,69,83,97,108,121,143,168,190,206,225,277,302,362,389,432,458,494,532,560]}
    for p in trace['samples']:
        assert p['clip_m'][0]<.03501 and p['clip_m'][1]>=350000 and (p['frame']<55 or p['clip_m'][1]==2.e6)
    result['files']=signature(folder/'optical.json',folder/'trace.json',folder/'entry.json',Path(__file__).resolve())
    dump(folder/'limits.json',result)
    print('PASS',len(t),result['first'],result['yaw'],result['rays'])
if __name__=='__main__':evaluate(CACHE/sys.argv[1])

