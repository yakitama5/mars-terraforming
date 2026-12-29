"""オフライン試写用に時計・索引とサムネイルをHTMLへ埋め込む。動画とクレジットは同じフォルダ。"""
import base64
import bisect
import math
from compare import *

HTML=MASTER/'Dear_Mars_review_v5.html'
CREDITS=MASTER/'Dear_Mars_credits_v5.txt'
AUDIO=SRC/'audio'
CUES=AUDIO/'audio_cues_v5.json'
MANIFEST=AUDIO/'sfx_cache/sfx_manifest.json'
SHEETS=[MEDIA/f'changes-{i}.png' for i in (1,2)]
TITLES=['火星への航路','草原の追跡','海を照らす月','紙の上の宇宙','点火、そして離床','月面の旗','ふたたび火星へ']
HERO=[121,598,175,176,167,261,380]


def chapter(t):
    return bisect.bisect_left(OFFSETS,t)


def jpeg(bgr,w,q=91):
    good,compressed=cv2.imencode('.jpg',cv2.resize(bgr,(w,round(w*9/16)),interpolation=cv2.INTER_AREA),
                                [cv2.IMWRITE_JPEG_QUALITY,q,cv2.IMWRITE_JPEG_OPTIMIZE,1])
    assert good
    return 'data:image/jpeg;base64,'+base64.b64encode(compressed.tobytes()).decode()


def events():
    tps=grass.output(grass.TPS)
    draw=grass.output(grass.DRAW)
    release=grass.output(grass.RELEASE)
    return [
       (2,451,389,501,'風に揺れる穂','穂先の位置と被写界深度'),
       (2,grass.STRIKE,521,557,'最初の一歩','接地前の15コマと踏み込み'),
       (2,tps,557,draw,'狩人の右肩','背中から槍へ抜ける視線'),
       (2,release,tps,grass.END,'槍を放つ','並走から投擲、横俯瞰へ'),
       (4,plan.WIRE,350,plan.BUILT,'図面から立体へ','描き終わりと骨組みの起立'),
       (6,94,24,132,'粉の月面','靴跡、接地、舞い上がる砂'),
       (6,212,109,360,'宇宙飛行士を巡る','両手を離し、通信から金面へ'),
       (6,143,-19,420,'記録フィルム','煙の中から金バイザーまで')]


def build_cues():
    c=read(CUES)
    assert c['fps']==30
    manifest=read(MANIFEST)
    sounds=[]
    for i,e in enumerate(c['cues']):
        key=e['cue_id']
        f=e['frame']
        m=manifest[key]
        length=e.get('duration_sec',m['duration_sec'])
        if not e.get('loop',False):length=min(length,m['duration_sec'])
        sounds.append(dict(id=key,g=f,end=min(sum(LENGTHS),f-1+math.ceil(length*30)),scene=chapter(f),
           name=e.get('label') or e.get('name') or e.get('description') or key,
           volume=e.get('volume_db',0),band=[e.get('highpass_hz'),e.get('lowpass_hz')],i=i+1))
    assert set(s['scene']for s in sounds)==set(range(1,8))
    return sorted(sounds,key=lambda x:x['g'])


def program(img,frames,sounds,urls):
    lookup=[round(r['old_G'])for r in frames]
    assert lookup==sorted(set(lookup)) and len(lookup)==sum(LENGTHS)
    def card(title,note,first,last,key,scene):
        assert 1<=first<=key<=last<=len(frames)
        return dict(title=title,note=note,a=first,b=last,frame=key,scene=scene,thumb=jpeg(img(key),248,87))
    chapters=[card(TITLES[i],f'SCENE  {i+1:02}',OFFSETS[i]+1,OFFSETS[i+1],OFFSETS[i]+f,i+1)for i,f in enumerate(HERO)]
    notes=[card(title,desc,OFFSETS[s-1]+a,OFFSETS[s-1]+b,OFFSETS[s-1]+f,s)for s,f,a,b,title,desc in events()]
    transitions=[]
    for i,title in enumerate(['火星と題字','草原から夕景へ','海から書斎へ','設計図と発射台','煙から月面へ','金バイザー'],1):
        edge=OFFSETS[i]
        transitions.append(card(title,f'0{i} → 0{i+1}  ·  前後15コマ',edge-14,edge+15,edge,i))
    return dict(scenes=chapters,notes=notes,edits=transitions,sounds=sounds,marks=OFFSETS,oldMarks=OLD_OFFSETS,
                match=lookup,urls=urls,cover=jpeg(img(global_frame(7,380)),1280,95))


