"""合格した撮影の保存と再開。28コマの原画と機器の実測ログを残して別テイクへ複製。"""
from launch import *
import shutil


def reserve(origin, name):
    assert origin.isidentifier() and name.startswith('launch26WYZ') and name.isidentifier()
    review=SRC/'reviews'/f'{origin}.md'
    assert f'CUT {origin}: PASS |'in review.read_text()
    root=HOME/origin
    index=read(root/'light.json')
    assert read(root/'compare.json')['proof']==sha(root/'light.json')
    folder=OUT/'scene05'/index['take']
    assert index['mode']=='pilot'
    target=folder.with_name(name)
    record=HOME/(name+'.json')
    assert not target.exists() and not record.exists()
    hardware=proof_of_exposures(folder,warm(folder))
    assert hardware['log']==index['hardware']['log']
    assert len(hardware['measured'])==len(index['captures'])
    for r,m in zip(index['captures'],hardware['measured'],strict=True):
        assert (r['frame'],r['exposure']['input_hash'],r['exposure']['receipt'])==(m['frame'],m['hash'],m['receipt'])
    files=sorted(p for p in folder.rglob('*') if p.is_file())
    assert all(not p.is_symlink()for p in folder.rglob('*'))
    pins={p.relative_to(folder).as_posix():sha(p)for p in files}
    shutil.copytree(folder,target)
    assert all(sha(target/p)==v for p,v in pins.items())
    dump(record,dict(folder=folder,target=target,review=sha(review),input=sha(root/'light.json'),files=pins))
    print('照合済み',len(hardware['measured']),len(pins),record)


def verify(name):
    assert name.isidentifier()
    index=read(HOME/(name+'.json'))
    folder=BASE/index['folder']
    target=BASE/index['target']
    data=proof_of_exposures(target,warm(target,True))
    assert sorted(data['resumed'])==warm(folder)
    assert len(data['measured'])==LAST_NEW-FIRST_NEW+1
    for p,v in index['files'].items():
        assert sha(folder/p)==v
        if p=='measured.log':
            assert (target/p).read_bytes().startswith((folder/p).read_bytes())
        elif p.startswith('frames/'):
            assert sha(target/p)==v
    print('原画・機器・再開記録が一致',len(data['resumed']),len(data['measured']))


if __name__=='__main__':
    if len(sys.argv)==2:verify(sys.argv[1])
    else:reserve(*sys.argv[1:])
