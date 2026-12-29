"""V7の展開済み復元資料、連番原画、上映ファイルの照合。検査だけならPython標準ライブラリで動く。"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import re
import subprocess
import tempfile

RECOVERY='Dear_Mars_v7_recovery'
ORIGINALS='Dear_Mars_v7_originals'
FILM='Dear_Mars_720p30_mb_v7_sfx.mp4'


def check(test,reason):
    if not test:
        raise ValueError(reason)


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as src:
        for block in iter(lambda:src.read(2**20),b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def verify(path):
    ledger=path/'SHA256SUMS.txt'
    check(path.is_dir() and not path.is_symlink(),f'展開先がありません {path}')
    check(ledger.is_file() and not ledger.is_symlink(),f'台帳がありません {ledger}')
    files={}
    for i,line in enumerate(ledger.read_text(encoding='utf-8').splitlines(),1):
        sha,gap,name=line.partition('  ')
        leaf=PurePosixPath(name)
        check(re.fullmatch('[0-9a-f]{64}',sha) and gap== '  ' and name not in files,
              f'{ledger} の {i} 行目が不正です')
        check(leaf.parts and not leaf.is_absolute() and name==leaf.as_posix() and
              not any(k.startswith('.') for k in leaf.parts) and '\\' not in name and ':' not in name,
              f'不正な相対パス {name}')
        src=path
        for part in leaf.parts:
            src=src/part
            check(not src.is_symlink(),f'リンクは使えません {src}')
        check(src.is_file() and sha==digest(src),f'不一致 {src}')
        files[name]=sha
    check(files,f'台帳が空です {ledger}')
    print(path.name,len(files),'件一致')
    return files


def screenings(home,entries,report):
    """同じ上映ファイルに対して出た審査記録と比較画像だけを採用する。"""
    film=report['film']
    contact=read(home/'records/contact.json')
    timing=read(home/'records/timing.json')
    check(contact['film']==timing['movie']==film and timing['count']==3200,'試写した版が違います')
    pages=contact['pages']
    check(pages and all(entries.get(f'review/{key}.png')==sha for key,sha in pages.items()),
          '比較画像に欠落か相違があります')
    if not report.get('approval'):
        return
    check(entries.get('review/approval.json')==report['approval'],'審査票が一致しません')
    result=read(home/'review/approval.json')
    check(result['film']==film and result['contact']==entries['records/contact.json'] and
          result['timing']==entries['records/timing.json'],'審査対象が違います')
    expected={'Chin','Fire','Flight','Soil','Orbit','Look','Joins'}
    check(set(result['checks'])==expected,'7項目の審査票を確認してください')
    seen=set()
    for name,row in result['checks'].items():
        key=f'review/brief-{name}.json'
        check(row['result']=='PASS' and entries.get(key)==row['summary_sha'] and
              read(home/key)['movie']==film, f'審査記録の相違 {name}')
        seen.update(row['pages'])
    check(seen==set(pages),'審査票と比較画像の範囲が違います')
    if 'additional' in result:
        extra=result['additional']
        check(entries.get('review/details.json')==extra['detail'] and
              entries.get('review/steps.json')==extra['summary'],'追加審査資料が違います')
        check(extra['result']=='PASS' and set(extra['pages'])=={'Grain','Cuts','Steps'} and
              all(entries.get(f'review/{key}.png')==sha for key,sha in extra['pages'].items()),
              '追加比較画像に欠落か相違があります')
        seen.update(extra['pages'])
    print('審査票7項目と比較画像',len(seen),'枚が上映版に一致しました')


def validate(home,originals=None,film=None):
    entries=verify(home)
    required={'projection.json','sound/master.m4a','sound/master.wav','records/frames.json',
              'records/order.json','records/qc.json','records/encoded.json','records/contact.json',
              'records/timing.json','records/clockcheck.json','records/scripts.sha256'}
    check(required<=set(entries),f'台帳に必要な資料がありません {sorted(required-set(entries))}')
    report=read(home/'projection.json')
    qc=read(home/'records/qc.json')
    encoded=read(home/'records/encoded.json')
    check(qc['film']==encoded['sha256']==report['film'] and qc['frames']==entries['records/frames.json']
          and encoded['order']==entries['records/order.json'],'映像とコマの記録が一致しません')
    screenings(home,entries,report)
    log=read(home/'records/frames.json')
    check(len(log)==report['frames']==3200 and report['fps']==30 and report['samples']==5120000,
          '上映尺が違います')
    check(entries['sound/master.m4a']==report['aac'],'AACが一致しません')
    check(entries['sound/master.wav']==report['pcm'],'PCMが一致しません')
    for g,row in enumerate(log,1):
        check(row['G']==g and row['PTS']==512*(g-1) and row['sample']==1600*(g-1),
              f'上映時計が一致しません G{g}')
    if film:
        check(film.is_file() and digest(film)==report['film'],f'本編が一致しません {film}')
        print('上映用ファイル一致',film.name)
    if originals:
        inventory=verify(originals)
        expected={f"plates/{r['G']:04}.png":r['source'] for r in log}
        check(inventory==expected,'復元資料と原画が異なる版です')
        print('3,200コマの現像原画が上映用の版と一致しました')
    return report


def encode(home,originals,dest):
    check(originals is not None,'再出力には原画が必要です')
    check(dest.suffix.lower()=='.mp4' and not dest.exists(),'保存先に未使用のMP4ファイル名を指定してください')
    flags=['ffmpeg','-v','error','-xerror','-n','-nostdin']
    clock=['-movflags','+faststart','-movie_timescale','48000','-video_track_timescale','15360']
    filters=('scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,'
             'setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709,'
             'setsar=ratio=11520/11520:max=10000')
    with tempfile.TemporaryDirectory() as scratch:
        video=Path(scratch)/'picture.mp4'
        subprocess.run([*flags,'-framerate','30','-start_number','1','-i',str(originals/'plates/%04d.png'),
            '-frames:v','3200','-vf',filters,'-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
            '-color_trc','iec61966-2-1','-an','-c:v','libx264','-preset','medium','-crf','8','-level:v','5.0',
            '-x264-params','keyint=120:scenecut=30:mbtree=0:ipratio=1.15:pbratio=1.08:aq-mode=3',
            '-maxrate','144M','-bufsize','165M',*clock,str(video)],check=True)
        subprocess.run([*flags,'-i',str(video),'-i',str(home/'sound/master.m4a'),'-map','0:v:0','-map','1:a:0',
                        '-c','copy','-map_metadata','-1',*clock,str(dest)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(dest)]))
    v,a=probe['streams']
    check(v['width']==1280 and v['height']==720 and v['nb_frames']=='3200' and v['start_pts']==0 and
          v['time_base']=='1/15360' and v['duration_ts']==3200*512,'映像時計を確認してください')
    check(a['start_pts']==0 and a['channels']==2 and a['sample_rate']=='48000' and
          a['time_base']=='1/48000' and a['duration_ts']==5120000,'音声時計を確認してください')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--home',type=Path,default=Path(__file__).resolve().parent)
    p.add_argument('--originals',type=Path)
    p.add_argument('--film',type=Path)
    p.add_argument('--encode',type=Path)
    args=p.parse_args()
    result=validate(args.home,args.originals,args.film)
    if args.encode:
        encode(args.home,args.originals,args.encode)
        exact=digest(args.encode)==result['film']
        print('再出力',args.encode,'全バイト一致' if exact else '尺は一致。エンコーダーや実行環境の差を確認してください')


if __name__=='__main__':
    main()
