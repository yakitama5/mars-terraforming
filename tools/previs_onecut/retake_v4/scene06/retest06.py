"""前景・透過を別プロセスで反対順と飛び順で測光。グレア・粒子を加える前の検査。"""
from proof06 import *
def retest(folder):
    cases=[('atmosphere01','replay32','front',[28,14,0]),('atmosphere01','replay32','screen',[28,0]),('beam128','replay128','screen',[14])]
    result=[]
    for source,target,kind,frames in cases:
        src,dst=HOME/source,HOME/target
        assert sha(src/'drift.json')==sha(dst/'drift.json')
        assert sha(src/(kind+'.json'))==sha(dst/(kind+'.json'))
        for t in frames:
            name=f'{kind}/{t:04}'
            a,b=[read(q/(name+'.json'))for q in (src,dst)]
            assert a['identity']==b['identity']and a['state']==b['state']
            measured={}
            with np.load(src/(name+'.npz'))as u,np.load(dst/(name+'.npz'))as v:
                for key in ['F','combined']+(['T','front']if kind=='screen'else []):
                    measured[key]=dist(u[key]-v[key])
            if kind=='front':
                measured['halo']=dist(np.load(src/(name+'.npy'))-np.load(dst/(name+'.npy')))
            result.append(dict(group=kind,t=t,samples=a['samples'],two_runs=[a['seconds'],b['seconds']],npz_equal=a['linear']['npz']==b['linear']['npz'],
              png_equal=a['sha256']==b['sha256'],delta=measured,picture=pair(image(src,t,kind),image(dst,t,kind))))
    dump(folder/'qa/retake.json',result)
    print('VERIFIED retake',[(r['group'],r['t'],r['png_equal'],max(e['maximum']for e in r['delta'].values()))for r in result])
if __name__=='__main__':
    for name in ['replay32','replay128']:capture(HOME/name)
    retest(HOME/sys.argv[1])
