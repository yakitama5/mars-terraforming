"""前作の袖を含む装具の連続性。顔の開口と襟の縫合、搭乗時の支持を分ける。"""
from proof07 import *
def groups(rows,step):
    if not rows:return []
    return [[float(a[0]),float(a[-1])]for a in np.split(rows,np.where(np.diff(rows)>step)[0]+1)]
def waist(dest):
    summary={}
    for i in [6,7]:
        d=read(CACHE/f'waist01/waist{i}.json')
        r=read(CACHE/f'mirror01/paths{i}.json')
        assert all(x['L']['count']==0 for x in d)
        z=[(x['f'],x['R'])for x in d if x['R']['count']]
        assert all(set(x['arm'])=={'RightForeArm'}and set(x['belt'])=={'RightUpLeg'}for f,x in z)
        assert not any(p['visible']for f,p in z)
        assert not any(x['reachable']for x in r)
        assert len([f for f,p in z if not f%1])==len(r)
        onscreen=[(f,p)for f,p in z if 0<=p['touches'][0][1]<=720]
        stats={key:sum(x.get(key,0)for x in r)for key in ('count','target','near','reachable')}
        summary[str(i)]=dict(samples=len(d),overlap=groups([f for f,p in z],.25),pairs_max=max(p['count']for f,p in z),
            camera_points=sum(p['sampled']for f,p in z),visible=sum(p['visible']for f,p in z),
            max_depth_estimate=np.max([p['depth_estimate_mm']for f,p in z],axis=0).tolist(),last_onscreen=onscreen[-1][0],
            foreground_clearance_mm=min(p['nearest_foreground_mm']for f,p in onscreen),mirror=stats)
        if i==6:
            items=[]
            for f in [238,241,246,325,333,340,350,355,360]:
                xy=dict(z)[f]['touches']
                x,y0=np.rint(np.mean(xy,0)).astype(int)
                pic=get(PRIOR,f,'frames').crop((x-84,y0-81,x+84,y0+81))
                items.append((f'S6 t{f}     {x},{y0}',pic))
            sheet(dest/'sleeve06.png','実原画｜右袖の内側と腰高の接触を中央に拡大',items,3,(420,405))
    return summary
def inspect(folder):
    qa=folder/'qa';qa.mkdir(exist_ok=True)
    summary={'waist':waist(qa)}
    r=read(folder/'seated.json')
    assert len(r)==922 and all(x['f']<=292 or x['f']>=300 for x in r)
    for key in ['seated','standing']:
        rows=read(folder/(key+'.json'))
        seat=key=='seated'
        active=[p for p in rows if not seat or p['f']<=203]
        rim=[p['rim']for p in active]
        stats=summary[key]=dict(samples=len(rows),clock=[rows[0]['f'],rows[-1]['f']],joints={k:[min(p['joints'][k]for p in rows),max(p['joints'][k]for p in rows)]for k in rows[0]['joints']},
          collar_max_m=max(p['bounds'][1][2]for p in rim if p['bounds']),visor_rim=[min(p['total']for p in rim),max(p['total']for p in rim)],
          uncovered_rim=max(p['visible_without_shell']for p in rim),uncovered_times=groups([p['f']for p in active if p['rim']['visible_without_shell']],.25),
          seams=[min(p['seam'][0]for p in rows),max(p['seam'][0]for p in rows)],
          tests={k:{z:max(x[k][z]for x in rows)for z in rows[0][k]}for k in ['overlap','independent','shell_arms']})
        for k,fields in stats['tests'].items():
            for z,v in fields.items():
                if not seat and z=='Rightarm-Rightleg':continue
                assert v==0,(key,k,z,v)
        if seat:
            stats['glove_mm']={k:[min(x['glove_mm'][k]for x in rows),max(x['glove_mm'][k]for x in rows)]for k in ['Left','Right']}
            assert all(0<a<b<.5 for a,b in stats['glove_mm'].values()),stats['glove_mm']
        else:
            stats['ankle_extent_mm']={k:np.linalg.norm(np.ptp([x['feet'][k]for x in rows],axis=0))*1000 for k in ['Left','Right']}
        print(key,stats['uncovered_times'],stats.get('glove_mm'),stats['collar_max_m'])
    jets=read(folder/'flame.json')
    assert np.allclose(jets['limits'],[-1.411,24.,-18.])
    r=jets['rows']
    assert all(p['drive']['jets']['lights']==3 for p in r)
    sig=np.array([x['plumes']for x in r]);u=np.array([x['f']for x in r])+40
    np.testing.assert_allclose(sig[:,:,0],u[:,None]*.134+np.arange(3)*4.179,atol=.00001)
    summary['axes']=jets['basis'];summary['plume_flux']=np.stack((sig[:,:,1].min(0),sig[:,:,1].max(0))).tolist()
    plot(qa/'jet.png','3軸の噴流｜同体積内の各移流と光量、ノズル局所灯',u-40,[('phase',{str(i):sig[:,i,0]for i in range(3)}),
        ('flux',{str(i):sig[:,i,1]for i in range(3)}),('lights',{str(i):[x['lights'][i]for x in r]for i in range(3)})],[198,203,253,301,458,533])
    summary['inputs']=signature(*folder.glob('*.json'),*sorted((CACHE/'waist01').glob('waist*.json')),*sorted((CACHE/'mirror01').glob('paths*.json')),Path(__file__).resolve())
    dump(qa/'fabric.json',summary)
    print(summary['waist'])
if __name__=='__main__':inspect(CACHE/sys.argv[1])

