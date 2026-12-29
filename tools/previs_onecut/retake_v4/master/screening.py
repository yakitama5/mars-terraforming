"""検証済みの本編と検査資料からローカル試写室を作る。通信や映像の加工は行わない。"""
import json
from pathlib import Path
from PIL import Image
from assemble import A, FINAL, COUNTS, take, read, sha, digest

HERE = Path(__file__).resolve().parent
MASTER = A/'master/01'
OUT = A/'master/screening01'
FILM = '813da9c83fa71679872af50d4a359b049d7911b18a28f40347a0eb5c71fea8fa'
CREDIT = '''Dear Mars　オープニング映像 v4
1280×720　30 fps　3,235コマ　映像のみ

星空
ESO/S. Brunier, The Milky Way panorama
回転、色、輝度を調整。
https://www.eso.org/public/images/eso0932a/
利用条件 https://www.eso.org/public/outreach/copyright/

走行モーション
African Elephant Bull 3D model v3.0 by AnimalAnimator.com
03_Run をマンモスに移植し、位相、接地、振幅、二次動作を変更。
https://animalanimator.com/
https://github.com/animalanimator/african-elephant-rig-blender/releases/tag/v3.0
CC BY 4.0 https://creativecommons.org/licenses/by/4.0/

検証・設計の参考資料（原映像や写真は本編に収録していません）
Hutchinson ほか、ゾウの走行と支持時間
https://www.nature.com/articles/422493a
https://pubmed.ncbi.nlm.nih.gov/16985198/
NASA / Edwin E. Aldrin Jr., Apollo 11 Bootprint、月の土の粒径分布
https://science.nasa.gov/resource/apollo-11-bootprint/
https://ntrs.nasa.gov/citations/19740027286
'''
TITLES = ('星の海から火星へ','草原の追走','満月と夜の海','設計者の机','点火と離床','月面の旗','火星へ向かう船')
NOTES = (
    '天の川を横切る船が火星の手前を通過。船の反射が弱まり、題字の左下に小さな点が残る。',
    '穂の間から踏み込みを見届け、股下で視線を上げる。走者の右後方から投擲を追い、横俯瞰へ引く。',
    '夕景から月へ。地上が消えた26コマ後に月が最大になり、引きとともに海面の光が伸びる。',
    '窓を抜けると設計者が鉛筆を取り上げる。作図を俯瞰し、機体が実体化する間にカウントが始まる。',
    '機体の組立から散水、点火へ。離床で横移動を抑え、噴流を見上げる。煙の中から記録フィルムの粒子を加える。',
    '月面に国際探査旗を立てる。二度の飛砂と、両手を離した後の通信に注目。引き始めのF107〜111は脚に強いブレがある。',
    'ヘルメットの金面に寄り、操縦席へ引く。銘板と青白い噴流の先に火星と題字。F445→446で小さな星が一瞬弱まる。')
