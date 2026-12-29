"""オフライン試写室。収録資料はこのフォルダだけで開ける。"""
from pathlib import Path
import argparse
import json
import shutil
from PIL import Image
from media import HERE,deliver,edit,OUT,OLD,clk,tl,PROXY,REFERENCE,PAIR,FILM,VIDEO,PREVIEW

EXCERPTS = {
    'Window':'抜粋 1　窓辺から製図へ',
    'Launch':'抜粋 2　管制と点火',
    'Ice':'抜粋 3　離床と煙',
    'Moon':'抜粋 4　旗と足元',
}


def guide(take):
    root=OUT/'review'/take
    data=tl.read(root/'changes.json')
    assert data['file']=='Dear_Mars_v7_changes.jpg'
    assert data['film']==tl.read(root/'contact.json')['film'] and len(data['frames'])==13
    path=root/data['file']
    assert data['sha256']==tl.sha(path)
    return path


def excerpts(take):
    folder=OUT/'review'/take
    card=tl.read(folder/'contact.json')
    assert card['film']==tl.read(OUT/'prints'/take/'encoded.json')['sha256']
    assert set(card['clips'])==set(EXCERPTS)
    for key,title in EXCERPTS.items():
        leaf=f'clips/Dear_Mars_v7_{key}.mp4'
        assert tl.sha(folder/leaf)==card['clips'][key]['sha256']
        yield title,leaf,card['clips'][key]['sha256']


CHAPTERS = [
   ('火星へ',138,'星間を抜ける探査船から、火星の表面へ。'),
   ('草原を駆ける',1001,'太陽の下を降りていき、草の穂の向こうで始まる狩りを追います。'),
   ('月の出',1319,'夕暮れの丘から夜の水平線へ。波の上に細く光が伸びます。'),
   ('窓辺の研究者',1471,'窓に浮かぶ月。顎を支えていた手を下ろし、図面へ視線を移します。'),
   ('打ち上げ',2228,'管制の声、散水、点火。機体から氷が落ち、煙が画面を包みます。'),
   ('月に旗を立てる',2495,'砂に旗のポールが刺さってから視野が広がり、宇宙飛行士の影が現れます。'),
   ('新たな航路',3018,'バイザーに映る光を抜け、宇宙船とともに火星へ。')
]


def note(key,name,heading,detail,old,new,start,stop):
    assert 1<=old<=3456 and 1<=start<=new<=stop<=clk.N
    return dict(key=key,name=name,heading=heading,detail=detail,old=old,new=new,start=start,stop=stop)


NOTES = [
    note('hand','左手','顎に添えた左手','少し丸めた人差し指で顎を下から支え、親指を緩めました。図面に視線を戻すと、手首が回り、指がほどけていきます。比較画像は手元の拡大です。',1471,1471,1429,1568),
    note('count','点火','最後のひと言で点火','「five」から中央エンジンの点火まで3.4秒。旧版の信号音を英語のカウントに置き換えました。写真はそれぞれ点火から12コマ後です。',2020,2065,1934,2139),
    note('rime','氷片','剥がれていく霜','機体の継ぎ目から大小の氷片が飛び、回転しながら落ちます。どちらも01:14ちょうどです。「同じ画角」では離床からの時間をそろえ、機体を拡大します。',2221,2221,2170,2251),
    note('cloud','煙','煙の向こうに月面','機体の真下へ回り込む前に、発射台の水蒸気で視界を覆います。章の境をまたぐ8コマは煙だけを写し、そこから砂の表面が見えてきます。',2536,2281,2224,2332),
    note('pole','砂の接写','影が入る前の砂粒','最初に見える地面の幅は約9.8cm。旗のポールが刺さり、飛んだ砂がゆっくり落ちる間にカメラが引き、宇宙飛行士の影が入ってきます。',2598,2342,2309,2472),
    note('impact','旗の接地','接地から飛砂へ','旗のポールが地面を捉えたあとで引き始めます。先端から飛んだ細かな粒を、月の重力に合わせた軌道で落としました。写真は接地から4コマ後です。',2634,2378,2350,2488),
    note('badge','紋章','月面での引きと回り込み','旗の紋章を通る布の変形を抑え、外側には揺れを残しました。カメラの向きと速度を整え、視線をバイザーへ導きます。',2751,2495,2452,2723),
    note('starship','探査船','星を映す外板','翼の根元の保護箔、青い太陽電池、居住区の塗装で光の返り方を変えました。近くを横切るときの陰影は、終盤に戻ってくる船にも引き継いでいます。',105,105,65,187),
    note('range','稜線','草原の向こうに重なる山','低い谷ほど霧を多く残し、尾根では岩の割れ目や植生が見えるようにしました。奥に行くほど山肌は空の色に近づきます。',681,681,585,740),
    note('foot','足音','足音が近づく間に','カメラが地面の高さまで下りたところで、草の穂にゆっくり寄ります。六つの足音が強まるにつれて、足元から伝わる振動も大きくなります。',876,876,750,921),
    note('dusk','夕暮れ','草原に落ちる最後の光','低い雲と薄い巻雲を別々の高さに置き、雲の下に差す赤い夕日を残しました。暗くなる草原の上を、月が昇っていきます。',1149,1149,1041,1208),
    note('sea','海面','月明かりを拾う波','うねりごとに反射する月の位置を求め、波頭を横切る光の帯を作りました。窓辺まで引く間も、月と海の動きは続いています。',1351,1351,1292,1496),
    note('port','発射場','海辺の発射場へ','図面から発射場へ移る間、組立棟の前庭、桟橋、通信用のアンテナが見えてきます。装置と背景の大きさは同じ地形に合わせています。',1921,1921,1861,2015),
    note('aurora','機体','再び宇宙へ','バイザーを抜けて見える機体の継ぎ目や塗装の反射を調整しました。船名から翼の金属箔へ、曲面を伝っていく光を追えます。',3102,2846,2809,2986),
]


