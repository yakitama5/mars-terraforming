"""Mac上の直列実行。python3 v3/run.py scene01 preview p01 all"""
from pathlib import Path
import fcntl
import subprocess
import sys
import re
import hashlib
import json

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/'assets/v2_gallery_models/_pipeline_runs'
OUT = BASE/'v3'
BLENDER = '/Applications/Blender.app/Contents/MacOS/Blender'


def dimensions(mode,height=None):
    if mode=='preview':
        if height not in (None,'480'):
            raise ValueError(height)
        return 854,480
    if mode not in ('keys','inspect','limbs','final') or height not in (None,'720','1440'):
        raise ValueError((mode,height))
    return (2560,1440) if height=='1440' else (1280,720)


def check_reviewed(folder,source,mode):
    import release
    conf=json.loads((folder/'settings.json').read_text())
    if conf['mode']!=mode or conf['fps']!=30 or conf['shutter']!=.5:
        raise ValueError('審査テイクの撮影条件と一致しない')
    for path,claimed in [(source,conf['source'])]+[(HERE/k,v) for k,v in conf['scripts'].items()]:
        with path.open('rb') as fd:
            digest=hashlib.sha256()
            for block in iter(lambda:fd.read(2048*1024),b''):
                digest.update(block)
        if digest.hexdigest()!=claimed:
            raise ValueError('審査後に入力または実装が変化 '+path.name)
    for name,sha in conf.get('dependencies',{}).items():
        if release.digest(HERE.parent/name)!=sha:
            raise ValueError('審査後にテクスチャまたは引き渡しが変化 '+name)
    if 'source_scene' in conf:
        if source.stem!='scene%02d'%conf['source_scene']:
            raise ValueError('原本と審査対象が異なる')
        release.prove(folder,mode)
    if source.stem=='scene02':
        check_performance(folder,mode)
        if 'rail.py' in conf['scripts']:
            rail=json.loads((folder/'camera_exit.json').read_text())
            if rail['verdict']!='PASS' or rail['errors'] or rail['exposure']!=[717.75,718.25]:
                raise ValueError('最後の露光が未検証またはカメラの急減速')
            field=json.loads((folder/'field_exit.json').read_text())
            if len(field['clocks'])!=30 or field['max_clock_difference']>.001:
                raise ValueError('草の時間が一致しない')
            from pickup import logs
            logs(folder,sorted(folder.glob('0???.png')))
            if mode=='preview':
                check_chase(folder)


def check_chase(folder):
    """奇数コマの通し試写と、終端まで毎コマ撮影した追走を別々に検査。"""
    for suffix,frames,rate in [('',range(1,719,2),15),('_chase30',range(657,719),30)]:
        path=folder.parent/(folder.name+suffix)
        report=json.loads((path/'motion_metrics.json').read_text())
        movie=path.with_suffix('.mp4')
        if (report['mp4']!=movie.name or hashlib.sha256(movie.read_bytes()).hexdigest()!=report['sha256']
                or report['fps']!=rate or report['size']!=[854,480] or not report['pts_contiguous']
                or report['frames']!=len(frames) or report['unique']!=len(frames)
                or [r['source'] for r in report['luma']]!=list(frames)):
            raise ValueError('試写のフレームと復号記録が不一致 '+path.name)
        if suffix:
            if (report['source_take']!=folder.name or
                    [r['frame'] for r in report['source']]!=list(frames)):
                raise ValueError('追走の出所が異なる')
            for row in report['source']:
                png=folder/('%04d.png'%row['frame'])
                if row['sha256']!=hashlib.sha256(png.read_bytes()).hexdigest():
                    raise ValueError('追走の原画を変更 '+png.name)
            samples=json.loads((path/'shaft_contrast.json').read_text())['samples']
            if [(r['frame'],r['actor']) for r in samples]!=[(f,a) for f in frames for a in 'ABC']:
                raise ValueError('槍の明暗差が未計測')


def check_performance(folder,mode):
    def read(name):
        return json.loads((folder/(name+'.json')).read_text())
    for name in ('column_check','acting','skin_motion','field_light'):
        result=read(name)
        if result.get('verdict')!='PASS' or result.get('errors'):
            raise ValueError('未解決の検査 '+name)
    acting=read('acting')
    if max(acting[k][0] for k in ('contact_mm_frame_leg','pivot_xy_range_mm_start_leg'))>=.044:
        raise ValueError('足裏の移動')
    if set(acting['wrists'])!={'AL','AR','BR','CL'} or acting['wrists']['CL']['max_deg_frame'][0]>30:
        raise ValueError('手首の検査')
    data=read('skin_motion')['global_stats']
    wrist=data['left_wrist']
    if (data['samples']!=629 or data['hits'] or wrist['samples']!=805
            or any(wrist['intersections'].values())):
        raise ValueError('変形後の皮膚の検査')
    shots=read('field_light')['rows']
    required={341,361,553,565,703,707}
    if mode in ('keys','final'):
        required.update((400,718))
    if {r['frame'] for r in shots}!=required:
        raise ValueError('草の光の検査に欠測')
    for row in shots:
        path=folder/('%04d.png'%row['frame'])
        if not row['ok'] or hashlib.sha256(path.read_bytes()).hexdigest()!=row['sample']['sha256']:
            raise ValueError('照明を審査した原画と不一致')


