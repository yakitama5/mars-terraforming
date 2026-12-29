"""独立審査に紐づく原画、対照、実カメラ、前景の承認を読み直す。"""
from base07 import *
STILL=CACHE/'still01'
SIX=HOME/'preview01'
def confirm(folder,native=False):
    h,d=verify()
    checked={};gates={}
    def match(p,v):
        p=p.resolve()
        if p not in checked:checked[p]=sha(p)
        assert checked[p]==v,p
    for path,key,count in [(SRC6,'previews',3),(SRC6,'finals',3),(SRC7,'stills',6)]+([(SRC7,'previews',6)]if native else []):
        item=read(path/'review.json')[key][-1]
        root=HOME if path==SRC6 else CACHE
        assert item['verdict']=='PASS'and item['cuts']==['PASS']*count
        target=root/item['take']
        vfile=target/'qa/validation.json'
        match(vfile,item['validation_sha256'])
        for k,v in item['evidence'].items():match(root/k,v)
        validation=read(vfile)
        for group in (['files','sources']if root==HOME else ['source','evidence']):
            for k,v in validation[group].items():match(BASE/k,v)
        if 'mp4_sha256'in item:match(target/validation['movie']['mp4'],item['mp4_sha256'])
        if root==CACHE:
            ledger=read(target/'qa/capture.json')
            for k,v in ledger['logs'].items():match(target/k,v)
            for k,v in ledger['frames'].items():
                match(target/k,v['sha256']);match((target/k).with_suffix('.json'),v['json'])
                assert v['repeat_eval']and v['oidn']and v['source']==item['source_sha256']
            for k,v in read(target/'source.json')['inputs'].items():match(target/k[4:]if k.startswith('run/')else BASE/k,v)
        gates[root.name+'_'+key]=item
        print('VERIFIED',root.name,key,len(checked),flush=True)
    folder.mkdir(exist_ok=True)
    seal(folder/'approval.json',dict(accept=gates,inputs={os.path.relpath(k,BASE):v for k,v in checked.items()},reviews=signature(SRC6/'review.json',SRC7/'review.json')))
if __name__=='__main__':confirm(CACHE/sys.argv[1],'native'in sys.argv)