# 追加の静止画では動作の時刻を対応させる。再生区間は親の見どころと共有する。
MOMENTS = {
    'hand': ('支える', [
        ('loosen','離す',1533,'顎から指が離れ、手の甲がゆっくり起きてきます。親指と人差し指の間に注目してください。'),
        ('palm','下ろす',1544,'図面に向かう左手です。手首を返しながら、次の動きに向けて握りを緩めています。'),
    ]),
    'rime': ('同じ時刻', [
        ('flakes','同じ画角',2221,'V6を45コマ戻し、離床からの時間を合わせました。機体の影を横切る白い粒と、空を背景に落ちる大きな氷片を見比べられます。'),
    ]),
    'cloud': ('煙の中', [
        ('rise','離床後',2254,'塔のそばを上昇する機体。カメラは鐘形のノズルが横から見える位置に留まり、手前から水蒸気がせり上がります。'),
        ('clear','晴れ際',2309,'章が変わって約1秒。煙が晴れ、砂の表面が見えます。V7では靴跡や飛行士の影をまだ画面に入れていません。'),
    ]),
    'impact': ('接地直後', [
        ('dust','飛砂',2384,'接地から10コマ後。ポールの暗い側に、斜めの光を拾った細かな粒が浮かびます。'),
        ('shadow','人影',2429,'ポールを軸に視野が広がり、地面の影が宇宙飛行士の足元までつながります。'),
    ]),
    'badge': ('通信', [
        ('cloth','全景',2602,'着陸船と旗が入る位置まで引いたときの紋章です。布の縁は揺れ続け、中央の金色の線は形を保ちます。'),
        ('visor','バイザー',2695,'第7章に入ったところです。バイザーの丸みに沿う反射と、白い防護服の縫い目や折り目を見比べられます。'),
    ]),
    'dusk': ('月の出', [
        ('sunset','日没前',1051,'00:35の追走です。空を横切る槍の後ろに、風の方向に延びる雲と遠い山肌が見えます。'),
    ]),
}
CROPS = {'hand':(678,210,1254,534),'loosen':(627,210,1203,534),
         'palm':(627,210,1203,534),'flakes':(320,0,960,360)}


def moments():
    result={}
    for case in NOTES:
        key=case['key']
        if key not in MOMENTS:
            continue
        label,others=MOMENTS[key]
        choices=[dict(label=label,key=key,new=case['new'],old=case['old'],detail=case['detail'])]
        for name,title,g,detail in others:
            assert case['start']<=g<=case['stop']
            choices.append(dict(label=title,key=name,new=g,old=clk.v6(g),detail=detail))
        result[key]=choices
    assert set(result)==set(MOMENTS)
    return result


def still_rows():
    yield from NOTES
    for series in moments().values():
        yield from series[1:]


def put(src,dst):
    if not src.is_file():
        raise FileNotFoundError(src)
    if not dst.exists() or not src.samefile(dst):
        tmp=dst.with_suffix(dst.suffix+'.writing')
        shutil.copyfile(src,tmp)
        tmp.replace(dst)
    assert tl.sha(src)==tl.sha(dst)


def still(src,dst,crop=None,width=None):
    with Image.open(src) as x:
        x=x.convert('RGB')
        if crop:
            x=x.crop(crop)
        if width:
            x=x.resize((width,round(width*9/16)),Image.Resampling.LANCZOS)
        x.save(dst,quality=96,subsampling=0,optimize=True)


