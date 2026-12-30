"""本人用の非共有領域に収める10件と照合表を、試写室の展開物と同じ版で束ねる。"""
from argparse import ArgumentParser
from pathlib import Path

from release import (accepted,OUT,REVIEW,RECOVERY,RAW,FILM,PREVIEW,CHANGES,
                     MODELS,DOC,room,bundle,tl,validate)

INDEX = 'V8_SHA256SUMS.txt'
NOTE = 'V8_guide.txt'


def create(path,body):
    if not path.exists():
        with path.open('x',encoding='utf-8') as stream:
            stream.write(body)
    if path.read_text(encoding='utf-8')!=body:
        raise ValueError('既存の成果物と内容が異なります '+path.name)
    return path


def gather(take):
    film = accepted(take)
    place = OUT/'packages'/take
    output = place/'drive'
    output.mkdir(exist_ok=True)
    local = OUT/'master'
    installed = place/'expanded'
    stock = validate(installed/RECOVERY,installed/RAW,local/FILM)
    assert stock['film']==film and stock['take']==take
    ledger = room(take).table()
    record = {}
    desc = {}

    def add(path,source,label=''):
        assert path.is_file() and not path.is_symlink() and path.name not in record
        code = tl.sha(path)
        if code!=source:
            raise ValueError('照合値の不一致 '+path.name)
        record[path.name] = dict(sha256=code,bytes=path.stat().st_size)
        if label:
            desc[path.name] = label

    add(local/PREVIEW,ledger[PREVIEW],'章ごとに頭出しできる軽量版です。')
    add(local/FILM,film,'音声入りの本編です。原画の質感や光を確認するときに使います。')
    for name,label in [
            (REVIEW,'試写室一式。V7 の音声入り本編、左右比較、短い抜粋4本、写真、波形、音源の出典を含みます。'),
            (RECOVERY,'復元資料。音源、カットの時刻、撮影票、検品と再出力の手順を確認できます。'),
            (RAW,'本編の圧縮前の画像3,184枚。映像の再出力に使います。')]:
        filename = name+'.zip'
        add(OUT/filename,tl.sha(place/filename),label)
    for path in (MODELS/'models.md',MODELS/'models.yaml',DOC/'tripo_blender.sha256'):
        add(path,tl.sha(installed/RECOVERY/'models'/path.name))
    add(local/CHANGES,ledger[CHANGES],'新旧の写真と確認位置をまとめた1枚です。')
    lines = '\n\n'.join(f"{name}（{record[name]['bytes']/1.e6:,.1f} MB）\n  {note}" for name,note in desc.items())
    guide = create(output/NOTE,f"""Dear Mars　V8　監督試写のご案内

{REVIEW}.zip をフォルダごと展開し、index.html を Safari か Chrome で開いてください。
上映時間は1分46秒04コマ、1280 × 720、毎秒30コマ、48 kHz ステレオです。
左右比較は左が V7、右と音声が V8。比較する場面を選んで、矢印キーで1コマずつ送れます。
G は本編の先頭を1とする通し番号です。時刻の最後の2桁はコマを表します。

  01:01:26　G1857　設計図から機体が起き上がり、最初の five が聞こえます。
  01:06:26　G2007　ignition の強勢に着火の光と衝撃音を合わせました。
  01:14:11　G2232　さらに1秒、上昇を続けます。左には機体の高さを表示します。
  01:15:14　G2265　煙の中で月面の音に変わります。
  01:18:17　G2358　旗竿が砂に触れます。

{lines}

models.md と models.yaml は撮影時の OP 用モデル一覧、tripo_blender.sha256 は原本の照合表です。
10件と {INDEX} を同じ場所に取得したら shasum -a 256 -c {INDEX} で照合できます。
試写室の SHA256SUMS.txt の SHA-256 は {ledger[bundle.SUMS]} です。
本人用・非共有
""")
    add(guide,tl.sha(guide))
    assert len(record)==10
    checks = create(output/INDEX,''.join(row['sha256']+'  '+name+'\n' for name,row in record.items()))
    add(checks,tl.sha(checks))
    tl.dump(place/'inventory.json',record)
    print('照合表',ledger[bundle.SUMS])
    return record


def readback(record,root):
    for name,row in record.items():
        path = root/name
        if not (path.is_file() and not path.is_symlink() and
                path.stat().st_size==row['bytes'] and tl.sha(path)==row['sha256']):
            raise ValueError('保管先から読み戻したデータが異なります '+name)
    print('読み戻し照合',len(record),sum(row['bytes'] for row in record.values()))


if __name__=='__main__':
    cli = ArgumentParser()
    cli.add_argument('take')
    cli.add_argument('--readback',type=Path)
    args = cli.parse_args()
    assert args.take.isidentifier()
    files = gather(args.take)
    if args.readback:
        readback(files,args.readback)
    for filename,item in files.items():
        print(filename,item['bytes'],item['sha256'])
