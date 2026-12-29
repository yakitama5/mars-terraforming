"""順不同の再生、連続速度、口金と床余裕の確認。"""
from survey import sheet,OUT,np,json,filter26
from aerosol68 import jet


def audit():
    for x,y in zip((sheet.phase,sheet.scale,sheet.wander,sheet.life),jet.strands()):
        assert np.array_equal(x[jet.IDS].reshape(y.shape),y)
    assert all(k>=jet.CUT for cuts in filter26.tips().values() for j,k,x in cuts if j//32 in jet.PORTS)
    expected=json.loads((OUT/'result.json').read_text())
    mins=[1.,10.]
    count=0
    for f in range(jet.START+1,jet.END):
        d,key=jet.sample(f)
        assert len(d['r'])==expected['frames'][str(f)][1]
        if len(d['r'])==0:continue
        count+=len(d['r'])
        v=d['v']
        mins[1]=min(mins[1],float(np.min(d['p'][:,2]-abs(v[:,2])/120.-d['r']*d['ratio'])))
        if f%10==0 or f in (184,189,195,255,265,295,309):
            raw=jet.drops(f)
            live=(raw['r']>0)&np.unpackbits(jet.mask()[0][f-jet.START],count=len(raw['r'])).astype(bool)
            a,b=(jet.drops(f+x)['p'][live] for x in (-.25,.25))
            cos=((b-a)*v).sum(1)/np.linalg.norm(b-a,axis=1)/np.linalg.norm(v,axis=1)
            mins[0]=min(mins[0],float(cos.min()))
    for f in (295,136,195,265,309,255,136):jet.sample(f)
    assert count==expected['audited']
    result=dict(count=count,raw=len(jet.supply()[0]),max_live=max(x[1] for x in expected['frames'].values()),min_cos_sample=mins[0],floor_min=mins[1])
    print(result)
    (OUT/'audit.json').write_text(json.dumps(result))
    assert mins[0]>.999 and mins[1]>.002


if __name__=='__main__':audit()
