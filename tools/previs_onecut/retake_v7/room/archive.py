"""試写用と復元用を同じ版で照合し、個人用 Drive に置く案内とハッシュを作る。"""
from argparse import ArgumentParser

from bundle import digest
from media import FILM, PREVIEW, OUT, tl
from package import LOCAL, ARCHIVE
from build import guide as summary_sheet
from restore import RECOVERY, ORIGINALS
from recovery import MODELS, DOC


def write_new(path,body):
    if path.exists():
        if path.read_text(encoding='utf-8')!=body:
            raise FileExistsError(path)
    else:
        path.write_text(body,encoding='utf-8')
    return path


def collect(take):
    assert take.isidentifier()
    place=OUT/'packages'/take
    target=place/'drive'
    target.mkdir(exist_ok=True)
    record=tl.read(LOCAL/'delivery.json')
    assert record['take']==take and record==tl.read(place/'delivery.json')
    master=tl.read(OUT/'review'/take/'timing.json')
    assert record['files'][FILM]==master['movie'] and master['count']==3200
    files={}
    def add(path,sha,description):
        if path.name in files or digest(path)!=sha:
            raise ValueError(path)
        files[path.name]=dict(path=str(path),sha256=sha,bytes=path.stat().st_size,description=description)
    for name,title in [(PREVIEW,'7章のチャプター付き軽量版。まずはこちらを再生。'),
                       (FILM,'音声入り本編。光、指先、氷片や砂粒の確認に。')]:
        add(LOCAL/name,record['files'][name],title)
    packs=[(record['archive'],LOCAL/ARCHIVE,'試写室。無音版、左右比較、4本の抜粋、音源クレジットを収録。'),
           (tl.read(place/(RECOVERY+'.json')),place/(RECOVERY+'.zip'),
            '復元資料。音声、効果音、撮影記録、比較表、章境界の前後と照合プログラム。'),
           (tl.read(place/(ORIGINALS+'.json')),place/(ORIGINALS+'.zip'),
            '現像原画。圧縮前の全3,200枚。本編の再出力時のみ必要。')]
    for report,path,title in packs:
        assert report['extracted'] and report['bytes']==path.stat().st_size and report['file']==path.name
        add(path,report['sha256'],title)
    for path in (MODELS/'models.md',MODELS/'models.yaml',DOC/'tripo_blender.sha256'):
        copy=OUT/'unpacked'/take/RECOVERY/'catalog'/path.name
        add(path,digest(copy),'')
    sheet=summary_sheet(take)
    add(LOCAL/sheet.name,digest(sheet),'比較シート。改訂5点の新旧の静止画と、管制の声の波形を一覧できます。')
    items='\n\n'.join(f"{name}（{r['bytes']/1e6:,.1f} MB）\n  {r['description']}"
                         for name,r in files.items() if r['description'])
    guide=write_new(target/'V7_guide.txt',f"""Dear Mars　V7　監督試写のご案内

本編は1分46秒20コマ。1280 × 720、毎秒30コマ、音声は48 kHz ステレオです。
試写室を使うときは {ARCHIVE} の一式を展開し、index.html を Safari か Chrome で開いてください。
修正箇所の画像は仕切りを動かして比較できます。左右比較は左がV6、右と音声がV7です。

00:49　顎を下から支える左手と、図面に移る動き
01:05　管制の英語カウント。01:08.400に ignition の強勢と点火
01:14　機体に沿って光りながら落ちる霜
01:16　煙で月面へ。V6より256コマ早く切り替わります
01:19.100　旗の接地。砂粒が舞い、カメラが引き、人影が入ります
01:28　月面のバイザーから次の章へ

{items}

models.md と models.yaml はモデル台帳、tripo_blender.sha256 は素材の照合値です。
全ファイルを同じフォルダに取得したときは shasum -a 256 -c V7_SHA256SUMS.txt で照合できます。
再出力は {RECOVERY}.zip を展開し、README.txt をご覧ください。
""")
    add(guide,digest(guide),'案内')
    ledger=write_new(target/'V7_SHA256SUMS.txt',''.join(f"{r['sha256']}  {name}\n" for name,r in files.items()))
    add(ledger,digest(ledger),'一覧')
    # ローカルでのアップロード照合にのみ使う。パスを含む一覧は納品に含めない。
    tl.dump(place/'upload.json',files)
    for name,r in files.items():
        print(name,r['bytes'],r['sha256'][:12])


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('take')
    collect(p.parse_args().take)
