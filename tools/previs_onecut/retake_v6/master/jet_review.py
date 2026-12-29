"""離床後の追尾と蒸気の評価座標。補助灯の鏡面反射だけ、または密度マスクだけを切替。"""
from match import OUT, card, dump, get, signed, np
from pathlib import Path
import sys

def report(take,prior):
    d=OUT/'scene05'/take
    ref=d.parent/prior
    angles=[]
    errors=[]
    for p in sorted((d/'frames').glob('*.png')):
        a=ref/'frames'/p.name
        m=signed(p)
        if a.exists():
            old=signed(a)
            for k in ('G','seed','shutter','camera','mode','size'):
                assert old[k]==m[k],(p,k)
            angles.append(('same exposure',a,p))
        v=m['vfx']['return']
        if v['mass']>0.:
            t=(m['frame']-715)/30.
            err=max(abs(np.array(v['position'])-[2.37-4.9*t,-1.56+1.816*t,-9.842+1.08*t]))
            assert err<.00001
            errors.append([m['frame'],float(err)])
    assert errors
    card(d,angles)
    probes=[]
    diffs=[]
    for group in ('mirror','stillair'):
        for old in sorted((d/group).glob('*.png')):
            p=d/'frames'/old.name
            a,b=signed(old),signed(p)
            for k in ('camera','frame','G','mode','size','seed','samples','assembly','shutter','sea'):
                assert a[k]==b[k],(p,k)
            x,y=[j['vfx']['shear'] for j in (a,b)]
            if group=='mirror':
                assert x['weight']==y['weight']
                assert all(q['visible']for q in x['fills']) and not any(q['visible']for q in y['fills'])
            else:
                assert x['fills']==y['fills']
                assert not any(x['weight']) and all(y['weight'])
            region=np.s_[315:,:] if group=='mirror' else np.s_[:,250:600]
            change=get(p)[region].astype('f')-get(old)[region]
            diffs.append(dict(test=group,F=a['frame'],mae=float(abs(change).mean()),
                         range=np.percentile(change,[0,1,50,99,100]).tolist(),
                         affected=int((abs(change).max(axis=-1)>=10).sum())))
            probes.append((group,old,p))
    if probes:
        path=d/'controls'
        path.mkdir(exist_ok=True)
        card(path,probes)
    dump(d/'qa/derived.json',dict(transforms=errors,controls=diffs))
    print('VERIFIED',len(angles),len(probes),max(x[1]for x in errors))

if __name__=='__main__':report(*sys.argv[1:])
