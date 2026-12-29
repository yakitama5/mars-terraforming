"""撮影と検査を突き合わせ、審査に使える同一版のファイルを一覧化する。"""
from project03 import *
from collections import Counter
import shutil

def verify_movie(take):
    qa=take/'qa'
    info=read(take/'movie.json')
    cfg=approve(take)
    track=read(qa/'capture.json')
    frames=[r for r in track['records']if r['group']=='frames']
    decoded=read(qa/'decoded.json')
    assert info['fps']==30 and info['count']==info['unique']==len(decoded)==len(frames)==N
    assert info['size']==cfg['resolution'] and info['duration_s']==N/30 and info['pts_contiguous']
    assert info['sha256']==sha(take/info['mp4'])==read(qa/'timed.json')['sha']
    assert info['capture_sha256']==sha(qa/'capture.json')
    assert info['decode_sha256']==sha(qa/'decoded.json')
    assert (qa/'decode.framemd5').read_text()==(qa/'timed.framemd5').read_text()
    assert track['settings']==sha(take/'settings.json') and track['log']==sha(take/'still03.log')
    summaries=read(qa/'poses.json')['summary']
    assert summaries['compared']==91
    checkpoints=[]
    for i,(im,row)in enumerate(zip(decoded,frames)):
        f=i+1
        base=take/f'frames/{f:04}.png'
        rgba=take/f'decoded/{i:04}.png'
        assert row['f']==im['frame']==f and i==im['decoded'] and im['time_s']==i/30
        assert sha(base)==row['sha256'] and sha(base.with_suffix('.json'))==row['metadata_sha']
        assert hashlib.sha256(Image.open(rgba).convert('RGB').tobytes()).hexdigest()==im['rgb_sha256']
        checkpoints.append(dict(G=f+1116,k=i,F=f,seconds=row['seconds'],source=row['sha256'],metadata=row['metadata_sha'],
              decoded=sha(rgba),sha_rgb=im['rgb_sha256'],center=im['time_s'],PTS=im['pts'],global_time=(f+1115)/30))
    dump(qa/'checksums.json',checkpoints)
    edge=read(qa/'edge.json')
    assert edge['raw_yuv_exact'] and edge['unique']==30 and sha(qa/'edge.mp4')==edge['sha256']
    assert edge['current']==info['sha256']
    continuity=read(qa/'continuity.json')
    assert continuity['samples']==241 and continuity['corrected_C1'] and continuity['min_dot']>0
    assert continuity['recorded_pair_delta']['velocity_world_m_s']<.02
    assert read(qa/'same_time.json')['all_pose_fields_equal']
    if take.name.startswith('preview'):
        cal=take.with_name(take.name+'_tests')
        control=read(qa/'control.json')
        assert control['log']==sha(cal/'calibration03.log') and len(control['files'])==26
        for row in control['files']:
            p=cal/row['variant']/f"{row['f']:04}.png"
            assert row['sha']==sha(p) and row['metadata']==sha(p.with_suffix('.json'))
        assert len(read(qa/'limb.json')['rows'])==246
    assert len(read(qa/'cast.json')['rows'])==100
    assert len(read(qa/'timing.json')['records'])==N
    assert len(read(qa/'pull.json')['decoded']['rows'])==16
    assert len(list((qa/'sheets').glob('*.png')))==30
    assert len(list((take/'decoded').glob('*.png')))==300
    scripts=[*LOCAL.glob('*.py'),LOCAL/'preview01.sh',*map(Path,[movie.__file__,replay.__file__,preview_checks.__file__])]
    docs=[take/'settings.json',take/'shared.json',take/'movie.json',take/info['mp4'],take/'still03.log',*sorted((take/'zero').glob('*')),
          STILL/'qa/manifest.json',SURVEY/'trace.json',SURVEY/'controls.json',SURVEY/'metrics.json',*SURVEY.glob('*.png'),
          PAST/'qa/handles.json',PAST/'handoff.json',BANK/'summary.json',BANK/'limb_report.json',BANK/'water.json',BANK/'veil.json',
          BANK/'wind_check.json',BANK/'parallax.png',BANK/'clouds.json']
    out=qa/'validation.json'
    files={str(p.relative_to(BASE)):sha(p)for p in sorted(set(scripts+docs+list(qa.rglob('*'))))if p!=out and p.is_file()}
    dump(out,dict(info=info,files=files,ffmpeg=sha(Path(FF)),blender=cfg['blender'],epochs=checkpoints[-1],
                  domains=dict(outputs=len(frames),decoded=len(decoded),metrics=track['summary'],clips=2),control='source and decoded',
                  limitations=['有人実時間通覧は未実施','Scene 4 との接続未検査','前作試写末尾は本番の実接線補正前']))
    print('VERIFIED',len(files),sha(out),flush=True)
if __name__=='__main__':verify_movie(CACHE/sys.argv[1])
