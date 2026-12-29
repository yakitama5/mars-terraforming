"""個人用試写室を検品して展開する。旧版と別の空間に収録する。"""
import argparse
import shutil
from build import CHAPTERS,excerpts,still_rows,guide
from media import PREVIEW,PAIR,FILM,VIDEO,REFERENCE,OUT,tl,clk
from bundle import Collection,digest

ARCHIVE='Dear_Mars_v7_review.zip'
LOCAL=OUT/'master'


def contents(take):
    assert take.isidentifier()
    home=OUT/'rooms'/take
    films=OUT/'prints'/take
    encoded=tl.read(films/'encoded.json')
    metrics=tl.read(films/'qc.json')
    assert metrics['film']==encoded['sha256'] and metrics['decoded']==clk.N
    trial=tl.read((films/PREVIEW).with_suffix('.json'))
    pair=tl.read((films/PAIR).with_suffix('.json'))
    ref=tl.read((OUT/'reference'/REFERENCE).with_suffix('.json'))
    assert trial['source']==pair['source']==encoded['sha256']
    assert trial['audio']==pair['audio']
    keys={FILM:encoded['sha256'],VIDEO:encoded['master'],PREVIEW:trial['sha256'],
          PAIR:pair['video_sha'],REFERENCE:ref['video_sha']}
    sheet=guide(take)
    keys[sheet.name]=digest(sheet)
    keys.update({leaf:sha for _,leaf,sha in excerpts(take)})
    cards=('cover.jpg','timeline.png',*[f'ch{i+1}.jpg' for i in range(len(CHAPTERS))],
           *[f"{row['key']}-{v}.jpg" for row in still_rows() for v in ['old','new']])
    box=Collection()
    index=(home/'index.html').read_text()
    assert '操作検証用' not in index and '<title>Dear Mars　V7 監督試写室</title>' in index
    for item in ('index.html','dispatch.wav','credits.txt',*keys,*['stills/'+name for name in cards]):
        box.add(item,home/item,keys.get(item))
    description=f"""Dear Mars　V7 監督試写室

ZIP はフォルダごと展開し、index.html を Safari または Chrome で開いてください。
外部サイトやローカルサーバーに接続せずに再生できます。
PC の場合、K で再生と停止、左右キーで前後を1コマずつ表示できます。
時刻は 分:秒:コマ、G は1始まりの通し番号です。
本編は30fps、全3,200コマ、1分46秒20コマ。音声は48kHzステレオです。

音声入り本編　{FILM}
章付き軽量版　{PREVIEW}
無音マスター　{VIDEO}
新旧比較　　　{PAIR}
旧版の参考映像　{REFERENCE}
改訂5点と波形　{sheet.name}

clips フォルダに短い音声付き動画を4本収録しました。
Window は窓辺と手の動き、Launch はカウントから点火、Ice は離床から煙、Moon は旗の接地と引きです。

左右比較では V6 が左、V7 が右です。音は V7 を再生します。
点火の時刻と発射の尺が異なるため、打ち上げ中は演技の進行に合わせて左を調整します。
V6 を元の速さと音で見るには上映する版を「V6」に切り替えてください。
静止画は14箇所の計24組です。左手は3つの姿勢を、氷片は同時刻と同じ画角を選べます。
表示中の時刻で比較写真を個別に開けます。「本編のこのコマへ」で選択中の場面に移って一時停止します。
出典は credits.txt、各ファイルの照合値は SHA256SUMS.txt に収録しています。
"""
    box.add('README.txt',description)
    return box


def publish(take,release=False):
    box=contents(take)
    selected=OUT/'packages'/take
    target=selected/ARCHIVE
    box.pack(target)
    checked=box.check(target,OUT/'unpacked'/take)
    proof=dict(take=take,archive=checked,files=box.table(),clock=clk.verify())
    if release:
        box.local(LOCAL)
        # 試写室の内部と外側のハッシュを分け、ZIP自体を内部の台帳に含めない。
        path=LOCAL/ARCHIVE
        if not path.exists():
            tmp=path.with_suffix('.installing')
            shutil.copyfile(target,tmp)
            assert digest(tmp)==checked['sha256']
            tmp.replace(path)
        assert digest(path)==checked['sha256']
        tl.dump(LOCAL/'delivery.json',proof)
    tl.dump(selected/'delivery.json',proof)
    print(checked,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('take')
    p.add_argument('--release',action='store_true')
    publish(**vars(p.parse_args()))
