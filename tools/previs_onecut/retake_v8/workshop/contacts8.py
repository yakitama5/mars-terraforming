"""室内だけを組み、支持・離手・把持・筆記のシャッター前後を中央の露光と別に検査する。"""
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library8 import OUT, SEVEN, ENTRY, EXIT, ref, sha, load, write
from relay8 import cloth_response
from lens_probe import inspect_rig, np, head, pose, skin_bounce, fingers, soft_light
from knuckle40 import audit
from leadmark import current


def check(env):
    start = time.monotonic()
    shot = env.shot
    head.install(shot)
    pose.apply(shot)
    skin_bounce.install(shot)
    soft_light.textile.amount = cloth_response
    trees = soft_light.install(shot)
    original = SEVEN/'workshop/Cradle01'
    proof = load(original/'proof.json')
    assert all(sha(original/key)==sig for key,sig in proof['checks'].items())
    releases = load(original/'proof3/subframe.json')['additional']
    comparison = {r['frame']:r for r in releases}
    samples = set(range(ENTRY,EXIT+1)) | set(comparison)
    for a,b in ((178,207),(266,311)):
        samples.update(k/4 for k in range(a*4,b*4+1) if k%4)
    rows = []
    exceptions = []
    previous = None
    for t in sorted(samples):
        env.at(t)
        result = fingers.measure(shot)
        try:
            audit.verify(result)
        except AssertionError:
            exceptions.append(dict(time=t,actual=result))
        if t in comparison:
            # 旧測定では折り返しの頂点順が違う。変形した体と筆記具の署名、接触値を比較。
            old = comparison[t]
            for key in ('body','pen','rule'):
                assert result['sha256'][key]==old['sha256'][key],(t,key)
            assert all(old[k]==result[k] for k in result if k!='sha256')
        else:
            if isinstance(t,int):
                old = load(ref(t)/f'frames/{t:04}.json')
                assert result==old['knuckle40'],t
                assert current(shot,t)==old['graphite'],t
        mesh = env.body.evaluated_get(shot.office.depsgraph).data
        level = [next(n.outputs[0].default_value for n in tree.nodes if n.label=='C7 exposure')
                 for tree in trees]
        assert max(level)==min(level) and 0.<=min(level)<=1.
        if 59<=t<=337:
            assert level[0]==1.
        if t>=368:
            assert level[0]==0.
        crease = fingers.read(mesh,'C7 valley')
        assert np.isfinite(crease).all()
        uv = fingers.read(mesh,'NB rest')
        if previous is not None:
            assert np.array_equal(previous,uv)
        previous = uv
        record = dict(time=t,level=level[0],contacts=result['contacts'],linen=result['linen'],
                      desk_mm=result['desk_mm'],flips=result['flips'])
        if 270<=t<=307:
            record['tip'] = current(shot,t)
        if 307<t<=308:
            # 接触の149標本より先も線は半コマだけ伸びる。終点と接触検査を分ける。
            record['end_length_mm'] = current(shot,t)['millimetres']
        rows.append(record)
        if len(rows)%30==0:
            print('PROGRESS 手と図面',t,len(rows),len(exceptions),flush=True)
    end = [r['end_length_mm'] for r in rows if 'end_length_mm' in r]
    assert len(end)==4 and end[0]<end[1]==end[2]==end[3] and abs(end[1]-158.2)<.00001
    write(OUT/'contacts.json',dict(seconds=time.monotonic()-start,subframe_reference=len(releases),
                         total=len(rows),exceptions=exceptions,series=rows))
    assert not exceptions,(len(exceptions),exceptions[0])
    print('VERIFIED 接触点',len(rows),flush=True)


if __name__=='__main__':
    inspect_rig.OUT = OUT
    inspect_rig.assemble(check)
