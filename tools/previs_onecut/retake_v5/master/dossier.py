"""原音だけを別ディレクトリに複製し、加工・配置・合成をオフラインで再演する。"""
import shutil
from tempfile import TemporaryDirectory

from stems import *


def recover(out, meta, office):
    sys.path.insert(0, str(CUETABLE.parent))
    import studio

    # 撮影の台帳、原音と無音版は読み取り専用。出力先は全て別にする。
    studio.CACHE = out / 'sfx_cache'
    studio.CACHE.mkdir()
    studio.MANIFEST = studio.CACHE / MANIFEST.name
    studio.CFG = out / CUETABLE.name
    studio.D = out
    studio.DST = out / SOUND.name
    studio.m = {k: v for k, v in meta.items() if v['provider'] == 'freesound'}
    assert len(studio.m) and len(studio.m) < len(meta)
    for item in studio.m.values():
        path = sfx_cli.wav_path(MANIFEST.parent, item)
        shutil.copyfile(path, studio.CACHE / path.name)
        assert not sfx_cli.problem(studio.CACHE, item)
    for k, item in meta.items():
        if k in studio.m:
            continue
        e = item['edit']
        assert item['source_cues'] == [e['source']]
        assert e['source_sha'] == meta[e['source']]['sha256']
        cue = studio.derive(e['source'], e['offset_sec'], e['rate'], e['samples'] / RATE,
                            e['hp'], e['lp'], e['trigger'], archive=e)
        assert cue == k and studio.m[k] == item, k
    studio.build()
    assert read(studio.MANIFEST) == meta
    rebuilt = read(studio.CFG)
    rebuilt['output_path'] = read(CUETABLE)['output_path']
    assert rebuilt == read(CUETABLE)
    assert read(out / 'anchors.json') == read(office / 'anchors.json')
    assert sha(out / 'master.wav') == sha(office / 'master.wav')
    assert sha(studio.DST) == sha(SOUND)
    return dict(pcm=sha(office / 'master.wav'), movie=sha(studio.DST),
                edits=sum('edit' in v for v in meta.values()), total=len(meta),
                events=len(rebuilt['cues']), cues=sha(CUETABLE), manifest=sha(MANIFEST))


def collect(index):
    before('D')
    wd = book('D', index)
    assert not (wd / 'submission.json').exists()
    meta = read(MANIFEST)
    # CLI の監査対象外になりうる、台帳にない音声も検出。
    actual = {p.name for p in MANIFEST.parent.glob('*.wav')}
    wanted = {m['cache_key'] + '.wav' for m in meta.values()}
    assert actual == wanted and len(actual) == len(meta)
    assert all(sfx_cli.cc0(m['license']) and m['commercial_ok']
               and not m['commercial_review_required'] for m in meta.values())
    with TemporaryDirectory(prefix='dear-mars-audio-') as scratch:
        report = recover(Path(scratch), meta, wd / 'studio')
    stems = read(wd / 'sound/stems.json')
    assert not stems['issues'] and stems['movie'] == report['movie']
    assert abs(stems['sum_check']['gain'] - 1) < 1e-6
    assert stems['sum_check']['residual_peak'] < 1e-6
    assert read(wd / 'masters.json')['sfx']['sha256'] == report['movie']
    capture = wd / 'input'
    inputs = {}
    for p in sorted(CUETABLE.parent.rglob('*')):
        if p.is_file() and p.suffix in ('.py', '.md', '.txt', '.json'):
            rel = p.relative_to(CUETABLE.parent)
            dst = capture / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
            inputs[str(rel)] = sha(dst)
    # 旧ミックスを残すため、再審査時に上書きされる本番ファイルと切り離す。
    copy = wd / SOUND.name
    shutil.copyfile(SOUND, copy)
    assert sha(copy) == report['movie']
    save(wd / 'recovery.json', dict(**report, inputs=inputs, test=sha(Path(__file__))))
    print('複製した原音から同一ファイルを復元', report, flush=True)


if __name__ == '__main__':
    collect(sys.argv[1])