CUTS = ('星空','船の進入','火星への接近','題字','火星の光','太陽','草原','踏み込み','追走','横俯瞰','夕景','満月','月夜の海','窓辺','鉛筆','作図','設計図','実体化','組立','散水','点火','噴流','月の土','旗の接地','通信後','金面','操縦席','銘板','噴射','火星へ','終幕')
FOCUS = [
    ('追走と投擲',2,530,756,699,
     '地面に固定した踏み込みから、投げ手の右後方へ。F718.5で左足底と地表の差は2.63 mm。F720の手首速度は17.106 m/s。F722で掌と手前の走者の腕が画面で重なるが、基準点は世界座標で2.277 m離れている。走者の足元には最大3.35 mmの沈みが残る。',
     [(540,'踏み込み','decoded_foot_1'),(551,'股下の見上げ','rail_rise'),(694,'追走軌道','rail_run'),
      (693,'足の運び','feet_2'),(718,'支持と側面','../../still06/qa/support_views'),
      (720,'離手','follow_hand_713'),(722,'開く掌','follow_hand_721'),(741,'飛翔','follow_shaft_737')]),
    ('両手と鉛筆',4,87,318,196,
     '左手は顎から定規へ。右手の示指と母指はF174.75、177.21875で軸面の0.5 mm以内に入る。F196で示指・母指・中指の間隔は0.194・0.348・1.568 mm。中指はF196.78125で近づく。持ち替えの露光内回転は1.88°。袖内に元の前腕との重なりが残る。',
     [(110,'左手と顎','sheets/jaw_0107-0116'),(115,'机上の右手','sheets/desk_0107-0116'),
      (177,'摘まみ','sheets/right_0177-0186'),(196,'持ち替え','sheets/contact_0193-0196'),
      (197,'中指の支持','sheets/contact_0197-0200'),(291,'作図','sheets/stroke_0286-0295'),
      (127,'左手首','wrist_L'),(196,'右手首','wrist_R'),(191,'左指の角度','pads_L'),(196,'右指の角度','pads_R')]),
    ('旗と通信',6,-20,420,134,
     '記録調は第5章 F243（G2295）から入り、第7章 F60（G2735）で通常に戻る。第6章 F94の初接地露光末までカメラの変位は0.000 mm、地表9点の投影差は0 px。F124〜143で148 mm押し込む。砂は月重力1.62 m/s²で飛ぶ。両手を離し、F208〜219で右示指が胸の操作部に触れる。暗部を明るくした資料は検査用。',
     [(-20,'記録調の入り','../../../scene07/final01/qa/film_entry'),(94,'固定の記録','../../../master/01/56/fixed'),
      (98,'最初の飛砂','impact_02'),(134,'両手で圧入','pressure_02'),(146,'二度目の飛砂','plume_02'),
      (164,'右手を離す','open_02'),(181,'左手を離す','open_03'),(208,'通信を始める','radio_02'),
      (219,'通信の終わり','lift_radio_03'),(215,'別角度の指先','../../still01/qa/detail_console_01'),
      (350,'金面の粒子','../../../scene07/final01/qa/film_exit'),(420,'通常に戻る','../../../scene07/final01/qa/grain_exit_3')])]
SEAMS = ('火星と題字','草原から夕景へ','海から窓辺へ','模型から実機へ','煙から月面へ','金面への接近')
SEAM_TEXT = (
    '唯一のマッチカット。カメラ速度の継承は対象外。前後の投影中心差は復号で0.323 px、直径差は0.564 px。輝度差が前後より大きい。',
    '走者、マンモス、槍の着地へ引きを継続。F755.963付近の加速度の山は307.34 m/s²。100 m/s²超は合計0.59 ms、接線補正の投影差は0.00785 px未満。',
    '月光帯の輝度は151.50から152.16へ。波と手前の窓の視差を確認する。',
    '組立440物体とカウントの時刻を引き継ぐ。露光内の加速度の山は253.10 m/s²。1/8コマの左差分と実接線に0.00555 m/sの差があり、細分後の左右差は約0.0000002 m/s。',
    '煙幕の速度と月面の固定を別々に測定。左の逆光、右の火と火の粉が進み、透過率が変わる。接地までは月面カメラを固定。',
    '同じ飛行士の65骨、旗、金面と反射を引き継ぐ。表記は撮影世界の速度。月面の局所座標との縮尺は14.5倍。')


