"""静止本線のうち実セットで再評価した381時刻だけを原画として採用する。"""
from ledger07 import *
import shutil,subprocess
PRE=CACHE/'preview01'
REPLAY=CACHE/'recheck01'
PICKS=[1,16,17,69,97,116,121,159,160,206,301,389,494,560]
REVERSE=[560,534,494,451,432,389,321,301,270,250,249,206,198,160,159,154,136,121,116,115,97,70,69,60,17,16,1,0]
MOVES=[0,16,35,54,59,60,61,65,97,140]
COMPARISONS=[('reverse',REVERSE),('ordinary',MOVES),('grainfree',MOVES),('panel',[108,121,140]),('lining',[108,121,135]),
    ('cold',[301,302,308,319,321,340,351,380,389,432,494]),('blank',[459,480,482,494,503,515,520,533,545])]
def reviewed(root):
    report=read(root/'qa/capture.json')
    assert all(sha(root/name)==v for name,v in report['logs'].items())
    checked=check(root,True)
    assert json.loads(json.dumps(checked))==report['frames']
    return checked
def match(folder):
    old=read(STILL/'source.json');new=read(folder/'source.json')
    assert fingerprint(old)==fingerprint(new)and old==new
    different={k:[i for i,(a,b)in enumerate(zip(old[k],new[k]))if a!=b]for k in old if type(old[k])==dict and list(old[k])!=list(new[k])}
    order=list(old['inputs'])
    assert {**new,'inputs':{k:new['inputs'][k]for k in order}}==old
    normalized=json.dumps(dict(new,inputs={k:new['inputs'][k]for k in order}),ensure_ascii=False,allow_nan=False)
    assert normalized.encode()==(STILL/'source.json').read_bytes()
    replay=read(REPLAY/'evaluated.json')
    assert replay['source']==sha(STILL/'source.json')and replay['script']==sha(SRC7/'recheck07.py')
    return dict(canonical=fingerprint(old),input=fingerprint(old['inputs']),code=fingerprint(old['source']),order=different,
            hashes=signature(STILL/'source.json',folder/'source.json',REPLAY/'source.json',REPLAY/'evaluated.json',REPLAY/'terminal.json',
                REPLAY/'recheck07.log',REPLAY/'loaded.json',STILL/'qa/capture.json',STILL/'shoot07_local.log',PRE/'qa/capture.json'))
def assign(folder):
    assert folder.name.startswith('final')
    approval=read(folder/'approval.json')
    assert approval['accept']['scene07_stills']==read(SRC7/'review.json')['stills'][-1]
    assert approval['accept']['scene07_previews']==read(SRC7/'review.json')['previews'][-1]
    same=match(folder)
    accepted=reviewed(STILL)
    reviewed(PRE)
    early=check(folder,True)
    replay=read(REPLAY/'evaluated.json')
    copies={};compares={}
    for f in [0,*PICKS]:
        group='pick'if f else 'frames'
        k=f'{group}/{f:04}.png';m=f'main/{f:04}.png'
        r=early[k];v=accepted[m]
        assert r['state']==v['state']==replay['rows'][f]['state'] and r['after']==v['after']==replay['rows'][f]['view']
        delta=pair20(get(folder,f,group),get(STILL,f))
        assert delta['luma']['mae']<.1
        compares[f]=dict(group=group,test=r['sha256'],main=v['sha256'],delta=delta,seconds=r['seconds'])
    for n in replay['accepted']:
        if n==0:continue
        k=f'main/{n:04}.png'
        r=accepted[k];state=replay['rows'][n]
        assert r['sha256']==state['accepted']and r['state']==state['state']and r['after']==state['view']
        assert r['repeat_eval']and r['frame']==n and r['group']==r['mode']=='main'and r['clock']==2675+n
        assert r['source']==sha(STILL/'source.json')
        src=STILL/k
        for ext,digest in [('.png',r['sha256']),('.json',r['json'])]:
            p=src.with_suffix(ext);q=folder/'frames'/p.name
            if not q.exists():shutil.copyfile(p,q)
            assert sha(q)==sha(p)==digest
        copies[n]=dict(literal=k,sha=r['sha256'],json=r['json'],state=r['state'],block=r['block'])
    assert len(copies)==381
    new=[i for i in range(561)if i not in copies]
    assert len(new)==180 and set([0,175,177])<=set(new)
    seal(folder/'reuse.json',dict(same=same,matched=compares,copied=copies,shoot=new,comparisons=COMPARISONS))
    print('VERIFIED REUSE',len(copies),len(new),max(v['delta']['luma']['mae']for v in compares.values()),flush=True)
