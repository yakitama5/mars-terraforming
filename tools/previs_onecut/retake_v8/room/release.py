"""非共有の試写・原画・復元用ZIP。対象を列挙し、全ファイルを展開して照合する。"""
import argparse
import json
from pathlib import Path
import shutil
import sys
import time

from build import (HERE,OUT,clk,tl,materials,catalog,CHANGES,FILM,OLD_FILM,PREVIEW,
                   EXCERPTS,SILENT,PAIR)
sys.path[:0] = [str(HERE),str(clk.BASE/'retake_v7/room')]
from restore import clip_alignment, decision, placements, validate
import bundle

bundle.DATE = (2026,12,30,0,0,0)
REPO = clk.BASE.parents[1]
MODELS = REPO/'docs/assets/op'
DOC = REPO/'docs/opening-previs'
REVIEW,RAW,RECOVERY = [f'Dear_Mars_v8_{part}' for part in ('review','originals','recovery')]


def clean(value):
    bad = ('/Users/','/private/','/tmp/','/home/','file://','Authorization:','access_token',
           'refresh_token','api_key','Bearer ')
    if any(key in value for key in bad):
        raise ValueError('制作機の場所または認証情報を確認してください')
    return value


def text(data):
    return clean(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n')


def source(box,name,src):
    # 文字資料では端末固有の絶対パスや認証情報の混入も防ぐ。
    clean(src.read_text(encoding='utf-8'))
    box.add(name,src)


def room(take):
    root = OUT/'rooms'/take
    data = catalog()
    names = {n for _,n in materials()}|{'index.html','player.js','show.js','style.css',
                'README.txt','credits.txt','stills/poster.jpg','stills/mark.png'}
    names.update(d['thumb'] for d in data['chapters'])
    for item in data['pictures']:
        for pair in item['takes']:
            names.update([f"stills/V8_{pair['now']}.png",f"stills/V7_{pair['prior']}.png"])
    actual = {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}
    assert actual-{bundle.SUMS}==names,(names-actual,actual-names)
    files = bundle.Collection()
    for name in sorted(names):
        if Path(name).suffix in ('.js','.html','.txt','.css'):
            source(files,name,root/name)
        else:
            files.add(name,root/name)
    # 既存の試写室を取り込む場合も、各映像を符号化時の照合値と突き合わせる。
    pictures = OUT/'prints'/take
    main = tl.read(pictures/'encoded.json')
    clips = tl.read(pictures/'excerpts.json')
    clip_alignment(tl.read(pictures/'clip_alignment.json'),clips,main['sha256'])
    expected = {FILM:main['sha256'],SILENT:main['silent'],
                PREVIEW:tl.read(pictures/'light.json')['sha256'],
                PAIR:tl.read(pictures/'comparison.json')['sha256']}
    expected.update({'clips/'+item['file']:item['sha256'] for item in clips})
    for filename,signature in expected.items():
        if files.sums.get(filename)!=signature:
            raise ValueError('検査した映像と試写室が異なります '+filename)
    return files


def originals(take):
    home = OUT/'prints'/take
    log = tl.read(home/'order.json')
    assert len(log)==clk.N
    box = bundle.Collection()
    for g,r in enumerate(log,1):
        assert g==r['G']
        name = f'plates/{g:04}.png'
        box.add(name,home/name,r['source'])
    box.add('README.txt','Dear Mars V8　上映用の現像原画 0001〜3184。各コマの出所は復元資料の records/order.json にあります。\n')
    return box


def audio(box):
    src = OUT/'sound'
    mix = tl.read(src/'mix.json')
    assert mix['samples']==5094400 and mix['pcm_equal'] and mix['measured']
    selected = {'master.m4a':mix['aac_sha'],'master.wav':mix['master_sha'],
        'background.wav':mix['effect_sha'],'dispatch.wav':mix['tx_sha'],
        'charon.wav':tl.sha(clk.V7/'sound/charon.wav'),'filtered.wav':tl.sha(clk.V7/'sound/filtered.wav')}
    for name,code in selected.items():
        box.add('sound/'+name,src/name,code)
    for name in ('voice.wav','effects.wav','timeline.png'):
        box.add('sound/'+name,src/name)
    for name in ('audit','meter','placements','mix','radio','rights','attenuation','cues'):
        source(box,'sound/'+name+'.json',src/(name+'.json'))
    source(box,'sound/credits.txt',src/'credits.txt')
    source(box,'sound/take.json',clk.BASE/'retake_v7/sound/take.json')
    cache = src/'sfx_cache'
    manifest = tl.read(cache/'sfx_manifest.json')
    cues = tl.read(src/'cues.json')['cues']
    placements(tl.read(src/'placements.json'),cues)
    used = {c['cue_id']:manifest[c['cue_id']] for c in cues}
    rights = tl.read(src/'rights.json')
    assert len(cues)==199 and len(used)==135 and len(rights)==23
    assert set(rights)=={key for row in used.values() for key in row['source_cues']}
    for key,record in rights.items():
        assert record['sha256']==manifest[key]['sha256'] and key not in used
        used[key] = manifest[key]
    sources = {}
    for meta in used.values():
        assert meta['license'].endswith('creativecommons.org/publicdomain/zero/1.0/')
        filename = meta['cache_key']+'.wav'
        assert sources.setdefault(filename,meta['sha256'])==meta['sha256']
    assert len(sources)==158
    for name,fingerprint in sorted(sources.items()):
        box.add('sound/sfx_cache/'+name,cache/name,fingerprint)
    box.add('sound/sfx_cache/sfx_manifest.json',text(used))
    return mix


def shot_records(rows):
    # テイク名が複数あっても、最終版で実際に採用したコマの撮影票だけを残す。
    files = set()
    roots = set()
    for r in rows:
        capture = r['capture']
        if 'input' not in capture:
            continue
        path = clk.BASE/capture['input']
        if not path.is_relative_to(OUT) or path.relative_to(OUT).parts[0] not in ('orbit','lunar','pad'):
            continue
        assert path.parent.name in ('frames','prints')
        home = path.parent.parent
        roots.add(home)
        record = path.with_suffix('.json')
        files.add(record)
        if path.parent.name=='prints':
            # 発射の現像票は旧版の番号。p で撮影票をたどる。
            raw = home/f"frames/{capture['p']:04}.json"
            assert tl.read(record)['record']==tl.sha(raw)
            files.add(raw)
        else:
            assert tl.read(record)['sha256']==capture['sha']
    for home in roots:
        for key in ('v8','rail','recipe','scope','reflectance','source','negative','aperture',
                    'contact','gloves','clearance','details','handles','guard/handles'):
            path = home/(key+'.json')
            if path.is_file():
                files.add(path)
    return files


def desk_records(rows):
    files = set()
    for row in rows:
        if row['take'] in ('coast','V7'):
            continue
        g = row['G']
        f = g-clk.HEAD[3]
        assert row['take'].isidentifier() and (58<=f<=394 or 424<=f<=549)
        home = OUT/'workshop'/row['take']
        record = home/f'prints/{g:04}.json'
        raw = home/f'frames/{f:04}.json'
        meta = tl.read(record)
        assert meta['F']==f and meta['G']==g and meta['take']==row['take']
        assert meta['source']==row['source'] and meta['receipt']==tl.sha(raw)
        assert meta['raw']==tl.read(raw)['sha256']
        files.update((raw,record,home/'recipe.json',home/'settings.json'))
    assert sum(p.parent.name=='frames' for p in files)==463
    return files


def ground_records():
    home = OUT/'landscape'
    order = tl.read(home/'order.json')
    shots = tl.read(home/'production.json')['rows']
    report = tl.read(home/'review/revision/report.json')
    assert report['order']==tl.sha(home/'order.json')
    assert len(shots)==len(order)==1024
    assert [r['G'] for r in report['ground']]==list(range(895,1169))
    files = set()
    for row,shot in zip(order,shots,strict=True):
        assert all(shot[k]==v for k,v in row.items())
        g = row['G']
        if 895<=g<=1168:
            path = home/f'Bed01/{g:04}.json'
            capture = tl.read(path)
            assert capture['G']==g and capture['stage']==shot['stage']
            assert capture['source']==tl.sha(path.with_suffix('.png'))==shot['clean']
            if capture['blades'] is not None:
                assert tl.sha(path.with_suffix('.npz'))==capture['blades']==shot['blades']
            files.add(path)
    assert len(files)==274
    return files


def evidence(box,take):
    src = OUT/'prints'/take
    edits = OUT/'review'/take
    for key in ('clock.json','pad/proof.json','landscape/production.json','landscape/order.json',
                'landscape/review/revision/report.json','landscape/review/revision/motion.json',
                'landscape/review/measurements.json',
                'landscape/review/review.json',
                'workshop/order.json','workshop/checks.json','workshop/contacts.json','workshop/depth.json',
                'workshop/cues.json','workshop/wire_clearance.json','workshop/control_close.json',
                'workshop/ribs/index.json','workshop/trial/Paper01-Keel01/full.json',
                'workshop/visibility/labels.json','workshop/summary.json','steam/Break06/summary.json'):
        source(box,'records/'+key,OUT/key)
    box.add('records/workshop/cues.png',OUT/'workshop/cues.png',tl.read(OUT/'workshop/cues.json')['sheet'])
    chapter = OUT/f'workshop/screen/chapter_{take}.json'
    cut = tl.read(chapter)
    assert cut['master']==take and cut['movie']==tl.sha(src/FILM)
    assert cut['audio']==tl.sha(OUT/'sound/master.wav')
    assert [r['G'] for r in cut['pictures']]==list(range(clk.HEAD[3]+1,clk.HEAD[4]+1))
    assert cut['sync']['samples']==1600*len(cut['pictures'])
    windows = cut['sync']['windows']
    assert len(windows)==19 and all(row['lag']==[0,0] for row in windows)
    source(box,'records/workshop/'+chapter.name,chapter)
    clip_alignment(tl.read(src/'clip_alignment.json'),tl.read(src/'excerpts.json'),cut['movie'])
    for name in ('order','frames','encoded','qc','registration','comparison','light','excerpts','clip_alignment','stills'):
        source(box,'records/'+name+'.json',src/(name+'.json'))
    for key in (FILM,PREVIEW,PAIR,OLD_FILM.name):
        name = Path(key).stem+'.play.json'
        source(box,'records/'+name,src/name)
    for path in sorted(src.rglob('*.pts.json')):
        source(box,'records/'+str(path.relative_to(src)),path)
    for name in ('motion','observations','flight','boards','approval'):
        source(box,'review/'+name+'.json',edits/(name+'.json'))
    # フレーム抽出の別系統の記録。制作機の絶対パスを残さず、全コマの比較値を保存する。
    repeats = tl.read(edits/'extract/log.json')
    assert len(repeats['frames'])==clk.N
    slim = dict(inspection=repeats['inspection'],
                frames=[{k:r[k] for k in ('G','sha256','mean_y','diff_previous','duplicate_of')}
                        for r in repeats['frames']])
    box.add('review/extract.json',text(slim))
    for key in ('ui','main','prior','light','pair'):
        path = OUT/f'ui/{take}/{key}.json'
        test = tl.read(path)
        assert test['ok'] and not test['errors']
        if key!='ui':
            assert test['sha256']==tl.sha(OUT/'rooms'/take/test['media'])
        source(box,'review/browser/'+key+'.json',path)
    wk = tl.read(OUT/f'logs/{take}wk.log')
    assert len(wk['tests'])==22 and not wk['errors']
    box.add('review/browser/webkit.json',text(wk))
    for name in ('motion','observations'):
        source(box,'review/V7_'+name+'.json',OUT/'review/V7'/(name+'.json'))
    box.add('review/'+CHANGES,edits/CHANGES)
    for p in sorted((edits/'evidence').iterdir()):
        if p.suffix in ('.png','.jpg','.txt','.json'):
            box.add('review/evidence/'+p.name,p)
    for g in clk.HEAD[1:-1]:
        for n in range(g-2,g+4):
            for kind in ('plates','decoded'):
                name = f'{kind}/{n:04}.png'
                box.add('joins/'+name,src/name)
    picked = (shot_records(tl.read(src/'order.json')) |
              desk_records(tl.read(OUT/'workshop/order.json')) | ground_records())
    for p in sorted(picked):
        source(box,'scenes/'+str(p.relative_to(OUT)),p)
    for p in (MODELS/'models.md',MODELS/'models.yaml',DOC/'tripo_blender.sha256'):
        source(box,'models/'+p.name,p)
    tracked = [p for p in HERE.parent.rglob('*') if p.suffix in
               ('.py','.cpp','.js','.cjs','.html','.css','.hpp','.sh')]
    assert tracked
    sums = ''.join(tl.sha(p)+'  '+str(p.relative_to(REPO))+'\n' for p in sorted(tracked))
    box.add('records/scripts.sha256',sums)


def accepted(take):
    home = OUT/'prints'/take
    report = tl.read(OUT/'review'/take/'approval.json')
    film = tl.sha(home/FILM)
    assert film==tl.read(home/'encoded.json')['sha256']
    decision(report,film)
    return film


def recovery(take):
    stamp = accepted(take)
    box = bundle.Collection()
    mix = audio(box)
    evidence(box,take)
    box.add('projection.json',text(dict(film=stamp,reference=tl.sha(OLD_FILM),take=take,
        frames=clk.N,rate=clk.RATE,samples=mix['samples'],aac=mix['aac_sha'],pcm=mix['master_sha'],
        order=box.sums['records/order.json'],approval=box.sums['review/approval.json'])))
    box.add('restore.py',HERE/'restore.py')
    box.add('README.txt',f"""Dear Mars V8　復元用資料

1　このフォルダで python3 restore.py を実行すると、照合値、上映時計と管制の配置を確認します。
2　原画と本編を隣に置いたときは python3 restore.py --originals ../{RAW} --film ../{FILM} を実行します。
3　原画から本編を再出力するときは python3 restore.py --originals ../{RAW} --encode ../copy.mp4 を実行します。
　 未使用のファイル名を指定します。ffmpeg と ffprobe が必要です。処理系が異なる場合、圧縮後のバイト列は変わることがあります。

音源
sound/master.wav はミックス、master.m4a は本編の AAC です。
background.wav の両チャンネルに dispatch.wav を {mix['voice_sample']} 標本後から加えるとミックスと一致します。
effects.wav は声に合わせて音量を抑える前の効果音です。voice.wav は通信雑音を加える前の声です。
charon.wav は V7 の Gemini TTS の原音、filtered.wav は声を無線用に加工した段階です。
CC0 の原音23点と編集済み135点は sfx_cache、199箇所の配置は placements.json、出典は credits.txt と rights.json にあります。

映像
records/order.json は 3,184 コマの出典です。peer は比較用 V7 の実コマ番号で、上昇を足した30コマは空欄です。
records/frames.json は試写版の復号記録、joins は6つの章境界、scenes はカメラなどの撮影票です。
review は新旧比較と検査記録です。V8 の時間は G が1始まり、PTS が 1/15,360 秒単位、音が 1/48,000 秒単位です。
models に OP 台帳の写しがあります。3Dからの再撮影には別保管の素材と旧版の原板・キャッシュも要ります。
制作コードは develop-op の tools/previs_onecut/retake_v8、照合値は records/scripts.sha256 です。
""")
    return box


def pack(take,what):
    lib = OUT/'packages'/take
    name,group = {'room':(REVIEW,room),'originals':(RAW,originals),'recovery':(RECOVERY,recovery)}[what]
    box = group(take)
    if name==REVIEW:
        box.local(OUT/'rooms'/take)
    archive = box.pack(lib/(name+'.zip'))
    box.check(archive,lib/'expanded')
    if name==REVIEW:
        sys.path.insert(0,str(HERE.parent/'review'))
        from checkroom import inspect
        print('試写室の照合',inspect(lib/'expanded'/name,box.table()[bundle.SUMS]))
    print(name,len(box.table()),archive.stat().st_size,tl.sha(archive),flush=True)
    if name==RECOVERY:
        validate(lib/'expanded'/name,lib/'expanded'/RAW,OUT/'rooms'/take/FILM)


def verify_copy(source,dest):
    expected = tl.sha(source)
    if not dest.exists():
        # 保管先は初回だけ作成。照合失敗時も既存の版を上書きしない。
        with source.open('rb') as src,dest.open('xb') as target:
            shutil.copyfileobj(src,target,length=2**21)
    # 制作機では大容量 ZIP を閉じた直後に限り、読み直しが拒まれることがある。
    # 照合値の不一致は再試行せず、読み取り拒否が続くときは元の例外で止める。
    for delay in (1,2,4,8,15,30,0):
        try:
            actual = tl.sha(dest)
            break
        except PermissionError:
            if not delay:
                raise
            time.sleep(delay)
    if actual!=expected:
        raise ValueError('保管用の ZIP が異なります '+dest.name)


def publish(take):
    accepted(take)
    lib = OUT/'packages'/take
    dest = OUT/'master'
    # 展開済みの試写・復元資料を納品直前に読み直し、納品先が同じ版であることを保証。
    checks = room(take)
    checks.check(lib/(REVIEW+'.zip'))
    validate(lib/'expanded'/RECOVERY,lib/'expanded'/RAW,OUT/'rooms'/take/FILM)
    checks.local(dest)
    for archive in (REVIEW,RECOVERY,RAW):
        p = lib/(archive+'.zip')
        # 試写室は ZIP を展開したフォルダと同一に保つ。3種類の ZIP はその隣に置く。
        verify_copy(p,OUT/p.name)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('tasks',nargs='+',choices=['originals','room','recovery','publish'])
    args = cli.parse_args()
    assert args.take.isidentifier()
    for task in args.tasks:
        if task=='publish':
            publish(args.take)
        else:
            pack(args.take,task)