def template(program,path):
    html=(HERE/'room.html').read_text()
    result=html.replace('/*STYLE*/',(HERE/'room.css').read_text()).replace('/*SCRIPT*/',(HERE/'room.js').read_text())
    data=json.dumps(program,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('</','<\\/')
    path.write_text(result.replace('/*DATA*/',data))
    return {p.name:sha(p)for p in (HERE/'room.html',HERE/'room.css',HERE/'room.js',Path(__file__))}


def recordings(key,manifest,stack=()):
    if key in stack:raise ValueError("循環する素材参照 "+key)
    node=manifest[key]
    source=node.get('source_cues',[])
    if source:
        assert isinstance(source,list)
        return sorted({origin for k in source for origin in recordings(k,manifest,(*stack,key))})
    return [key]


def sound_credits(sounds,info):
    refs={s['id']:recordings(s['id'],info)for s in sounds}
    roots=sorted(set(k for items in refs.values()for k in items))
    audio={k:f'R{i:02}'for i,k in enumerate(roots,1)}
    printed=['効果音','Freesound で CC0 1.0 と表示された録音を使用。作品に合わせて切り出し、帯域、長さ、音量、定位、フェードを調整。',
             'https://creativecommons.org/publicdomain/zero/1.0/','']
    for k in roots:
        item=info[k]
        if item['provider']=='freesound':
            meta=item['public_metadata']
            assert item['source_url']==meta['url'] and item['license']==meta['license_url']
            printed.extend([f"{audio[k]}  {meta['title']} ／ {meta['author']}  (CC0)",item['source_url']])
        else:
            printed.append(f"{audio[k]}  {k} ／ {item['provider']} ／ {item['license']}")
    printed+=['','効果音の開始位置',
              '分・秒・コマは0始まり、G は通し、F は章内で1始まり。R は上の素材番号。']
    for i,s in enumerate(sounds,1):
        g,n=s['g'],s['scene']
        tag='・'.join(audio[k]for k in refs[s['id']])
        tc=f'{(g-1)//1800:02}:{(g-1)//30%60:02}:{(g-1)%30:02}'
        printed.append(f"{i:02}  {tc}  G{g:04}  S{n} F{g-OFFSETS[n-1]:03}  {s['name']}  {tag}")
    return printed


def credits(sounds):
    original=(ORIGINAL.parent/'Dear_Mars_credits_v4.txt').read_text()
    old=original.split('\n',2)[2]
    sfx=sound_credits(sounds,read(MANIFEST))
    body='Dear Mars　オープニング映像 v5\n1280×720　30 fps　3,116コマ　無音版・効果音版\n'
    CREDITS.write_text(body+'\n'+old.strip('\n')+'\n\n'+'\n'.join(sfx)+'\n')


def gallery(index):
    refs=before('E')
    folder=book('E',index)
    frames=read(MASTER/'frames.json')
    movies=dict(sfx=SOUND,silent=SILENT,old=PRIOR,pair=CROSS)
    assert all(p.is_file()for p in movies.values())
    urls={k:str(p.relative_to(MASTER))for k,p in movies.items()}
    cdir=book('C',pass_record('C').stem[1:])
    receipt=read(cdir/'submission.json')
    for path in SHEETS:
        rel='comparison/'+path.name
        assert receipt['files'][rel]==sha(cdir/rel)
        bind(cdir/rel,path)
    def img(g):
        b=picture(cdir/f'decoded/{g:04}.png')
        assert digest(b[:,:,::-1].tobytes())==frames[g-1]['rgb_sha256']
        return b
    sounds=build_cues()
    result=program(img,frames,sounds,urls)
    credits(sounds)
    inputs=template(result,HTML)
    save(folder/'room.json',dict(approvals=refs,html=sha(HTML),inputs=inputs,cues=sha(CUES),n=len(sounds),
         sheets={p.name:sha(p)for p in SHEETS},movies={k:sha(p)for k,p in movies.items()},credits=sha(CREDITS)))
    print(HTML,len(sounds),sha(HTML))


if __name__=='__main__':gallery(*sys.argv[1:])
