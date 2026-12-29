"""演技と前景はCradle01の照合を継承し、材質・露光・現像は別に検査する。"""
from concurrent.futures import ThreadPoolExecutor
import argparse
import importlib.util
import shutil
import sys
sys.dont_write_bytecode = True
from soft_config import HERE, PROOF, STORE, ORIGINAL, FRAMES, SHOTS, sha, read, write
from soft_run import approved, verify


def delivery():
    # Cradle01の手の投影と現像を同じ検査関数で行う。入出力はこのプロセス内で分ける。
    source = HERE.parent/'cradle'
    sys.path.insert(0,str(source))
    spec = importlib.util.spec_from_file_location('_cloth_delivery', source/'deliver.py')
    th = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(th)
    assert th.STORE==ORIGINAL and th.PROOF==PROOF and th.NUMBERS==FRAMES
    th.STORE = STORE
    th.DEST = STORE/'plates'
    th.CACHE = STORE/'checks'
    th.SHOTS = SHOTS
    return th


def confirm():
    assert read(STORE/'rig.json')==verify()
    assert len(approved())==len(FRAMES)-len(SHOTS)
    continuity = read(STORE/'continuity.json')
    exposure = read(STORE/'shutter.json')
    assert continuity['base'] == sha(ORIGINAL/'proof.json')
    assert continuity['measurement'] == sha(STORE/'samples.json')
    assert continuity['fixed'] == sha(STORE/'order.json')
    assert continuity['order'] == sha(PROOF/'order.npz')
    assert continuity['fixed_samples']==284 and continuity['signature_matches']==133
    for record in (continuity, exposure, read(STORE/'preflight.json')):
        assert record['shader']==sha(HERE/'textile.py')
        assert record['complexion']==sha(HERE/'soft_light.py')
    assert all(r['above_03']==0 for r in exposure['frames'])
    automatic = {r['frame']:r for r in read(PROOF/'automatic.json')}
    fixed = {r['frame']:r['geometry'] for r in read(PROOF/'arm.json') if 'geometry' in r}
    prior = fixed | {r['frame']:r for r in read(PROOF/'subframe.json')['additional']}
    assert len(prior)==284
    restored = {r['frame']:r['sha256'] for r in read(STORE/'order.json')}
    measured = {r['frame']:r for r in read(STORE/'samples.json')}
    assert set(prior)==set(restored)==set(measured)
    for f, row in prior.items():
        assert row['sha256']==restored[f]
        assert all(measured[f][k]==row[k] for k in row if k!='sha256')
        if f in automatic:
            assert measured[f]==automatic[f]
    return measured


def matching(f, result):
    receipt = read(STORE/f'frames/{f:04}.json')
    prior = read(ORIGINAL/f'frames/{f:04}.json')
    for key in ('knuckle40','foreground','camera','sea','sky','assembly_clock','lights',
                'settings','grain','bounces','samples','registration','graphite'):
        assert receipt[key]==prior[key], (f,key)
    assert result['matte_sha256']==prior['foreground']['sha256']
    assert result['projection']['missing']==0
    return result


def reference():
    # 照合後、旧版の姿勢に由来する検査票を署名ごと独立保存する。
    record = read(ORIGINAL/'proof.json')
    for path,digest in record['checks'].items():
        source = ORIGINAL/path
        target = STORE/path
        target.parent.mkdir(exist_ok=True,parents=True)
        assert sha(source)==digest
        if not target.exists():
            shutil.copyfile(source,target)
        assert sha(target)==digest
    record['geometry_reference'] = dict(take=ORIGINAL.name, proof=sha(ORIGINAL/'proof.json'),
        description='Cradle01の姿勢計測を継承。衣装と顔を変更後の284時点をsamples.jsonとorder.jsonで照合。')
    record[STORE.name] = record[ORIGINAL.name]
    record['turn_144_152'][STORE.name] = record['turn_144_152'][ORIGINAL.name]
    record['lighting_response'] = dict(take=STORE.name, shader=sha(HERE/'textile.py'),
        complexion=sha(HERE/'soft_light.py'), weights=read(STORE/'preflight.json')['weights'],
        projection=read(STORE/'shutter.json')['worst'])
    for file in ('samples.json','order.json','continuity.json','shutter.json','preflight.json',
                 'eyes.png','boundaries.json',*(f'tex{f}.npz' for f in SHOTS),
                 'rig.json','approval.json','face.png','comparison.png','comparison.json',
                 'development.json','release.png','transfer.png','image_motion.json'):
        record['checks'][file]=sha(STORE/file)
    assert all(sha(STORE/k)==v for k,v in record['checks'].items())
    write(STORE/'proof.json',record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ready',action='store_true')
    partial = parser.parse_args().ready
    delivery_module = delivery()
    geometry = confirm()
    poses = {r['frame']:r for r in read(PROOF/'contacts.json')}
    delivery_module.CACHE.mkdir(exist_ok=True)
    delivery_module.DEST.mkdir(exist_ok=True)
    frames = [f for f in FRAMES if not partial or ((STORE/f'frames/{f:04}.json').is_file()
              and not (STORE/f'checks/{f:04}.json').is_file())]
    if frames:
        delivery_module.positions()

    def frame(f):
        return matching(f,delivery_module.frame(f,geometry[f],poses[f]))

    with ThreadPoolExecutor(2) as workers:
        rows = list(workers.map(frame,frames))
    if not partial:
        delivery_module.validate(rows,poses)
        reference()
    print('VERIFIED',len(frames),'Cloth02 撮影票・原画・前景・接触',flush=True)


if __name__ == '__main__':
    main()