def human(n):
    return f'{n/1e6:.1f} MB' if n>=1e6 else f'{max(1,round(n/1000))} KB'


def compose(home,take=None):
    draft=take is None
    archive=OUT/'prints'/take if take else None
    cards=home/'stills'
    cards.mkdir(parents=True,exist_ok=True)
    notes=NOTES.copy()
    if draft:
        # 操作検査専用。旧版は同梱せず、収録素材の所在を一時フォルダに限定。
        assert home==OUT/'room_lab'
        files=dict(new='timing.mp4',old=REFERENCE,pair='comparison.mp4')
        for src in [PROXY,home/'timing.mp4',home/'comparison.mp4']:
            assert src.is_file()
        proof=['操作の検証用']
    else:
        assert take.isidentifier() and home.parent!=OUT
        meta=tl.read(archive/'encoded.json')
        valid=tl.read(archive/'qc.json')
        assert valid['film']==meta['sha256'] and valid['decoded']==clk.N
        assert tl.sha(archive/FILM)==meta['sha256'] and tl.sha(archive/VIDEO)==meta['master']
        assert tl.sha(archive/PAIR)==tl.read((archive/PAIR).with_suffix('.json'))['video_sha']
        trial=tl.read((archive/PREVIEW).with_suffix('.json'))
        assert trial['source']==meta['sha256'] and tl.sha(archive/PREVIEW)==trial['sha256']
        for video in [VIDEO,FILM,PAIR,PREVIEW]:
            put(archive/video,home/video)
        (home/'clips').mkdir(exist_ok=True)
        for _,leaf,_ in excerpts(take):
            put(OUT/'review'/take/leaf,home/leaf)
        sheet=guide(take)
        put(sheet,home/sheet.name)
        files=dict(new=FILM,old=REFERENCE,pair=PAIR)
        proof=['1280 × 720','30 fps','3,200コマ','音声 48 kHz・ステレオ','再生時間 1分46秒20コマ']
    put(PROXY,home/REFERENCE)
    for base in ['dispatch.wav','credits.txt']:
        put(OUT/'sound'/base,home/base)
    put(OUT/'sound/timeline.png',cards/'timeline.png')

    def source(g,old=False):
        if draft and not old:
            early = {1471:OUT/'workshop/Support02/plates/0087.png',2221:OUT/'pad/Flight01/prints/0288.png',
                     2281:edit.PLATES/'2281.png',2378:OUT/'lunar/scene06/Detail01/frames/0098.png',2342:OUT/'lunar/scene06/Macro07/frames/0062.png',
                     2495:OUT/'lunar/scene06/Detail01/frames/0215.png'}
            if g in early:
                return early[g]
            old,g=True,clk.v6(g)
        base = edit.PREVIOUS if old else archive
        return base/f'decoded/{g:04}.png'
    still(source(3004),cards/'cover.jpg')
    for i,(_,g,_) in enumerate(CHAPTERS):
        still(source(g),cards/f'ch{i+1}.jpg',width=288)
    for case in still_rows():
        crop=CROPS.get(case['key'])
        for label in ('old','new'):
            still(source(case[label],label=='old'),cards/f"{case['key']}-{label}.jpg",crop=crop)
    downloads=[('V7 本編・音声入り',files['new']),('V7 軽量版・章付き',PREVIEW),('V7 無音マスター',VIDEO),('左右比較',files['pair']),
               ('V6 試写用・元の尺',REFERENCE),('発射管制・音声のみ','dispatch.wav'),('音源クレジット','credits.txt')]
    if not draft:
        downloads.append(('改訂5点・比較シート',sheet.name))
        downloads.extend((title,leaf) for title,leaf,_ in excerpts(take))
    doc=dict(files=files,notes=notes,moments=moments(),head=clk.HEAD,legacy=[0,360,1084,1384,1933,2536,2896,3456],
             chapters=[dict(name=name,note=caption) for name,g,caption in CHAPTERS],
             proof=proof,before=[clk.v6(g)for g in range(1,clk.N+1)],
             downloads=[dict(name=name,file=f,size=human((home/f).stat().st_size))
                        for name,f in downloads if (home/f).is_file()])
    text=(HERE/'layout.html').read_text()
    for tag,key in [('/* CSS */','skin.css'),('/* SCRIPT */','screen.js')]:
        text=text.replace(tag,(HERE/key).read_text())
    text=text.replace('__DATA__',json.dumps(doc,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
    if draft:
        text=text.replace('監督試写室','操作検証用')
    (home/'index.html').write_text(text)
    print('試写室',home,len(notes),'箇所',flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--take')
    args=cli.parse_args()
    dest=OUT/'rooms'/args.take if args.take else OUT/'room_lab'
    compose(dest,args.take)