def retain_order(path,previous):
    """検査に合格した収録の再開時、集合由来の辞書の列挙順だけが変わったら元の順を保つ。"""
    if previous is None:
        return
    current=path.read_bytes()
    if previous==current:
        return
    def canonical(data):
        return json.dumps(json.loads(data),sort_keys=True,allow_nan=False)
    if canonical(previous)!=canonical(current):
        raise ValueError('同じ撮影条件で終端状態が変化した '+str(path))
    temp=path.with_suffix('.prior')
    temp.write_bytes(previous)
    temp.replace(path)


def execute(scene, mode, name, frames, height=None):
    size=dimensions(mode,height)
    if not re.fullmatch(r'scene0[1-7]',scene) or not re.fullmatch(r'[a-z0-9_]+',name):
        raise ValueError((scene,name))
    source = BASE/scene/'colab_bundle'/f'{scene}.blend'
    if mode in ('preview','final'):
        from validate import verify
        stages=('stills',) if mode=='preview' else ('stills','motion')
        review=json.loads((HERE/scene/'review.json').read_text())
        verify(review,stages)
        approved=review[stages[-1]][-1].get('approved_take')
        if approved:
            check_reviewed(OUT/approved,source,'keys' if mode=='preview' else 'preview')
    OUT.mkdir(exist_ok=True)
    folder = OUT/name
    with (OUT/'render.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        end_state=folder/'end_state.json'
        previous=end_state.read_bytes() if end_state.is_file() and mode=='final' else None
        entry='render.py' if scene in ('scene01','scene02') else 'stage.py'
        if scene=='scene05' and mode=='inspect' and name.startswith('s05_macro_lens'):
            entry='inspection05.py'
        if scene=='scene05' and mode=='inspect' and name.startswith('s05_macro_inboard'):
            entry='inboard05.py'
        if scene=='scene05' and mode=='inspect' and name.startswith('s05_lights'):
            entry='light_probe05.py'
        if scene=='scene06' and mode=='inspect' and name.startswith('s06_macro'):
            entry='probe06.py'
        if scene=='scene07' and mode=='inspect' and name.startswith('s07_solar'):
            entry='probe07.py'
        cmd = [BLENDER,'--factory-startup','-b',source,'--debug-cycles','--python-exit-code','1',
               '-P',HERE/entry,'--',mode,folder,frames,str(size[1]),'--cycles-device','METAL']
        flags = set()
        check_lights=scene=='scene05' and mode in ('keys','preview','final')
        emission=[]
        with (OUT/f'{name}.log').open('a') as log:
            with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True) as proc:
                for line in proc.stdout:
                    log.write(line)
                    if check_lights and ('Number of lights sent' in line or 'Use light ' in line):
                        emission.append(line)
                    for label in ('Path tracing on:', 'Denoising on:'):
                        if label in line:
                            if '(Metal)' not in line or 'Apple M5 Pro' not in line:
                                proc.terminate()
                                raise RuntimeError(line)
                            flags.add(label)
                    if line.startswith('FRAME_DONE'):
                        log.flush()
                        if check_lights:
                            from emitter_log import light_counts
                            try:
                                light_counts([*emission,line])
                            except ValueError:
                                proc.terminate()
                                raise
                            emission.clear()
                        if len(flags)!=2:
                            proc.terminate()
                            raise RuntimeError('Metalの利用を確認できません')
                        flags.clear()
                        # カリングの全オブジェクト名はディスクのログと原画別JSONに保持。
                        print(line.partition("'hidden':")[0].strip(),flush=True)
            if proc.returncode:
                raise RuntimeError(log.name)
            retain_order(end_state,previous)


def prepare_chase(name):
    if not re.fullmatch(r'walk03[a-z0-9_]+',name):
        raise ValueError(name)
    with (OUT/'render.lock').open('a') as lock, (OUT/f'{name}.log').open('x') as log:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        subprocess.run([BLENDER,'--factory-startup','-b',BASE/'scene02/colab_bundle/scene02.blend',
            '--python-exit-code','1','-P',HERE/'running_bank.py','--','--cycles-device','METAL'],
            stdout=log,stderr=subprocess.STDOUT,check=True)


if __name__ == '__main__':
    if sys.argv[1:3]==['scene03','prepare']:
        prepare_chase(*sys.argv[3:])
    else:
        execute(*sys.argv[1:])
