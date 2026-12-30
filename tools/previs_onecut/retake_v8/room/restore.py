"""展開したV8復元資料内で実行できる、標準ライブラリだけの照合器。"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

COUNT = 3184
HEADS = [0,360,1084,1384,1933,2264,2624]
WAV = COUNT * 1600


def check(ok,message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as fp:
        for block in iter(lambda:fp.read(2**20),b''):
            h.update(block)
    return h.hexdigest()


def verify(root):
    sums = {}
    root = root.resolve()
    index = root/'SHA256SUMS.txt'
    check(index.is_file() and not index.is_symlink(),'展開した照合表を指定してください')
    for line in index.read_text(encoding='utf-8').splitlines():
        code,_,name = line.partition('  ')
        check(re.fullmatch('[a-f0-9]{64}',code) and name and name not in sums,'照合表の形式')
        local = root/name
        check(not Path(name).is_absolute() and local.resolve()==local and
              root in local.resolve().parents and local.is_file() and not local.is_symlink(),name)
        check(digest(local)==code,'照合値の不一致 '+name)
        sums[name] = code
    check(len(sums)>0,'照合項目がありません')
    return sums


def order(rows):
    check(len(rows)==COUNT,'コマ数が相違')
    check(len({r['source'] for r in rows})==COUNT,'原画の重複')
    for i,r in enumerate(rows):
        scene = sum(h<=i for h in HEADS)
        check((r['G'],r['scene'],r['F'],r['PTS'],r['sample'])==
              (i+1,scene,i-HEADS[scene-1]+1,i*512,i*1600),'上映番号または時刻 '+str(i+1))
    check([r['G'] for r in rows if r['capture'].get('pure')]==list(range(2262,2270)),'煙の尺')
    check([r['G'] for r in rows if r['peer'] is None]==list(range(2232,2262)),'追加の上昇')
    check(all(r['peer']==r['G'] for r in rows[:1933]),'設計図以前の比較位置')
    tower = [r['peer'] for r in rows[1933:1983]]
    check(tower[0]==1934 and tower[-1]==2029 and all(1<=b-a<=3 for a,b in zip(tower,tower[1:])),
          '周回の比較位置')
    for r in rows[1933:1982]:
        clock = r['capture']['clock']
        check(clock['G']==r['G'] and clock['F']==r['F'] and
              r['peer']==1933+clock['mechanical']==1933+round(clock['projected']),
              '周回中の露光と比較位置 '+str(r['G']))
    check(all(r['peer']==r['G']+46 for r in rows[1982:2231]),'点火と上昇の比較位置')
    check(all(r['peer']==r['G']+16 for r in rows[2261:]),'月面以降の比較位置')
    heights = [r['capture']['height'] for r in rows[2230:2261]]
    check(all(a<b for a,b in zip(heights,heights[1:])),'機体の位置が不連続')


def decoded(rows,frames):
    check(len(frames)==len(rows)==COUNT,'復号枚数')
    for raw,frame in zip(rows,frames):
        check(frame['frame']==raw['F'] and all(raw[key]==frame[key] for key in
            ('G','scene','peer','PTS','sample','source')),'原画と復号画の対応 '+str(raw['G']))
    for plane in ('yuv','luma','rgb'):
        check(len({frame[plane] for frame in frames})==COUNT,'復号画の重複 '+plane)


def radio(events):
    labels = ['five','four','three','two','one','ignition']
    check([r['word'] for r in events]==labels,'送話の語順')
    for i,r in enumerate(events):
        g = 1857+30*i
        check(r['G']==g and r['start_sample']<r['accent']<r['end_sample'],'声の位置')
        if i==5:
            check(r['accent']-r['start_sample']==5760,'点火前の母音')
        check(r['start_sample' if i<5 else 'accent']==1600*(g-1),'送話と点火の時刻')
    check(all(a['end_sample']<b['start_sample'] for a,b in zip(events,events[1:])),'声の重なり')


def decision(report,film):
    check(report['sha256']==film,'検品対象の相違')
    for key in ('codex','opus','lead'):
        result = report[key]
        check(result['sha256']==film and result['cuts']==['PASS']*7 and
              result['open']==result['new']==0 and result['complete'] is True,'最終判定 '+key)
        check(len(result['notes'])==7 and all(note.strip() for note in result['notes']),'判定の根拠 '+key)
    check(report['opus']['model']=='claude-opus-5-6','クロスレビューの記録')
    bridges = report['opus']['bridge_notes']
    check(report['opus']['bridges']==['PASS']*7 and len(bridges)==7 and all(note.strip() for note in bridges),
          '各章のつなぎの判定')


def reviewed(report,book,manifest):
    check(report['source']==manifest['take'] and report['reference']==manifest['reference'],'試写版か比較元の相違')
    prefix = 'review/evidence/'
    files = {k[len(prefix):]:v for k,v in book.items() if k.startswith(prefix)}
    check(files==report['evidence'],'審査時と復元後の検品資料の相違')
    scopes = report['opus']['files']
    check(len(scopes)==8 and {key for scope in scopes for key in scope}==set(files),'検品資料の確認範囲')
    for i,items in enumerate(scopes):
        needed = {'screening.txt','waveform.png'}
        if i:
            needed.update([f'cut{i}.txt',f'trace{i}.png'])
        else:
            needed.update(f'trace{k}.png' for k in range(1,8))
        check(needed<=set(items) and len(set(items))==len(items),'検査票と波形の取り違え '+str(i))


def coverage(report,boards):
    """各章の審査資料に旧・新の全コマが揃い、つなぎの回に章境界が入ったことを照合。"""
    check(boards['movies']=={'7':report['reference'],'8':report['sha256']},'比較に使用した映像')
    panels = boards['tables']
    scopes = report['opus']['files']
    for name,table in panels.items():
        check(report['evidence'].get(name)==table['sha256'],'検品用画像の相違 '+name)
    for version,prefix,stops in [(7,'old',[0,360,1084,1384,1933,2280,2640,3200]),
                                 (8,'roll',HEADS+[COUNT])]:
        check(boards['reviewed'][str(version)]==stops[-1],'検査したコマ数')
        for i,(a,b) in enumerate(zip(stops,stops[1:]),1):
            frames = [row for key in sorted(scopes[i]) if key.startswith(f'{prefix}{i}_')
                      for row in panels[key]['frames']]
            check(frames==[[version,g] for g in range(a+1,b+1)],'章別の連続画像 '+prefix+str(i))
    for i in range(1,8):
        for kind in ['pair','detail','run']:
            label = f'{kind}{i}_'
            group = {name for name in panels if name.startswith(label)}
            check(group and group<=set(scopes[i]),'章別の検査範囲 '+label)
            if kind=='pair':
                check(group<=set(scopes[0]),'つなぎの比較画像 '+label)
        if i<7:
            last = HEADS[i]
            check(any([8,last] in panels[key]['frames'] and [8,last+1] in panels[key]['frames']
                      for key in scopes[0] if key.startswith(f'run{i}_v8_')),'章境界 '+str(i))


def clip_alignment(report,records,film):
    """同じ本編から切り出した抜粋の全コマと、両チャンネルの試聴位置を照合。"""
    clips = report['clips']
    check(report['film']==film and len(clips)==len(records)==4,'抜粋の本編または本数')
    check(len({r['file'] for r in records})==4,'抜粋の重複')
    for clip,rec in zip(clips,records):
        name = rec['file']
        a,b = rec['first'],rec['last']
        check(clip['file']==name and clip['sha256']==rec['sha256'],'抜粋の照合値 '+name)
        check(1<a<=b<COUNT and rec['frames']==b-a+1 and
              (rec['start'],rec['stop'])==((a-1)*1600,b*1600),'抜粋の範囲 '+name)
        check([p['G'] for p in clip['frames']]==list(range(a,b+1)) and
              all(p['margin']>0 for p in clip['frames']),'抜粋のコマ対応 '+name)
        end = rec['stop']-rec['start']-12000
        offsets = sorted(set(range(0,end,24000))|{end})
        check([(p['offset'],p['channel']) for p in clip['windows']]==
              [(s,ch) for s in offsets for ch in (0,1)] and
              all(p['lag']==0 and .99<p['correlation']<=1 for p in clip['windows']),'抜粋の同期 '+name)


def placements(rows,cues):
    check(len(rows)==199 and [r['event'] for r in rows]==cues,'効果音の配置')
    positions = {}
    for row in rows:
        cue = row['event']
        start = (cue['frame']-1)*1600
        finish = start+round(cue['duration_sec']*48000)
        check(row['start_sample']==start and 0<=start<finish<=WAV,'効果音の時刻 '+cue['label'])
        positions.setdefault(cue['label'],[]).append(cue['frame'])
    for label,frames in [('槍の振り抜き',[1046]),('槍の風切り',[1048]),
                         ('定規の滑り',[1575,1695]),('定規の止まり',[1603,1765]),
                         ('放水の噴射',[1967]),('水の打ち付け',[1983]),('中央点火の衝撃',[2007]),
                         ('ホールド解除',[2133]),('ヘルメットの吸気へ',[2255]),
                         ('ヘルメットの呼吸',[2265]),('竿が刺さる振動',[2358]),
                         ('旗竿を押し込む振動',[2389])]:
        check(positions.get(label)==frames,'画と音の対応 '+label)


def validate(home,originals=None,film=None):
    book = verify(home)
    manifest = read(home/'projection.json')
    check(manifest['frames']==COUNT and manifest['samples']==WAV,'版の不一致')
    for file,key in [('master.m4a','aac'),('master.wav','pcm')]:
        check(book['sound/'+file]==manifest[key],'原音の相違')
    rows = read(home/'records/order.json')
    order(rows)
    check(manifest['order']==book['records/order.json'],'原画台帳の相違')
    check(manifest['approval']==book['review/approval.json'],'検品記録の相違')
    check(manifest['film']==read(home/'records/encoded.json')['sha256'],'本編の相違')
    clip_alignment(read(home/'records/clip_alignment.json'),read(home/'records/excerpts.json'),manifest['film'])
    report = read(home/'review/approval.json')
    decision(report,manifest['film'])
    reviewed(report,book,manifest)
    coverage(report,read(home/'review/boards.json'))
    decoded(rows,read(home/'records/frames.json'))
    radio(read(home/'sound/radio.json')['events'])
    placements(read(home/'sound/placements.json'),read(home/'sound/cues.json')['cues'])
    rights = read(home/'sound/rights.json')
    cache = read(home/'sound/sfx_cache/sfx_manifest.json')
    check(len(rights)==23 and len(cache)==158,'効果音と編集素材の数')
    for key,record in cache.items():
        check(book['sound/sfx_cache/'+record['cache_key']+'.wav']==record['sha256'],key)
        if key in rights:
            check(record['sha256']==rights[key]['sha256'],key)
    print('復元資料',len(book),'件、音声',WAV,'標本')
    if originals is not None:
        src = verify(originals)
        check({k for k in src if k.endswith('.png')}=={f'plates/{g:04}.png' for g in range(1,COUNT+1)},
              '連番の構成')
        for r in rows:
            name = 'plates/%04d.png'%r['G']
            check(src.get(name)==r['source'],name)
        print('現像原画',COUNT,'コマ')
    if film is not None:
        check(film.is_file() and digest(film)==manifest['film'],'本編の照合値')
        print('照合済み',film.name)
    return manifest


def encode(home,originals,dest):
    check(originals is not None,'再出力には連番原画が必要です')
    check(dest.suffix.lower()=='.mp4' and not dest.exists(),'未使用のMP4ファイル名を指定してください')
    flags = ['ffmpeg','-v','error','-xerror','-n','-nostdin']
    times = ['-movflags','+faststart','-movie_timescale','48000','-video_track_timescale','15360']
    filters = ('scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,'
        'setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709,'
        'setsar=ratio=11520/11520:max=10000')
    with tempfile.TemporaryDirectory() as scratch:
        video = Path(scratch)/'picture.mp4'
        subprocess.run([*flags,'-framerate','30','-start_number','1','-i',str(originals/'plates/%04d.png'),
            '-frames:v',str(COUNT),'-vf',filters,'-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
            '-color_trc','iec61966-2-1','-an','-c:v','libx264','-preset','medium','-crf','8','-level:v','5.0',
            '-x264-params','keyint=120:scenecut=30:mbtree=0:ipratio=1.15:pbratio=1.08:aq-mode=3',
            '-maxrate','144M','-bufsize','165M',*times,str(video)],check=True)
        subprocess.run([*flags,'-i',str(video),'-i',str(home/'sound/master.m4a'),'-map','0:v:0','-map','1:a:0',
            '-c','copy','-map_metadata','-1',*times,str(dest)],check=True)
    meta = json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(dest)]))
    v,a = meta['streams']
    check(v['width']==1280 and v['height']==720 and v['nb_frames']==str(COUNT) and v['start_pts']==0 and
          v['time_base']=='1/15360' and v['duration_ts']==COUNT*512,'映像時計を確認してください')
    check(a['start_pts']==0 and a['channels']==2 and a['sample_rate']=='48000' and
          a['time_base']=='1/48000' and a['duration_ts']==WAV,'音声時計を確認してください')


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--home',type=Path,default=Path(__file__).resolve().parent)
    cli.add_argument('--originals',type=Path)
    cli.add_argument('--film',type=Path)
    cli.add_argument('--encode',type=Path)
    options = cli.parse_args()
    target = validate(options.home,options.originals,options.film)
    if options.encode is not None:
        encode(options.home,options.originals,options.encode)
        fingerprint = digest(options.encode)
        print(options.encode.name,fingerprint)
        print('本編と全バイト一致' if fingerprint==target['film'] else '同じ尺で再出力。圧縮後のバイト列に差があります')