def specs(folder):
    spec=read(folder/'reuse.json')
    def sequence(groups):return ';'.join(k+':'+','.join(map(str,rows))for k,rows in groups)
    return [sequence([('frames',spec['shoot'])]),sequence(COMPARISONS+[('frames',[0,175,177,451])])]
def audit_sources(folder):
    record=read(folder/'reuse.json')
    assert match(folder)==record['same']
    original=reviewed(STILL)
    fresh=check(folder,True)
    assembled=dict(fresh)
    for f,line in record['copied'].items():
        k=f'frames/{int(f):04}.png'
        assert k not in assembled
        old=original[line['literal']]
        assert old['sha256']==sha(folder/k)==line['sha']
        assert old['json']==sha((folder/k).with_suffix('.json'))==line['json']
        assert line['block']==old['block']
        assembled[k]=dict(old,origin=version(STILL/line['literal']),log='../still01/'+old['log'])
    assert set(assembled)=={str(p.relative_to(folder))for p in folder.glob('*/*.png')if p.parent.name not in ('qa','decoded')}
    replay=read(REPLAY/'evaluated.json')
    groups={};sources={};costs=[]
    for k,row in assembled.items():
        n=row['frame'];q=read((folder/k).with_suffix('.json'))
        assert q['sha256']==row['sha256'] and q['source']==row['source']
        if row['mode']=='main':
            assert replay['rows'][n]['state']==row['state']and replay['rows'][n]['view']==row['after']
        label=k.split('/')[0]
        groups.setdefault(label,[]).append(row['seconds'])
        if label=='frames' and n:
            item=dict(f=n,G=2675+n,seconds=row['seconds'],png=row['sha256'],source=row['source'],log=row['log'],block=row['block'],
                      origin='cached'if k not in fresh else'new',samples=q['samples'],passes=len(row['sent']),sent=row['sent'],gpu=row['gpu'])
            costs.append(item);sources.setdefault(item['origin'],[]).append(row['seconds'])
        else:sources.setdefault('control',[]).append(row['seconds'])
    costs.sort(key=lambda r:r['f'])
    assert [p['f']for p in costs]==list(range(1,561))
    assert len(sources['cached'])==381 and len(sources['new'])==179
    def stats(x):return dict(n=len(x),total=sum(x),mean=np.mean(x),median=np.median(x),max=max(x))
    sums={k:stats(v)for k,v in sources.items()}
    sums['accepted']=stats([q['seconds']for q in costs])
    sums['all_new']=stats([p['seconds']for p in fresh.values()])
    logs={k:sha(folder/k)for k in set(x['log']for x in assembled.values())}
    out=folder/'qa'
    resume=[int(p.split()[-1])for p in (folder/'shoot07_local.log').read_text().splitlines()if p.startswith('VERIFIED RESUME frames ')]
    assert {0,175,177,451}<=set(resume)
    dump(out/'cache.json',dict(reference=sha(folder/'reuse.json'),samples=costs,cost=sums,passes=sum(p['passes']for p in costs),resume=resume))
    dump(out/'capture.json',dict(logs=logs,frames=assembled,groups={k:stats(v)for k,v in groups.items()},cost=sums,total=sums['accepted']['total'],
                source=sha(folder/'source.json'),prior=sha(STILL/'source.json'),cache=sha(out/'cache.json')))
    print('VERIFIED NATIVE',len(assembled),sums,flush=True)
if __name__=='__main__':
    folder=CACHE/sys.argv[1]
    if 'audit'in sys.argv:audit_sources(folder)
    elif 'shoot'in sys.argv:
        for spec in specs(folder):subprocess.run([sys.executable,'-B',SRC7/'base07.py','shoot07_local',folder.name,'native',spec],check=True)
    else:assign(folder)
