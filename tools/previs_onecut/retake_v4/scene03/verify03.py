"""審査提出用の照合表を作る。採否の記録は独立審査側。"""
from source03 import *
import sys,numpy as np

def validate(take):
    survey=CACHE/'survey01'
    qa=take/'qa'
    motion=read(BANK/'summary.json')
    controls=read(survey/'controls.json')
    audit=read(qa/'capture.json')
    tangent=read(qa/'tangent.json')
    shared=read(take/'shared.json')
    sky=read(BANK/'clouds.json')
    sea=read(BANK/'water.json')
    assert read(take/'settings.json')['patch']==controls['sha256']==read(survey/'trace.json')['patch']
    assert read(survey/'skyline.json')['patch']==controls['sha256']
    assert audit['log']==sha(take/'still03.log') and audit['settings']==sha(take/'settings.json')
    for q in ['post','entry']:
        r=(controls['post']if q=='post'else controls['entry']['measured'])['rates']
        assert r['left']==r['right']
    assert max(controls['shift']['max_eval_error'].values())==0
    assert all(max(sample['errors'].values())==0 for sample in shared['samples'])
    assert all(not c['max_after'] and not c['max_before_770'] for c in read(BANK/'overlap.json')['channels'])
    assert motion['count']>=1097
    assert motion['support_min']>0 and motion['shaft_gap_min_m']>0
    assert not np.asarray(motion['hits']).any() and motion['actors']['B']['no_staff']
    assert not sea['bad_edges'] and all(not r['shape']['inverted']for r in sea['rows'])
    assert len(sky['rows'])==316
    assert all(sha(BASE/file)==key for file,key in sky['files'].items())
    assert len(read(BANK/'veil.json')['rows'])==272
    assert len(read(qa/'rim.json'))==6
    assert len(read(take/'study_only/phase.json'))==21
    assert all(r['max_outer']<=2 and r['clipped']<.01 for r in read(qa/'rim.json'))
    assert tangent['after_ground']<=26 and tangent['first_last']==dict(ridge=98,ocean=196)
    groups=read(qa/'differences.json')
    reverse=[r for r in groups if r['group']=='repeat']
    switch=[r for r in groups if (r['group'],r['frame'])in [('no_ground',118),('ground',119),('no_sea',162)]]
    assert len(switch)==3 and max(r['Y_max'] for r in switch)<=1.01
    assert len(reverse)==7 and max(r['RGB_MAE'] for r in reverse)<.1
    assert max(r['peak40']for r in reverse)<.25
    assert max(r['RGB_MAE']for r in groups if r['group']=='S2')<.1
    assert all(r['sha256']==sha(take/r['group']/f"{r['f']:04}.png") for r in audit['records'])
    paths=[*LOCAL.glob('*.py'),LOCAL/'reproduce03.sh',LOCAL/'design.md',take/'settings.json',take/'shared.json',take/'still03.log',
           *survey.glob('*'),*BANK.glob('*.json'),*BANK.glob('*.png'),*BANK.glob('*.log'),*(take/'study_only').glob('*'),*qa.glob('*')]
    files={str(p.relative_to(BASE)):sha(p)for p in sorted(set(paths))if p.is_file() and p.name!='manifest.json'}
    dump(qa/'manifest.json',dict(files=files,frames=audit['summary'],camera=controls['sha256'],prior=sha(PAST/'handoff.json'),
             checks=['source','GPU','handoff','C1','timing','grip','contact','motion','water','sky','resume','set','limb','reflection']))
    print('MANIFEST',len(files),sha(qa/'manifest.json'))
if __name__=='__main__':validate(CACHE/sys.argv[1])
