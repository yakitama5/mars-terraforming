"""試写映像から原寸の比較写真を抜き、オフラインの試写室を作る。"""
import argparse
import json
from pathlib import Path
import shutil
import sys

from PIL import Image
import cv2
import numpy as np

from catalog import (HERE,clk,CHAPTERS,OLD_HEADS,CUES,PRIOR_CUES,SOUND,EXCERPTS,MODES,STILLS,
                     FILM,SILENT,PREVIEW,PAIR,OLD,CHANGES,OLD_FILM)
sys.path.insert(0,str(HERE.parent/'finish'))
from cut import peer,tl,OUT
import watch


def catalog():
    return dict(length=clk.N,priorLength=3200,heads=clk.HEAD[:-1],priorHeads=OLD_HEADS,
        versions={key:dict(title=title,file=file,details=fmt,note=note) for key,title,file,fmt,note in MODES},
        peer=[peer(g) for g in range(1,clk.N+1)],cover7=peer(clk.COVER),cover8=clk.COVER,
        chapters=[dict(name=name,frame=g,thumb=f'stills/ch{i:02}.jpg')
                for i,(name,g) in enumerate(CHAPTERS,1)],cues=CUES,priorCues=PRIOR_CUES,sound=SOUND,
        pictures=[dict(name=name,note=note,takes=[dict(now=g,prior=peer(g),label=label)
            for label,g in takes]) for name,note,takes in STILLS])


def extract(data,key,movie,home):
    prior = key=='V7'
    folder = home/'stills'
    folder.mkdir(exist_ok=True)
    field = 'prior' if prior else 'now'
    stills = {t[field] for item in data['pictures'] for t in item['takes']}
    assert None not in stills
    covers = {} if prior else {ch['frame']:ch['thumb'] for ch in data['chapters']}
    selected = stills|set(covers)|({195,245} if not prior else set())
    proof = {}
    n = 3200 if prior else clk.N
    for g,raw in enumerate(watch.frames(movie,1280,720,n,'bgr24'),1):
        if g not in selected:
            continue
        image = np.frombuffer(raw,'u1').reshape(720,1280,3)
        proof[g] = watch.digest(raw)
        if g in stills:
            path = folder/f'{key}_{g}.png'
            assert cv2.imwrite(str(path),image,[cv2.IMWRITE_PNG_COMPRESSION,3])
            assert np.array_equal(tl.get(path),image)
        if g in covers:
            assert cv2.imwrite(str(home/covers[g]),cv2.resize(image,(384,216),
                                interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,94])
        if prior:
            continue
        if g==195:
            assert cv2.imwrite(str(folder/'poster.jpg'),image,[cv2.IMWRITE_JPEG_QUALITY,96])
        if g==245:
            # 題字の入る前の火星を、そのままページの印にする。
            mark = Image.fromarray(cv2.cvtColor(image,cv2.COLOR_BGR2RGB))
            mark.crop((288,0,1008,720)).resize((192,192),Image.Resampling.LANCZOS).save(folder/'mark.png')
    assert set(proof)==selected
    return dict(movie=tl.sha(movie),frames=proof)


def materials():
    return [('音声入り本編',FILM),('章付き軽量版',PREVIEW),('V7 と V8 の比較',PAIR),
            ('V7 音声入り本編',OLD),('V8 無音原版',SILENT),('改訂の見どころ',CHANGES),
            ('管制音と遮蔽の波形','waveform.png'),('カウントダウンの声','dispatch.wav'),
            *[(label,'clips/'+key+'.mp4') for key,label,_,_ in EXCERPTS]]


def interface(home,data):
    files = []
    for label,filename in materials():
        path = home/filename
        size = path.stat().st_size
        assert size>0
        files.append([label,filename,path.suffix[1:].upper()+f'   {size/1.e6:.1f} MB'])
    for src in ('index.html','style.css','player.js'):
        shutil.copyfile(HERE/src,home/src)
    (home/'show.js').write_text('window.screeningData = '+
        json.dumps(dict(**data,files=files),ensure_ascii=False,allow_nan=False)+';\n')
    (home/'README.txt').write_text(guide(data))
    print('ROOM',home.name,len(files),len(data['pictures']),flush=True)


def guide(data):
    return f"""Dear Mars　V8 監督試写室

フォルダ全体を展開し、index.html を Safari または Chrome で開いてください。
本編は全{clk.N:,}コマ、1分46秒04コマ。30 fps、48 kHz ステレオです。
時刻は分・秒・コマ、G は1始まりの上映番号です。
K で再生・停止、← と → で1コマずつ移動、M で消音、F で全画面表示を操作できます。
「比較写真」で {len(data['pictures'])} 場面、計 {sum(len(d['takes']) for d in data['pictures'])} 組の原寸画像を確認できます。

左右比較では左が V7、右が V8、音は V8 です。V7 を元の速度と音で見るには「V7」を選択します。
設計図の起立は同じ映像時刻、周回は機構が動く時刻、点火からの上昇は同じ物理時刻で比較しています。
V8 だけの上昇30コマは左画面に機体の高さを表示し、煙の中で再び同じ動作に戻ります。
見どころの「five」は選んだ版の語頭へ移動します。V7 は G1951、V8 は G1857 です。
「音と動き」ではカウント、噴流から呼吸への切り替わり、旗の接地と押し込み、製図の音、槍の振り抜きを2版で聞き比べられます。
「カウントと点火」は各版の語頭の1.3秒前から始まります。

""" + ''.join(f'{label}　{filename}\n' for label,filename in materials()) + """
軽量版は7章の頭出しに対応し、本編と同じ音声です。無音原版の映像も本編と同じです。
音源の出典は credits.txt、各ファイルの照合値は SHA256SUMS.txt にあります。
本人用・非共有
"""


def build(take):
    home = OUT/'rooms'/take
    source = OUT/'prints'/take
    assert take.isidentifier()
    home.mkdir(exist_ok=True,parents=True)
    files = {**{name:source/name for name in (FILM,SILENT,PAIR,PREVIEW)},OLD:OLD_FILM,
             CHANGES:OUT/'review'/take/CHANGES,'waveform.png':OUT/'sound/timeline.png',
             'credits.txt':OUT/'sound/credits.txt','dispatch.wav':OUT/'sound/dispatch.wav'}
    for key,_,_,_ in EXCERPTS:
        name = 'clips/'+key+'.mp4'
        files[name] = source/name
    for filename,path in files.items():
        dest = home/filename
        dest.parent.mkdir(exist_ok=True)
        if not dest.is_file() or tl.sha(path)!=tl.sha(dest):
            shutil.copyfile(path,dest)
        assert tl.sha(path)==tl.sha(dest)
    data = catalog()
    proof = {key:extract(data,key,home/film,home) for key,film in [('V7',OLD),('V8',FILM)]}
    tl.dump(source/'stills.json',proof)
    interface(home,data)


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('take')
    build(cli.parse_args().take)
