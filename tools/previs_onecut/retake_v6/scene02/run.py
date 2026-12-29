"""serial.py の排他内で開始し、Metal実行の証拠を画像ごとに確認する。"""
import os
from pathlib import Path
import subprocess
import sys
import json
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
OLD=ROOT/'assets/v4_retake_assets/scene02'
OUT=ROOT/'assets/v6_retake_assets/scene02'


def run(take, selection, mode='preview', stages='1'):
    assert Path(os.environ['MARS_SERIAL_LOCK'])==OUT.parent/'cycles.lock'
    assert take.isidentifier() and mode in ('preview','final')
    if take in ('oat06','oat07'):
        from reed import choose
        log=[json.loads(line) for line in (OUT.parent/'cycles.lock').read_text().splitlines() if 'branch_fit.py' in line]
        assert log and log[-1]['event']=='end' and log[-1]['rc']==0, '直前の投影検査が未完了'
        (score,angle,path,rows),ranking=choose(SimpleNamespace(read=lambda p:json.loads(p.read_text())),OUT)
        pixels=[r['pixel']for r in rows if 'pixel' in r and 539<=r['frame']<=541]
        print('READY aim',angle,score,pixels,flush=True)
        assert len(pixels)==3 and all(302<x<399 and 111<y<325 for x,y in pixels),'空き領域を再検討'
        assert max(r['max_z'] for r in rows if r['frame']>=542)<.16
        assert any(r['before'] for r in rows) and not any(r['hits']for r in rows)
    if take=='oat09':
        import hashlib
        solver=Path(__file__).with_name('bedding.py')
        bed=json.loads((OUT/'branch03/support.json').read_text())
        pre=json.loads((OUT/'branch03/measured.json').read_text())
        assert hashlib.sha256(solver.read_bytes()).hexdigest()==bed['solver']
        assert all(not r['hits'] and r['ear_mm'][0]>.02 for r in bed['rows'])
        assert len(pre['rows'])==41 and all(not r['body_hits'] and not r['grass_hits'] and not r['hoof_hits'] for r in pre['rows'])
        assert all(r['contact_count']>=3 for r in pre['rows']if r['frame']>=543)
        print('READY supports',pre['setup']['patch_roots'],flush=True)
    if take=='oat08':
        prev=OUT/'branch02'
        jobs=[json.loads(line)for line in (OUT.parent/'cycles.lock').read_text().splitlines() if 'scene02/settle.py' in line]
        assert jobs and jobs[-1]['event']=='end' and jobs[-1]['rc']==0,'節の試算が未完了'
        score,file=json.loads((prev/'rank.json').read_text())[0]
        test=json.loads((prev/file).read_text())
        assert min(test['shutter_px'])>1 and test['rows'][-1]['max_z']<.16
        assert all(not r['hits']and r['ear_gap_mm']>0 for r in test['rows'])
        print('READY geometry',file,score,test['shutter_px'],flush=True)
    if take in ('cast01','cast02'):
        prev=OUT/('grip'+take[-2:])
        jobs=[json.loads(line) for line in (OUT.parent/'cycles.lock').read_text().splitlines() if json.dumps(prev.name) in line]
        assert jobs and jobs[-1]['event']=='end' and jobs[-1]['rc']==0, '握り検査が未完了'
        seq=json.loads((prev/'grip.json').read_text())
        assert not any(r['hits']for r in seq) and max(r['slip_mm'] for r in seq if r['frame']<=688)<.1
        assert len(list((prev/'views').glob('*.png')))==4
    if take in ('cast02','grip02'):
        seq=json.loads((OUT/f"wrist01/grip-{int(take=='cast02')}.json").read_text())
        assert len(seq)==160 and all(not r['hits'] and not r['opposed']['tip_hits']for r in seq)
        assert all(r['projected_palm_normal'][0]<0 and r['opposed']['thumb']['distance_mm']<.5 for r in seq if r['frame']<=685)
        if take=='cast02':
            held=[r for r in seq if 684.375<=r['frame']<=688]
            assert all(a['grip_mps']<b['grip_mps'] for a,b in zip(held,held[1:]))
            assert all(max(abs(x-y) for x,y in zip(held[0]['foot']['L'],r['foot']['L']))<.0005 for r in held)
    if take=='oat10':
        import hashlib
        root=Path(__file__).resolve().parent
        pre=OUT/'branch04'
        support=json.loads((pre/'support.json').read_text())
        assert support['solver']==hashlib.sha256((root/'lodgings.py').read_bytes()).hexdigest()
        assert support['plane']==hashlib.sha256((root.parent/'design/support_plane.py').read_bytes()).hexdigest()
        rows=json.loads((pre/'measured.json').read_text())['rows']
        info=json.loads((pre/'kernels.json').read_text())
        assert len(rows)==65 and info['hits']==0 and abs(info['peak']-544)<=.25
        assert all(not r['ear']['over'] and not r['ear']['under'] and min(r['ear_mm'])>.02 for r in rows)
        print('READY panicle',info['after'],info['peak'],flush=True)
    if take in ('cast03','grip03'):
        pre=OUT/('follow03' if take=='cast03' else 'carpus03')
        seq=json.loads((pre/'grip.json').read_text())
        assert len(seq)==160 and all(not r['hits'] and not r['opposed']['tip_hits'] for r in seq)
        assert max(r['slip_mm'] for r in seq if r['frame']<=688)<.1
        if take=='cast03':
            data=json.loads((pre/'qa/follow.json').read_text())
            arm=data['arm']['follow03']
            assert data['shaft_shift_mm']<.01 and arm['change_count']==1 and arm['advance_before_max_mm']>0.
            assert arm['min_speed_increase']>0 and min(data['foot']['after']['y_step_mm'])>0.
            print('READY recovery',arm['forward_mm'],arm['stretch_peak_at'],flush=True)
    folder=OUT/take
    folder.mkdir(exist_ok=True,parents=True)
    cmd=['/Applications/Blender.app/Contents/MacOS/Blender','--factory-startup','--disable-autoexec',
         '-b',OLD/'motion01/stage.blend','--debug-cycles','--python-exit-code','1','-P',
         Path(__file__).with_name('plate.py'),'--',folder,selection,mode,stages,'--cycles-device','METAL']
    with (folder/'cycles.log').open('a') as log:
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as p:
            flags=set()
            for line in p.stdout:
                log.write(line)
                for label in ('Path tracing on:', 'Denoising on:'):
                    if label in line:
                        if '(Metal)' not in line or 'Apple M5 Pro' not in line:
                            p.terminate()
                            raise RuntimeError(line)
                        flags.add(label)
                if line.startswith(('SHOT ','BEGIN_FRAME ','PAD ','READY ','CACHE ','REUSE ')):
                    log.flush()
                    print(line.strip(),flush=True)
                if line.startswith('SHOT '):
                    if len(flags)!=2:
                        p.terminate()
                        raise RuntimeError('Metal 実行記録不足')
                    flags.clear()
            if p.wait():raise RuntimeError(log.name)


if __name__=='__main__':run(*sys.argv[1:])
