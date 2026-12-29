"""ローカル試写室。mp4と損失なし比較画像だけを相対参照し、見出し・注記・波形は同梱する。"""
import base64
from instruments import meter
import os
import re
import subprocess
from urllib.parse import quote
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
import numpy as np
from timeline import *
import gates
from director import cut

TRIAL=OUT/'master_tests/room'
EDIT=[
    ('赤い星',106,'星野から火星の縁へ寄り、そのまま草原へ。消失点の暗さと、光が残る幅を見比べます。',
     [(45,'星野'),(106,'銀色の断熱材'),(198,'火星の縁'),(299,'接近'),(345,'消失点')]),
    ('草原と槍',451,'風でしなる穂と、足音に合わせて画面全体が沈む瞬間を見比べます。肩越しでは手の甲と親指の位置を追えます。',
     [(397,'足音の始まり'),(451,'主穂と風'),(532,'着地直前'),(541,'接地'),(655,'肩越し'),(688,'離手')]),
    ('雲の上へ',213,'槍の進行方向をたどって月へ。雲の中で月の縁がほどけるところと、窓へ入る瞬間を確認できます。',
     [(5,'空へ'),(106,'雲の層'),(177,'月と星の位置'),(260,'窓へ')]),
    ('製図の夜',120,'冷たい窓の反射とランプの下の木目、顎に添えた指、図面の線が鉛筆の先から延びる様子を確認できます。',
     [(110,'思案'),(120,'机と灯り'),(230,'製図台'),(290,'筆記'),(307,'袖口'),(424,'機体の骨組み')]),
    ('点火と離昇',298,'旋回中に点火。離昇開始から約11.44秒でノズルが塔頂の高さを通過します。比較時は点火・離昇・煙の時点を合わせ、左の v5 の速度を区間ごとに変えます。',
     [(51,'散水'),(75,'旋回中の点火'),(201,'離昇開始'),(261,'2秒後'),(545,'塔頂通過'),(559,'減衰開始')]),
    ('月の静寂',183,'旗竿の先端が砂に触れるまでカメラは固定。足跡の陰と舞い上がる粒、両手で竿を押し込む動き、旗を回る視点を追えます。',
     [(75,'砂と靴跡'),(94,'初接触'),(104,'飛砂'),(128,'両手の圧入'),(183,'旗と着陸船'),(292,'周回')]),
    ('AURORA',232,'バイザーを満たす金色が機体へ移り、再び火星が現れます。窓の反射と光の変化を確認できます。',
     [(1,'バイザー'),(56,'背嚢と口金'),(95,'機内'),(184,'窓と外板'),(265,'AURORA'),(331,'噴射'),(453,'火星')])]
CAPTIONS=['静止画と素材','480p 試写','720p 本番','音響と権利','最終通し']
# 左はv6、右はv5。位置は0起点。旧版からの変換にも同じ折れ線を使う。
POINTS=[[0,0]]+[[HEAD[4]+r-1,OLD[4]+k-1] for r,k in
    ((1,1),(51,51),(75,144),(201,152),(261,212),(581,241),(604,264))]+[[cut.N,OLD[-1]]]


def data_url(blob,mime):
    return 'data:'+mime+';base64,'+base64.b64encode(blob).decode()

def thumbnail(path,w):
    a=cv2.imread(str(path))
    assert a is not None,path
    if a.shape[1]!=w:a=cv2.resize(a,(w,round(w*9/16)),interpolation=cv2.INTER_AREA)
    ok,photo=cv2.imencode('.jpg',a,[cv2.IMWRITE_JPEG_QUALITY,89])
    assert ok,path
    return data_url(photo,'image/jpeg')

def wave(path,count=920):
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',path,'-vn','-ar','12000','-ac','1','-f','f32le','-'])
    x=np.frombuffer(pcm,'<f4')
    assert len(x)>1.e6
    values=[]
    for segment in np.array_split(x,count):
        rms=np.mean(segment**2)**.5
        values.append(max(.09,float((.7*rms+.3*np.max(np.abs(segment)))**.47)))
    height=12./np.max(values)
    path=''.join(f'M{2*i+1} {13-height*r:.1f}v{2*height*r:.1f}'for i,r in enumerate(values))
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {count*2} 26" preserveAspectRatio="none"><path d="{path}" stroke="white" stroke-width="1.46"/></svg>'
    return data_url(svg.encode(),'image/svg+xml')

