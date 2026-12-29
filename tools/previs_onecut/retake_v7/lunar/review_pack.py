"""代表コマの実画像・測定・照合先を、再描画せず一つの索引にまとめる。"""
import json
from quality import ASSETS,ROOT,OLD,NEXT,read,sha

SELECT = {
    1:'月面の先頭、生原画では発射の煙をまだ重ねない',
    18:'手前の粒と岩片',62:'接地点へのピント移動',89:'進入直前',
    90:'先端が上端に入る',93:'接地の1コマ前',94:'旗の接地',95:'最初の飛砂',
    98:'初撃の盛り上がり',101:'舞う砂と旗竿',104:'左上から人影が入る',
    114:'伸びる影と見え始める靴跡',121:'ブーツの見え方',126:'二段目の圧入開始後',
    132:'地球と着陸船',142:'全身と両手',153:'押し込み後',174:'旗から手を離す',
    193:'通信動作の直前',212:'胸の装置と反射',218:'環と画面の右端',226:'通信の後',
    251:'周回中の地球',287:'遠景と旗の紋章',326:'正面に回り込む',344:'前後16コマの継承開始',
    359:'第6章末の1コマ前',360:'第6章末',
}


def make():
    folder=ASSETS/'scene06/Landing01'
    dest=folder/'qc'
    qc=read(dest/'qc.json')
    assert not qc['test'] and qc['unique_png']==360
    first=read(folder/'frames/0001.json')['camera']
    rows=[]
    for f,caption in SELECT.items():
        rel=f'frames/{f:04}.png'
        rec=read((folder/rel).with_suffix('.json'))
        assert rec['sha256']==sha(folder/rel)
        cam=rec['camera']
        row=dict(F=f,G=2280+f,seconds=round(cam['global_time_s'],6),note=caption,still=rel,
                 focus_mm=round(1000*cam['focus_m']/14.5,3),lens_mm=round(cam['lens_mm'],3),
                 airborne=sum(a[0] for a in rec['body']['dust']['count']),
                 fixed=cam['camera_world']==first['camera_world'],sha256=rec['sha256'])
        rows.append(row)
    report=dict(take=str(folder.relative_to(ROOT)),comparison=str(OLD.relative_to(ROOT)),
                next=str(NEXT.relative_to(ROOT)),source='煙移行、追加の現像、音入れの前の月面原画',
                fps=30,size=[1280,720],shutter=[.5,'CENTER'],entry=2281,last=2640,
                comparison_sheets=['entry.jpg','pull.jpg','orbit.jpg'],motion_sheets=[
                'contact.jpg','reveal.jpg','arc.jpg','comm.jpg','handoff.jpg'],
                movie='lunar.mp4',metrics='qc.json',manifest='frames.json',selected=rows)
    (dest/'cross.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    print('VERIFIED',len(rows),'stills')


if __name__=='__main__':
    make()