def relative(p):
    p = p.resolve()
    assert p.is_file() and 'study_only' not in p.parts, p
    return str(p.relative_to(A))


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    proof = read(MASTER/'verification.json')
    assert proof['master']==FILM==sha(FINAL)
    rows = read(MASTER/'frames.json')
    def photo(g):
        r = rows[g-1]
        image = take(r['scene'])/f"decoded/{r['decoded']:04}.png"
        assert digest(Image.open(image).convert('RGB').tobytes())==r['rgb_sha256']
        return image
    def thumbnail(g):
        name = OUT/f'g{g}.jpg'
        Image.open(photo(g)).convert('RGB').resize((320,180),Image.Resampling.LANCZOS).save(name,quality=91)
        return relative(name)
    panel = []
    def add(name,a,b,g,note,details,extra=None):
        assert 1<=a<=g<=b<=3235
        panel.append(dict(title=name,start=a,end=b,thumb=thumbnail(g),note=note,details=details,extra=extra))
    def item(label,g,p):
        return dict(label=label,g=g,path=relative(p))
    add('全編',1,3235,3055,'星空から草原、設計者の机、月面を経て火星へ。',[])
    cuts = read(MASTER/'cuts.json')['cuts']
    stats = read(MASTER/'cost.json')
    for i,g in enumerate([117,699,124,115,217,246,332],1):
        offset = sum(COUNTS[:i-1])
        entries = [item(CUTS[r['cut']-1],r['G'],MASTER/r['v4'])for r in cuts if r['scene']==i]
        add(TITLES[i-1],offset+1,offset+COUNTS[i-1],offset+g,NOTES[i-1],entries)
    for title,i,a,b,g,text,entries in FOCUS:
        base = sum(COUNTS[:i-1])
        add(title,a+base,b+base,g+base,text,[item(key,base+f,take(i)/'qa'/(name+'.png')) for f,key,name in entries])
    for i,title in enumerate(SEAMS,1):
        root = MASTER/f'{i}{i+1}'
        b = sum(COUNTS[:i])
        m = read(root/'motion.json')
        clip = read(root/'clip.json')
        assert sha(root/'boundary.mp4')==clip['sha256'] and clip['master']==FILM
        entries = [item('速度と加速度',b,root/'motion.png'),item('前後30コマ',b,root/'grid.png')]
        if i==5:
            entries.extend([item('月面固定',b+1,root/'fixed.png'),item('煙と透過',b+1,take(6)/'qa/transmission.png')])
        if i>1:
            path = take(i if i in [3,6] else i+1)/'qa'/('exit_exposure.png' if i in [3,6] else 'entry_exposure.png')
            entries.append(item('露光内の動き',b,path))
        else:
            entries.append(item('火星と題字',b,take(2)/'qa/shared/title.png'))
        speed = m['summary'][0]['v']['low']
        note = SEAM_TEXT[i-1]
        if i>1:
            note += f' 最低速度 {speed:.3f} m/s。位置・姿勢・画角と実接線の差は0。加速度の連続性は保証しない。'
        note += ' 復号の隣接輝度差は前・境界・後の順に '+' → '.join(f"{x['decoded']['y']:.3f}"for x in clip['frames'][14:17])+'。'
        add(title,b-14,b+15,b,note,entries,relative(root/'boundary.mp4'))
    compare = []
    for x in cuts:
        k = x['cut']
        compare.append(dict(g=x['G'],name=CUTS[k-1],v4=relative(MASTER/x['v4']),v3=relative(MASTER/x['v3']),
                            thumb=thumbnail(x['G']),sheet=relative(MASTER/f'cuts{(k-1)//8+1}.png'),old=x['v3_G']))
    info = dict(film=relative(FINAL),poster=relative(photo(3055)),panels=panel,cuts=compare,
                timing=[round(x['mean'],3)for x in stats['scenes']],credit=CREDIT)
    page = (HERE/'screening.html').read_text().replace('/*STYLE*/',(HERE/'screening.css').read_text())
    page = page.replace('/*PLAYER*/',(HERE/'screening.js').read_text())
    page = page.replace('/*PAYLOAD*/',json.dumps(info,ensure_ascii=False,allow_nan=False))
    (A/'Dear_Mars_credits_v4.txt').write_text(CREDIT)
    (A/'Dear_Mars_review_v4.html').write_text(page)
    print(len(page),'文字',len(panel),'区間',len(compare),'画')


if __name__=='__main__':
    main()
