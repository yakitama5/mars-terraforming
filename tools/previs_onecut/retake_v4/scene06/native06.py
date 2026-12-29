"""承認済みの入力を再検算して本番だけを追加する。元の撮影グループと実ログを保存。"""
from rushes06 import *
import shutil
PRE=HOME/'preview01'
ATM=HOME/'atmosphere01'
HIGH=HOME/'beam128'
def proof(root):
    known=read(root/'qa/capture.json')
    for k,h in {**known['logs'],**known['identity']}.items():assert sha(root/k)==h,k
    rows=capture(root,True)
    assert json.loads(json.dumps(rows))==known['frames'],root
    return filehash(root/'qa/capture.json')
def accept(take):
    confirm(take)
    refs={}
    for d,v,label in [(HOME,read(SRC6/'review.json')['previews'][-1],'trial'),(LAST5.parent,read(SRC6.parent/'scene05/review.json')['finals'][-1],'previous')]:
        assert v['verdict']=='PASS'and set(v['cuts'])=={'PASS'}
        for p,h in v['evidence'].items():assert sha(d/p)==h,p
        refs[label]=v
    v=read(PRE/'qa/validation.json')
    for k in ['sources','files']:
        for p,h in v[k].items():assert sha(BASE/p)==h,p
    for d in [STILL,ATM,HIGH,HOME/'replay32',HOME/'replay128']:refs[d.name]=proof(d)
    for d,k,n in [(ATM,'front',32),(ATM,'screen',32),(HIGH,'screen',128)]:
        c=read(d/(k+'.json'))
        assert c['size']==[1280,720]and c['pixel']==[1.,1.]and c['samples']==n and c['seed']==0 and c['clamp']==[13.,6.]
    refs['layers']=inputcheck(ATM)
    refs['documents']=signature(*[SRC6/f for f in ['design.md','preview01.md','still01.md']])
    seal(take/'approved.json',refs)
def launch(take):
    assert take.name.startswith('final')
    accept(take)
    def work(script,dest,*args):
        subprocess.run([sys.executable,'-B',SRC6/'base06.py',script,dest,*args],check=True)
    def shoot(groups):
        spec=';'.join(k+':'+','.join(str(t)for t in frames)for k,frames in groups.items())
        work('shoot06',take.name,'native',spec)
    work('mist_trace06','optics720','native')
    work('planet06','sky720','native')
    shoot(dict(frames=[0,31,34]))
    for p in ['camera.json','track.json','handles.json','shift.json']:assert sha(take/p)==sha(STILL/p),p
    for t in (0,31,34):
        r=read(take/f'frames/{t:04}.json')
        assert r['identity']==sha(STILL/'camera.json')and r['samples']==36
        if not t:
            a=read(STILL/'main/0000.json')
            for k in ['camera','body','optics','identity']:assert a[k]==r[k]
            assert np.abs(y(image(take,0,'frames'))-y(image(STILL,0))).mean()<.1
    entries={}
    for t in PRIMARY:
        if t==0:continue
        src=STILL/f'main/{t:04}.json'
        r=read(src)
        assert r['variant']=='main'and r['identity']==sha(take/'camera.json')and r['samples']==36 and r['frame']==t and r['G']==G0+t
        if t<=29:assert r['optics']['identity']==source(ATM,t)[-1]
        for ext in ['.png','.npz','.json']:
            p=src.with_suffix(ext)
            dst=take/'frames'/p.name
            if not dst.exists():shutil.copyfile(p,dst)
            assert sha(p)==sha(dst)
        entries[t]=filehash(src)
    assert len(entries)==187
    seal(take/'reuse.json',entries)
    shoot(dict(frames=range(361)))
    shoot(CONTROLS)
    shoot(dict(reverse=[360,345,307,276,212,181,143,136,103,98,94,82,42,29,14,0],frames=[0,14,82,94,136,212,307,360]))
if __name__=='__main__':launch(HOME/sys.argv[1])
