"""金色の曲面、月面の衣装、機内への移行を同じ時計の原画で並べる。"""
from match import *
from continuity import trace_lunar,old_guard,FIELDS
from negative import fresh

def test(lunar,name):
    s=OUT/'scene07'/name
    previous=BASE/'assets/v4_retake_assets/scene07/final01'
    focused=trace_lunar(old_guard(6)[0],OUT/'scene06'/lunar,s,name=='exchange03')
    pairs=[]
    rows=[]
    for b in sorted((s/'frames').glob('*.png')):
        f=int(b.stem)
        a=previous/'frames'/b.name
        l,r=signed(a),signed(b)
        assert l['frame']==r['frame']==f
        if f:fresh(s,7,f,False)
        for k in ['weight','fade','sensor','sun','setting']:
            assert l['state'][k]==r['state'][k],(k,f)
        la,ra=[v['state']['view']['camera']for v in [l,r]]
        assert all(la[k]==ra[k]for k in FIELDS)
        before,after=[v['state']['view']['actual']for v in [l,r]]
        assert set(before)==set(after)
        for k in before:
            if k=='tripo_node_01a28cb2':
                assert before[k]['matrix']==after[k]['matrix']
                if f==0:assert after[k]['geometry']==read(OUT/'scene06'/lunar/'frames/0360.json')['body']['geometry'][k]['geometry']
            else:assert before[k]==after[k],(k,f)
        change=cv2.absdiff(get(a),get(b))
        rows.append(dict(f=f,device=r['state']['setting']['device'],weight=r['state']['weight'],
             delta=float(change.mean()),peak=int(change.max()),p99=float(np.percentile(change,99)),
             elapsed=r['seconds'],same_camera=True,same_pose=True))
        print('VISOR',f,'ship',round(rows[-1]['weight'],3),'delta',round(change.mean(),4),'peak',change.max())
        pairs.append(('same exposure',a,b))
    card(s,pairs)
    dump(s/'qa/blend.json',dict(transfer=focused,rows=rows))

if __name__=='__main__':test(*sys.argv[1:])