def demo():
    # 操作テスト限定。画はv5、尺は115.2秒。映画の審査や比較用素材には含めない。
    TRIAL.mkdir(parents=True,exist_ok=True)
    p=TRIAL/'controls_1152.mp4'
    if not p.is_file():
        subprocess.run(['ffmpeg','-nostdin','-v','error','-i',OLD_SFX,'-i',OUT/'rescore/master.wav',
            '-map','0:v','-map','1:a','-vf','scale=640:360,tpad=stop_mode=clone:stop_duration=17',
            '-t','115.200','-c:v','libx264','-crf','17','-preset','ultrafast','-pix_fmt','yuv420p',
            '-c:a','aac','-b:a','192k','-movflags','+faststart',p],check=True)
    return p

def place(item):
    s=item['scene']
    for f in item['frames']:
        if s and isinstance(f,int) and 1<=f<=AFTER[s-1]:return number(s,f)-1
        if not isinstance(f,list):continue
        if s and isinstance(f[1],int) and 1<=f[1]<=AFTER[s-1]:return number(s,f[1])-1
        if isinstance(f[0],str) and len(f)>2:
            point=re.search(r'(?:S|Scene\s*)([1-7])\D+?F(\d+)',f[2])
            if point:
                scene,k=map(int,point.groups())
                if 1<=k<=AFTER[scene-1]:return number(scene,k)-1
    return 197

def report(letter):
    data=gates.history(letter)
    test=CAPTIONS[gates.ORDER.index(letter)]
    text='\n\n―　―　―\n\n'.join((BASE/a['file']).read_text()for a in reversed(data))
    return dict(label=test,key=letter,count=len(data),text=text,
        status=('PASS'if data[-1]['passed']else'FAIL')if data else '審査待ち')

def sound_index():
    names = dict(vent='低い風', jet='ジェットエンジン', grass='草を渡る風', thud='地面への衝撃',
                 crush='草を踏む音', launch='発射場の地響き', gravel='砂利の足音', snort='鼻息',
                 trumpet='象の鳴き声', swish='竹の風切り', room='部屋の空気', surf='波',
                 graphite='鉛筆', ruler='定規', switch='スイッチ', metal='金属の響き',
                 beep='電子音', hose='ホースの放水', cascade='滝の水', crackle='小型ロケットの噴射',
                 steam='蒸気', mask='マスク内の呼吸', radio='無線の終話音')
    rights=read(OUT/'rescore/rights.json')
    use=read(OUT/'rescore/placements.json')
    assert set(rights)==set(names) and len(use)==sum(x['count']for x in rights.values())
    sources=[]
    for key,name in names.items():
        item=rights[key]
        info=item['metadata']
        assert info['license_url'].endswith('/publicdomain/zero/1.0/')
        assert info['url'].startswith('https://freesound.org/people/')
        sources.append(dict(key=key,name=name,count=item['count'],author=info['author'],
                            title=info['title'],url=info['url']))
    events=[]
    for item in use:
        ev=item['event']
        assert item['start_sample']==(ev['frame']-1)*1600
        events.append(dict(source=item['source'],frame=ev['frame'],label=ev['label']))
    return dict(sources=sources,events=events)

