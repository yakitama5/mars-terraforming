"""復元用の音声、撮影票、接続画像をまとめる。上映原画は単独で展開できる別のZIPに収録。"""
import argparse
import json
from pathlib import Path
import sys

from bundle import Collection, digest
from media import OUT, OLD, clk, tl, edit, watch, FILM, OLD_SHA, HERE
from restore import validate, ORIGINALS, RECOVERY

import grade
BASE=edit.BASE
REPO=BASE.parents[1]
SRC=HERE.parent
MODELS=REPO/'docs/assets'
DOC=REPO/'docs/opening-previs'


def content(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n'


def source_records(box,name,source):
    """入力に含まれるローカルの絶対パスだけを移植可能にする。"""
    text=source.read_text(encoding='utf-8')
    if '/Users/' in text or '/private/' in text:
        text=text.replace(str(BASE)+'/','').replace(str(REPO)+'/','')
        text=text.replace(str(Path.home())+'/', '~/')
    for key in ('/Users/','/private/tmp/','X-Amz-Signature','access_token=','Bearer '):
        if key in text:
            raise ValueError(f'要確認 {source}')
    box.add(name,text)


def sound(box):
    base=OUT/'sound'
    meta=tl.read(base/'mix.json')
    proof=tl.read(base/'stems.json')
    files={'master.m4a':meta['aac_sha'],'master.wav':meta['master_sha'],
           'background.wav':proof['effect_sha'],'dispatch.wav':proof['tx_sha'],
           'charon.wav':tl.read(SRC/'sound/take.json')['sha256'],
           'filtered.wav':tl.read(base/'radio.json')['processed']}
    assert proof['master_sha']==meta['master_sha'] and proof['pcm_equal'] and proof['samples']==5120000
    assert meta['steam']==grade.STEAM and meta['clips']==0 and meta['rate']==48000
    for name,expected in files.items():
        box.add('sound/'+name,base/name,expected)
    for more in ('effects.wav','voice.wav','timeline.png'):
        box.add('sound/'+more,base/more)
    source_records(box,'sound/take.json',SRC/'sound/take.json')
    for name in ('mix','radio','monitor','stems','rights','placements','attenuation','cues','audit'):
        source_records(box,f'sound/{name}.json',base/(name+'.json'))
    source_records(box,'sound/credits.txt',base/'credits.txt')
    folder=OLD/'rescore/sfx_cache'
    cache=tl.read(folder/'sfx_manifest.json')
    cues=tl.read(base/'cues.json')['cues']
    used={cue['cue_id']:cache[cue['cue_id']] for cue in cues}
    assert len(cues)==198 and len(tl.read(base/'rights.json'))==23
    output=set()
    for row in used.values():
        assert row['license'].endswith('creativecommons.org/publicdomain/zero/1.0/')
        filename=row['cache_key']+'.wav'
        if filename not in output:
            box.add('sound/sfx_cache/'+filename,folder/filename,row['sha256'])
            output.add(filename)
    box.add('sound/sfx_cache/sfx_manifest.json',content(used))
    return dict(pcm=meta['master_sha'],aac=meta['aac_sha'],cues=len(cues),effects=len(output),
                tx_sample=proof['voice_sample'])


def hull_pickup(box,photos):
    """船体の小さな写りを再撮影したとき、元の569枚と差し替えた露光を結び付ける。"""
    final=OUT/'hull'/grade.HULL
    key=final/'receipt.json'
    data=tl.read(key)
    accepted=tl.read(final/'qa/checks.json')
    assert data['selected']==tl.sha(photos/'index.json')
    assert data['index']==accepted['index']==tl.sha(final/'index.json')
    assert accepted['receipt']==tl.sha(key) and len(data['frames'])==569
    assert set(data['changed'])<=set(range(221,255)) and 231 in data['changed']
    assert data['same']+len(data['changed'])==569
    for name,sha in data['scripts'].items():
        assert tl.sha(SRC/'hull/optics'/name)==sha
    for src in [key,final/'qa/checks.json']:
        source_records(box,'scenes/'+str(src.relative_to(OUT)),src)
    for name,sha in data['records'].items():
        src=BASE/name
        assert src.is_relative_to(OUT/'hull') and tl.sha(src)==sha
        source_records(box,'scenes/'+str(src.relative_to(OUT)),src)


def records(box,take):
    home=OUT/'prints'/take
    review=OUT/'review'/take
    report=tl.read(home/'qc.json')
    assert report['film']==tl.sha(home/FILM) and report['frames']==tl.sha(home/'frames.json')
    assert report['decoded']==clk.N and len(report['boundaries'])==6
    for f in ('frames','order','encoded','clockcheck','render','qc','color'):
        source_records(box,f'records/{f}.json',home/f'{f}.json')
    for name in ('film','preview','pair'):
        source_records(box,f'records/speed-{name}.json',review/f'speed-{name}.json')
    for source in (OUT/'clock.json',edit.PRIMARY/'prints.json',review/'contact.json',review/'frost.json',
                   review/'timing.json',review/'stitch.json',review/'cadence.json',review/'motion-v7.json',
                   OUT/'reference/motion-v6.json'):
        source_records(box,'records/'+source.name,source)
    for f in ('models.md','models.yaml'):
        source_records(box,'catalog/'+f,MODELS/f)
    for f in ('tripo_blender.sha256','render-inputs-v6.sha256'):
        source_records(box,'catalog/'+f,DOC/f)
    trial=OUT/'catalog/model_check.json'
    if trial.is_file():
        proof=tl.read(trial)
        listing=[line.split(maxsplit=1) for line in (DOC/'tripo_blender.sha256').read_text().splitlines()]
        recovered=proof['drive']+proof['repository']
        assert len(listing)==len(recovered)
        assert {path:sha for sha,path in listing}=={r['path']:r['sha256']for r in recovered}
        source_records(box,'catalog/model_check.json',trial)
    paths={p for p in SRC.rglob('*') if p.is_file() and not p.is_symlink()
           and p.suffix in ('.py','.cpp','.hpp','.js','.cjs','.css','.html','.json','.sh')}
    box.add('records/scripts.sha256',''.join(f'{digest(p)}  {p.relative_to(REPO)}\n' for p in sorted(paths)))
    rows=tl.read(home/'frames.json')
    for h in (0,*clk.HEAD[1:-1],clk.N):
        for g in range(max(1,h-1),min(clk.N,h+2)+1):
            name=edit.file_code(g)
            src=home/'decoded'/name
            assert watch.digest(tl.get(src).tobytes())==rows[g-1]['rgb']
            box.add(f'joins/decoded/{name}',src)
            box.add(f'joins/plates/{name}',home/'plates'/name,rows[g-1]['source'])
    card=tl.read(review/'contact.json')
    for name,sha in card['pages'].items():
        box.add(f'review/{name}.png',review/f'boards/{name}.png',sha)
    # 保管は撮影パラメータと照合値に限定。キャッシュやネイティブライブラリは除く。
    for folder in set(grade.TABLE.values()):
        source_records(box,f"scenes/{folder.relative_to(OUT)}/index.json",folder/'index.json')
    for src in (OUT/'workshop/development.json',OUT/'workshop/image_motion.json',OUT/'ocean/review.json',
                grade.HAND_ROOT/'development.json',grade.SEA_PROOF,
                OUT/'pad/frost.json',OUT/'skies/S2.json',OUT/'skies/S3.json',
                OUT/'skies'/grade.GLOW/'index.json',OUT/'hull/scene01-maps.json',
                OUT/'hull/scene07-maps.json',OUT/'vapour'/grade.STEAM/'summary.json'):
        source_records(box,'scenes/'+str(src.relative_to(OUT)),src)
    # 本撮影の569枚と撮り直した小区間の出典を区別する。
    photos=OUT/'hull/Selected'
    accepted=tl.read(photos/'qa/acceptance.json')
    assert accepted['frames']==569 and tl.sha(photos/'index.json')==accepted['index']
    assert all(tl.sha(SRC/'hull'/f)==sha for f,sha in accepted['scripts'].items())
    if grade.HULL!=photos.name:
        source_records(box,'scenes/hull/Selected/index.json',photos/'index.json')
        hull_pickup(box,photos)
    for name in ('acceptance','coverage','crops','folds','highlights','joins','motion','steps'):
        source_records(box,f'scenes/hull/Selected/qa/{name}.json',photos/f'qa/{name}.json')
    decision=review/'approval.json'
    if decision.is_file():
        log=tl.read(decision)
        assert log['film']==report['film'] and log['contact']==tl.sha(review/'contact.json')
        assert log['timing']==tl.sha(review/'timing.json')
        source_records(box,'review/approval.json',decision)
        for key,entry in log['checks'].items():
            note=review/f'brief-{key}.json'
            assert tl.sha(note)==entry['summary_sha']
            source_records(box,'review/'+note.name,note)
        if 'additional' in log:
            extra=review/'additional'
            detail=tl.read(extra/'details.json')
            assert detail['film']==report['film'] and detail['baseline']==OLD_SHA
            assert tl.sha(extra/'details.json')==log['additional']['detail']
            assert tl.sha(extra/'steps.json')==log['additional']['summary']
            assert detail['pages']==log['additional']['pages']
            for name,sha in detail['pages'].items():
                box.add(f'review/{name}.png',extra/f'{name}.png',sha)
            for name in ('details','steps'):
                source_records(box,f'review/{name}.json',extra/f'{name}.json')
    # S2とS3の地形は同じ三角形列。2つ目は複製で復元できる。
    assert tl.sha(OUT/'skies/S2.npz')==tl.sha(OUT/'skies/S3.npz')
    box.add('scenes/skies/S2.npz',OUT/'skies/S2.npz')
    include=[OUT/'workshop/proof02',OUT/'workshop'/edit.WORKSHOP,grade.HAND_ROOT,grade.HAND_ROOT/'proof3',
             OUT/'pad'/edit.FLIGHT,
             OUT/'lunar/scene06'/edit.LUNAR,OUT/'lunar/scene06'/edit.LUNAR/'qc']
    for sub,label in [('basin',grade.LAND),('basin',grade.GRASS),('cape',grade.GULF),('pad',grade.FLASH),
                      ('lunar/scene06',grade.SLIDE),('lunar/scene06',grade.PULL),('lunar/scene06',grade.ORBIT),
                      ('helmet/scene07',grade.HELMET)]:
        if label:
            include.append(OUT/sub/label)
    choices=sorted(v for v in (grade.SLIDE,grade.PULL,grade.ORBIT) if v)
    if grade.PULL=='Retreat02':
        selected=OUT/'lunar/scene06'/grade.PULL/'qc'
        source_records(box,'scenes/lunar/scene06/Retreat02/qc/sensitivity.json',selected/'sensitivity.json')
        box.add('review/Sensitivity.png',selected/'sensitivity.png')
    if choices:
        include.append(OUT/'lunar/scene06'/('Review_'+'_'.join(choices))/'qc')
    pose=tl.read(grade.HAND_ROOT/'proof.json')['geometry_reference']
    origin=OUT/'workshop'/pose['take']/'proof.json'
    assert pose['take']=='Cradle01' and tl.sha(origin)==pose['proof']
    for f in (origin,OUT/'workshop/Cloth01/comparison.json'):
        source_records(box,'scenes/'+str(f.relative_to(OUT)),f)
    for row in grade.hand().values():
        report_path=grade.HAND_ROOT/f"frames/{row['F']:04}.json"
        assert tl.sha(report_path)==row['receipt']
        source_records(box,'scenes/'+str(report_path.relative_to(OUT)),report_path)
    for folder in include:
        assert folder.is_dir(),folder
        for root in (folder,folder/'guard',folder/'S4',folder/'S5'):
            for f in sorted(root.glob('*.json')):
                if f.name not in ('progress.json','development.json','heartbeat.json'):
                    source_records(box,'scenes/'+str(f.relative_to(OUT)),f)
    return report['film']


def build(take):
    box=Collection()
    a=sound(box)
    film=records(box,take)
    box.add('projection.json',content(dict(take=take,film=film,reference=OLD_SHA,frames=clk.N,fps=clk.FPS,
                                  samples=clk.sample(clk.N+1),approval=box.sums.get('review/approval.json'),**a)))
    box.add('restore.py',HERE/'restore.py')
    box.add('README.txt',f"""Dear Mars V7　復元用資料

この資料で音の再編集、上映時計と原画の照合、章境界の点検ができます。
映像は 1280×720、30 fps、全 3,200 コマ。音は 48,000 Hz、2 チャンネル、片側 5,120,000 標本です。
G は通しで 1 始まり、PTS は 1/15,360 秒ごと、標本位置は 0 始まりで記録しました。
試写室は Dear_Mars_v7_review.zip の index.html にあります。

1. このフォルダで python3 restore.py を実行すると全項目を照合します。
2. 連番原画のZIPを隣に展開した場合、以下で別版の混入と上映用MP4を照合できます。
   python3 restore.py --originals ../{ORIGINALS} --film ../{FILM}
3. 両ZIPがあれば以下で映像を再圧縮し、収録済みのAACを再結合できます。ffmpeg と ffprobe が必要です。
   python3 restore.py --originals ../{ORIGINALS} --encode ../review-copy.mp4
   元の録画は上書きしません。エンコーダーと環境が変われば圧縮後のバイト列も変わることがあります。

音響
sound/master.wav がミックス、master.m4a は本編に収録したAAC、background.wav は声の部分で音量を絞った効果音です。
background.wav の左右にモノラルの dispatch.wav を先頭から {a['tx_sample']} 標本後に同じレベルで足すと、ミックスのPCMと一致します。
effects.wav は声に合わせて音量を絞る前の効果音、voice.wav は通信雑音を加える前の声です。
charon.wav が無料枠で生成した原音です。filtered.wav は帯域、音圧を整えた段階です。
音源の出所は credits.txt と rights.json、使用した効果音のキャッシュは sfx_cache にあります。
未使用素材、楽曲、認証情報は収録していません。

映像
records/frames.json に原画と復号した各コマの照合値、clock.json に時刻、order.json に出典を記録しました。
joins は章境界の前後と全編の最初・最後。plates が現像原画、decoded が上映用MP4の復号画像です。
review の番号は映像の左から順に分・秒・コマ、G、章番号と章内のコマ番号です。
審査済みの版は review/approval.json に7項目の判定と担当範囲を記録しています。
review/Cadence.png では、同じ特徴点を前後のコマへ追跡して動く速さと局所的な明るさを比較できます。
review/Stitch.png は旗を同じ尺度で見た画像と金色の見え方です。
追加審査がある場合、Grain.png は全章の原寸、Cuts.png は動きの変わり目、Steps.png は6歩の振動と左右の波形です。左がV6、右がV7です。
records/stitch.json に両版の月面F180〜343を収録しました。各コマで光やぼけも含む金色の変化を測っています。
records/cadence.json の review は明るさの変化や急加速を人が見る候補、pulses は草原の6歩の振動区間です。
scenes はカメラや動作、素材設定の記録です。skies/S3.npz は同じ S2.npz を複製して使います。
撮り直す場合は develop の tools/previs_onecut/retake_v7 と docs/opening-previs/render-inputs.md を参照してください。
照合値は records/scripts.sha256 にあります。3D素材、旧版の制作原画、シミュレーション中間ファイルは別途必要です。
""")
    return box


def negative(take):
    box=Collection()
    home=OUT/'prints'/take
    rows=tl.read(home/'frames.json')
    assert len(rows)==clk.N
    for g,row in enumerate(rows,1):
        assert row['G']==g
        path='plates/'+edit.file_code(g)
        box.add(path,home/path,row['source'])
    return box


def package(take,originals=False):
    assert take.isidentifier()
    place=OUT/'packages'/take
    name=ORIGINALS if originals else RECOVERY
    folder=OUT/'unpacked'/take
    bundle=negative(take) if originals else build(take)
    dest=bundle.pack(place/(name+'.zip'))
    info=bundle.check(dest,folder)
    assert info['extracted']
    tl.dump(place/(name+'.json'),info)
    if (folder/RECOVERY).is_dir():
        validate(folder/RECOVERY,folder/ORIGINALS if (folder/ORIGINALS).is_dir() else None,
                 OUT/'prints'/take/FILM)
    print(info,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('take')
    p.add_argument('--originals',action='store_true')
    package(**vars(p.parse_args()))
