"""露光なしで、シャッター内を含む284時点の演技と素材座標の連続性を調べる。"""
from pathlib import Path
import hashlib
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent/'cradle')]
from cloth_config import STORE, ORIGINAL, read, write, sha
from scan import inspect_rig, np, head, pose, skin_bounce, fields, fingers
from knuckle40 import audit
import textile


def verify(env):
    assert '-t' not in sys.argv and '--threads' not in sys.argv
    shot = env.shot
    head.install(shot)
    pose.apply(shot)
    skin_bounce.install(shot)
    hair = shot.sc.objects['Brushed hair']
    fibre = fingers.read(hair.data, 'position')
    trees = textile.install(shot)
    assert np.array_equal(fibre, fingers.read(hair.data, 'position'))

    root = ORIGINAL/'proof3'
    direct = {r['frame']:r for r in read(root/'automatic.json')}
    extra = {r['frame']:r for r in read(root/'subframe.json')['additional']}
    fixed = {r['frame']:r['geometry'] for r in read(root/'arm.json') if 'geometry' in r}
    assert set(direct)==set(fixed)
    with np.load(root/'order.npz') as data:
        order = {k:data[k] for k in ('band','linen')}
    assert not set(direct)&set(extra)
    prior = direct | extra
    assert len(prior)==284 and len(direct)==133
    poses = {r['frame']:r for r in read(root/'contacts.json')}
    assert set(prior)==set(poses)
    pivot = previous = None
    controls = []
    samples, recovered = [], []
    for i, f in enumerate(sorted(prior)):
        env.at(f)
        record = fingers.measure(shot)
        audit.verify(record)
        old = prior[f]
        if f in direct:
            assert record == old == read(ORIGINAL/f'frames/{int(f):04}.json')['knuckle40']
        else:
            for key in ('body','pen','rule'):
                assert record['sha256'][key] == old['sha256'][key], (f,key)
            assert all(record[k] == old[k] for k in record if k != 'sha256')
        # 旧検査の5スレッド時の袖口の頂点列を、保存済みの左右別の対応から復元。
        # 露光用の変形や自動スレッド時の幾何署名はそのまま残す。
        match = dict(record['sha256'])
        for k, obj in (('band',fingers.BAND), ('linen',fingers.LEFT)):
            ob = env.sc.objects[obj].evaluated_get(shot.office.depsgraph)
            raw = fingers.read(ob.data, 'position')
            matrix = np.array(ob.matrix_world).tobytes()
            match[k] = hashlib.sha256(raw[order[k]].tobytes()+matrix).hexdigest()
        assert match == fixed.get(f,old)['sha256'], f
        recovered.append(dict(frame=f, sha256=match))
        assert abs(record['contacts']['chin']['after']-min(v[0] for v in poses[f]['gaps'].values())) < .02
        for key in ('chin','pen','rule','band'):
            assert record['contacts'][key]['hits_after'] == 0
        mesh = env.body.evaluated_get(shot.office.depsgraph).data
        attrs = fields(mesh, 'Cuff weave', 'Portrait head', 'K40 skin', 'NB rest',
                       'S04_HairZone', 'S04_HairDepth', 'S04_Tzone')
        if pivot is None:
            pivot = attrs
            mask = pivot['Cuff weave']>.51
            assert not np.any(mask & (pivot['K40 skin'] > 0.))
            assert not np.any((pivot['Portrait head']>.58) & (pivot['K40 skin']>0.))
        assert all(np.array_equal(v, pivot[k]) for k,v in attrs.items()), f
        valley = fingers.read(mesh, 'C7 valley')[mask]
        assert np.isfinite(valley).all()
        x = np.clip((valley+.34)/2.53, 0., 1.)
        response = .213*x*x*x*(x*(x*6.-15.)+10.)
        levels = [next(n.outputs[0].default_value for n in tree.nodes if n.label=='C7 exposure')
                  for tree in trees]
        assert min(levels)==max(levels) and 0.<=levels[0]<=1.
        if 59 <= f <= 161:
            assert levels[0] == 1.
        if f <= 45 or f >= 176:
            assert levels[0] == 0.
        q = [0.,0.] if previous is None else np.percentile(np.abs(response-previous),[99,100]).tolist()
        previous = response
        controls.append(dict(frame=f, level=levels[0], delta99=q[0], deltaMax=q[1],
                             sleeve_order=old['sha256']==record['sha256']))
        samples.append(record)
        if i%25==0:
            print('VERIFIED', i+1, f, q, flush=True)
    levels = [r['level'] for r in controls]
    assert np.all(np.diff(levels[:levels.index(1.)+1])>=0.)
    assert np.all(np.diff(levels[levels.index(1.):])<=0.)
    write(STORE/'samples.json', samples)
    write(STORE/'order.json', recovered)
    out = dict(base=sha(ORIGINAL/'proof.json'), shader=sha(HERE/'textile.py'),
               measurement=sha(STORE/'samples.json'), vertices=len(pivot['NB rest']),
               order=sha(root/'order.npz'), fixed=sha(STORE/'order.json'), fixed_samples=len(recovered),
               static_fibres=len(fibre), controls=controls,
               signature_matches=sum(v['sleeve_order'] for v in controls),
               max_delta99=max(v['delta99'] for v in controls),
               max_delta=max(v['deltaMax'] for v in controls))
    write(STORE/'continuity.json', out)
    print('VERIFIED sequence', len(samples), out['signature_matches'], out['max_delta99'], out['max_delta'], flush=True)


if __name__ == '__main__':
    inspect_rig.OUT = STORE
    inspect_rig.assemble(verify)