def build(mode='trial'):
    assert mode in ('trial','screen','final','archive')
    trial=mode=='trial'
    pack=mode=='archive'
    if not trial:gates.approvals('E' if mode=='screen' else 'Z')
    old=OLD_SFX
    if trial:sound=silent=demo()
    else:sound,silent=SOUND,SILENT
    destination=TRIAL/'index.html' if trial else ROOM
    files={}
    def link(p):
        assert p.is_file(),p
        if pack:
            if p.suffix=='.mp4':name=p.name
            else:name=str(p.relative_to(OUT))
            assert files.get(name,p)==p
            files[name]=p
            return quote(name)
        return quote(os.path.relpath(p,destination.parent))
    def media(p):return dict(url=link(p),size=f'{p.stat().st_size/1.e6:.1f} MB')
    def photo(s,f,w):
        file=plate(s,min(BEFORE[s-1],f)) if trial else gates.book('C',len(gates.history('C')))/'show/plates'/f'{cut.frame(s,f):04}.png'
        return thumbnail(file,w)
    reels=[]
    for s,(label,still,notes,cues) in enumerate(EDIT,1):
        reels.append(dict(name=label,photo=photo(s,still,292),note=notes,begin=cut.BOUNDARIES[s-1],end=cut.BOUNDARIES[s],
            old=OLD[s-1],past=OLD[s],cues=[dict(k=cut.frame(s,f)-1,text=t)for f,t in cues]))
    journal=read(OUT/'iterations/ledger.json')
    entries=[]
    for row in journal['iterations']:
        r={k:row[k]for k in ('id','scene','title','kit','change','status','next','takes')}
        r.update(jump=place(row),latest=row['id']in journal['last'].values(),review=(BASE/row['review']).read_text())
        pairs=[]
        for sample,spec in zip(row['analysis']['pairs'],row['frames'],strict=True):
            file=BASE/sample['pair']
            assert sha(file)==sample['sha'][-1]
            name=sample['title']
            target=r['jump']
            point=re.search(r'(?:S|Scene\s*)([1-7])\D+?F(\d+)',name)
            if point:s,f=map(int,point.groups())
            else:
                s=row['scene']
                frame=re.findall(r'F(\d+)',name)
                f=int(frame[-1]) if frame else 0
            if s and 1<=f<=AFTER[s-1]:target=number(s,f)-1
            takes=row['takes']
            if isinstance(spec,list):
                if len(spec)==5:takes=spec[3:5]
                if isinstance(spec[0],str)and spec[0].startswith('scene'):
                    folders=[path.split('/')[1]+(' / '+path.split('/')[2] if path.split('/')[2] not in ('frames','views') else '') for path in spec[:2]]
                    if folders[0]!=folders[1]:takes=folders
            pairs.append(dict(url=link(file),text=name,k=target,takes=takes))
        r['pairs']=pairs
        entries.append(r)
    from supplement import supplements
    entries.extend(supplements(link))
    for item in entries:
        physical=item.get('clock')=='physical'
        def project(k):
            if physical:
                assert HEAD[4]+cut.SHIFT<=k<HEAD[5]
                return k-cut.SHIFT
            return cut.project(k+1)-1
        item['jump']=project(item['jump'])
        for pair in item['pairs']:
            pair['k']=project(pair['k'])
            assert 0<=pair['k']<cut.N
        assert 0<=item['jump']<cut.N
    opt=read(OUT/'rescore/audio.json')
    if not trial:
        assert read(OUT/'rescore/mux.json')['sha256']==sha(sound) and opt['samples']==cut.N*1600
        assert opt['clipped']==0 and opt['peak4_db']<0
    proof='確認用の仮映像。実際の本編は完成後に読み込みます。'if trial else (
        f'映像　1280 × 720、30 fps、{cut.N:,}コマ、{cut.N/30:.3f}秒。Cycles Metal、OpenImageDenoise、シャッター0.5。\n'
        f'音響　48 kHz、{opt["events"]}キュー。完成版のAACを復号して {opt["lufs"]} LUFS、4倍補間ピーク {opt["peak4_db"]} dBFS、クリップ {opt["clipped"]}。\n'
        f'比較　左右とも同じ速度で見る場合は v5 または v6 のタブを使います。第5章の比較表示は出来事を合わせるため、v5の再生間隔が変わります。\n\n'
        f'音声入り v6　SHA-256\n{sha(sound)}\n無音 v6　SHA-256\n{sha(silent)}\n音声入り v5　SHA-256\n{sha(old)}\n'
    )
    reports=[report(letter)for letter in gates.ORDER]
    program=dict(trial=trial,edits=entries,reels=reels,points=POINTS,master=media(silent),credits=sound_index(),
        six=media(sound),five=media(old),poster=photo(1,299,1280),
        wave6=wave(sound),wave5=wave(old),audit=proof,reports=reports,graphs=meter(sound,trial))
    html=(HERE/'room.html').read_text()
    data=json.dumps(program,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    script='\n'.join((HERE/name).read_text() for name in ['frame_nav.js','room.js','twin_crop.js','signal.js'])
    for key,val in [('css',(HERE/'room.css').read_text()),('js',script),('data',data)]:
        marker='/*'+key+'*/'
        assert html.count(marker)==1
        html=html.replace(marker,val)
    if pack:
        target=MASTER/'Dear_Mars_v6_review.zip'
        with ZipFile(target,'w',compression=ZIP_STORED,allowZip64=True)as z:
            z.writestr('index.html',html,compress_type=ZIP_DEFLATED)
            for name,p in files.items():z.write(p,name)
        from parcel import verify_bundle
        count,size=verify_bundle(target,{**files,'index.html':html.encode('utf-8')})
        assert count==len(files)+1
        print('VERIFIED archive',count,size,flush=True)
        destination=target
    else:
        destination.parent.mkdir(exist_ok=True,parents=True)
        tmp=destination.with_suffix('.building')
        tmp.write_text(html)
        tmp.replace(destination)
    print('VERIFIED',destination,sha(destination),len(entries),sum(len(r['pairs'])for r in entries),flush=True)
    return destination

if __name__=='__main__':build(*sys.argv[1:])
