"""全コマの速度・再現性・口元、および指摘前後の連続投影。"""
from projection import jet, sheet, project, json, np, filter26

def audit():
    min_cos=1.
    min_gap=10.
    count=0
    split_count=0
    split_radius=0.
    min_free=1.
    split=jet.supply()[-1]-.086
    seen={}
    series={}
    for x,y in zip((sheet.phase,sheet.scale,sheet.wander,sheet.life),jet.strands()):
        assert np.array_equal(x[224:256].reshape(y.shape),y)
    assert all(k>=jet.CUT for cuts in filter26.tips().values() for j,k,x in cuts if 224<=j<256)
    for f in range(jet.START+1,jet.END):
        d,key=jet.sample(f)
        seen[f]=key
        live=d['r']>0
        if not live.any():continue
        count+=int(live.sum())
        a,b=(jet.drops(f+x)['p'][live] for x in (-.25,.25))
        v=d['v'][live]
        cos=((b-a)*v).sum(1)/np.linalg.norm(b-a,axis=1)/np.linalg.norm(v,axis=1)
        min_cos=min(min_cos,float(cos.min()))
        # 瞬間的な分裂で速度が変わる露光は、自由飛行と区別して記録。
        crossing=(d['age'][live]-split[live])<.25/30
        min_free=min(min_free,float(cos[~crossing].min(initial=1.)))
        mismatch=cos<.995
        assert np.all(crossing[mismatch])
        split_count+=int(mismatch.sum())
        split_radius=max(split_radius,float(d['r'][live][mismatch].max(initial=0.)))
        gap=d['p'][live,2]-abs(v[:,2])/120.-d['r'][live]*d['ratio'][live]
        min_gap=min(min_gap,float(gap.min()))
        if 133<=f<=159 or 181<=f<=202:
            series[f]=project(f,False,d)[0]
    for f in [309,136,199,195,295,136,255,265]:
        assert jet.sample(f)[1]==seen[f]
    assert json.loads((jet.OUT/'result.json').read_text())['audited']==count
    summary=dict(audited=count,min_cos=min_cos,min_gap=min_gap,min_free=min_free,split_count=split_count,split_radius=split_radius,max_bend=max(x['bends'][1] for x in series.values()))
    print(summary)
    (jet.OUT/'audit.json').write_text(json.dumps(dict(summary=summary,series=series),indent=1))
    assert min_gap>.002 and min_free>.995 and split_count==231 and split_radius<5e-6

if __name__=='__main__':audit()
