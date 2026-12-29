"""両通しの復号像を、同じ動作・構図の時計と照合。31画と修正部の全コマを別々に残す。"""
from readout import *
from panels import crop
from panels import Image,ImageDraw,ImageFont,font
from collections import defaultdict

REF=BASE.parents[1]/'docs/opening-previs/storyboard-v5/frames'
KEYS=[
 (48,117,236,356),
 (110,170,451,560,598,649),
 (55,124,264),
 (115,196,307,423,465),
 (19,109,170,217),
 (45,98,246),
 (70,175,220,332,443,508)]
BONUS={
 1:[1,64,84,122,145,179,197,215,248,276,300,314,325,337,343,344,352,355,359,360],
 2:[1,4,12,13,35,62,226,368,370,371,390,418,432,468,499,516,*range(526,546),552,571,578,585,
    606,620,630,650,655,663,670,678,685,688,689,691,697,702,705,706,708,724],
 3:[1,20,43,76,105,141,189,201,211,238,272,296],
 4:[1,61,176,228,270,294,322,355,367,368,383,398,409,415,421,422,424,425,429,433,434,446,472,481,498,515,533,543,549],
 5:[1,65,100,137,164,192,227,240,244,255,262,263],
 6:[1,9,14,30,65,81,92,93,94,95,99,105,116,124,136,143,149,153,163,169,181,195,207,208,212,218,219,225,
    235,250,255,265,270,280,292,305,319,330,340,344,355,359,360],
 7:[1,8,15,30,45,60,86,111,150,193,271,299,351,415,487,525,545,560]}
SEGMENTS=[
 (1,305,360,'航跡が火星の暗部に溶ける'),(2,1,38,'題字から空へ'),
 (2,367,525,'風を受ける穂と奥の稜線'),(2,525,570,'押しつぶされる草と足の通過'),
 (2,571,648,'走者の右肩へ寄る'),(2,649,724,'引き、投擲、俯瞰'),
 (4,286,369,'鉛筆と手を追う'),(4,370,423,'設計図へ垂直に入る'),
 (4,424,514,'骨組みと起立'),(4,515,549,'発射台への接続'),
 (5,1,140,'発射準備と点火'),(5,141,263,'上昇から煙幕へ'),
 (6,1,88,'煙の奥の月面と靴跡'),(6,89,125,'旗の接地と飛砂'),(6,126,178,'両手の圧入から離手'),
 (6,179,234,'旗と地球、胸の通信装置'),(6,235,310,'着陸船と地球'),(6,311,360,'金面への寄り'),
 (7,1,120,'反射と操縦席'),(7,121,227,'窓の外へ')]

# 動作の比較に加え、同じ章内時刻にどこまで話が進むかも示す。
CHANGES=[
 (2,451,'風の中の穂先','低い位置から実の表面にピントを合わせ、奥の木々と稜線をぼかす。'),
 (2,grass.STRIKE-5,'右前脚が着く直前','接地の5コマ前。手前の草はまだ立っている。足裏が地表に触れた範囲から押し倒す。'),
 (2,613,'投げ手の右肩から','手と槍を手前に残し、走者の向こうにマンモスを捉える。'),
 (2,grass.output(grass.RELEASE)+3,'槍が手を離れる','肩越しで並走する時間は1.70秒。槍を放つ動作を32コマ早め、飛ぶ槍と共に横へ引く。'),
 (4,481,'紙面から浮かぶ骨組み','図面が収まる次のコマで骨組みが現れる。この章で立体化を87コマ早めた。'),
 (6,95,'旗先と足跡','接地直後。細かい砂の上に靴底の溝が残り、旗先の周りで粒が動き始める。'),
 (6,163,'宇宙飛行士を中心に回り込む','視点を上げながら回り、着陸船、地球、旗をそれぞれ見せる。'),
 (6,355,'金のバイザーと記録フィルム','両方とも同じ範囲を原寸で抜粋。金面に寄りながら粒状感や光のにじみを徐々に弱める。')]


def select():
    i=0
    for s,keys in enumerate(KEYS,1):
        for f in sorted(set(keys)|set(BONUS[s])):
            if f in keys:i+=1
            at=global_frame(s,f)
            k=round(source(s,f))
            yield dict(G=at,frame=f,scene=s,K=k,v4_G=OLD_OFFSETS[s-1]+k,cut=i if f in keys else None)
    assert i==31


def original():
    assert sha(ORIGINAL)==ORIGINAL_SHA
    dst=VAULT/'baseline/v4'
    dst.mkdir(exist_ok=True,parents=True)
    needed={r['v4_G']for r in select()}|{OLD_OFFSETS[s-1]+f for s,f,_,_ in CHANGES}
    if not all((dst/f'{g:04}.png').is_file() for g in needed):
        n=sum(BEFORE)
        for g,data in enumerate(blocks(ORIGINAL,'rgb24',1280,720,n),1):
            assert digest(data)==reference()[g-1]['rgb_sha256']
            if g in needed:
                a=np.frombuffer(data,dtype='uint8').reshape(720,1280,3)
                png(dst/f'{g:04}.png',cv2.cvtColor(a,cv2.COLOR_RGB2BGR))
    for g in needed:
        frame=picture(dst/f'{g:04}.png')
        assert digest(frame[:,:,::-1].tobytes())==reference()[g-1]['rgb_sha256']
    save(dst/'references.json',dict(source=sha(ORIGINAL),selection=list(select())))
    print('v4',len(needed),'照合')
    return dst


def highlights(folder,rows,old):
    w=832
    h=w*9//16
    left=66
    gap=24
    width=2*(w+left)+gap
    paper='#121315'
    ink='#f4f1ea'
    stone='#b5b6b8'
    accent='#ffaf7e'
    serif=Path('/System/Library/Fonts/Supplemental/Georgia.ttf')
    headline=ImageFont.truetype(serif,54) if serif.is_file() else font(51)
    dst=folder/'comparison'
    dst.mkdir(parents=True,exist_ok=True)
    key=[]
    for part,title in enumerate(['草原の追跡','設計図と月面']):
        height=190+4*(h+130)+62
        page=Image.new('RGB',(width,height),paper)
        pen=ImageDraw.Draw(page)
        pen.text((left,34),'Dear Mars',font=headline,fill=ink)
        pen.text((left+312,60),title,font=font(31),fill=accent)
        pen.text((width-left,76),f'演出比較     {part+1:02}   /   02',font=font(22),fill=stone,anchor='rm')
        pen.line((left,119,width-left,119),fill='#47403c',width=2)
        for i,ver in enumerate(['v4　監督レビュー版','v5　修正版']):
            pen.text((left+i*(w+gap),143),ver,font=font(22),fill=accent if i else stone)
        for band in range(4):
            number=4*part+band
            s,f,name,desc=CHANGES[number]
            top=190+band*(h+130)
            a=OLD_OFFSETS[s-1]+f
            b=global_frame(s,f)
            item=rows[b-1]
            assert item['frame']==f and item['scene']==s
            rect=(196,22,196+w,22+h)if number==7 else (0,0,1280,720)
            for i,(file,dig) in enumerate([(old/f'{a:04}.png',reference()[a-1]['rgb_sha256']),
                           (folder/f'decoded/{b:04}.png',item['rgb_sha256'])]):
                frame=picture(file)
                assert digest(frame[:,:,::-1].tobytes())==dig
                x,y,u,v=rect
                src=fit(frame[y:v,x:u],w)
                assert src.shape[:2]==(h,w)
                page.paste(Image.fromarray(cv2.cvtColor(src,cv2.COLOR_BGR2RGB)),(left+i*(w+gap),top))
            base=top+h+15
            pen.text((left,base+3),f'{number+1:02}',font=font(23),fill=accent)
            pen.text((left+60,base),name,font=font(27),fill=ink)
            stamp=f'SCENE  {s:02}     F{f:03}         v4   {timecode(a)}         v5   {timecode(b)}'
            pen.text((width-left,base+5),stamp,font=font(21),fill=stone,anchor='rt')
            assert pen.textlength(desc,font=font(22))<width-2*left-60
            pen.text((left+60,base+44),desc,font=font(22),fill=stone)
            key.append(dict(no=number+1,scene=s,F=f,v4_G=a,v5_G=b,rect=rect,
                            v4_rgb=reference()[a-1]['rgb_sha256'],v5_rgb=item['rgb_sha256']))
        pen.line((left,height-81,width-left,height-81),fill='#47403c',width=2)
        pen.text((left,height-58),'両版の章の開始から同じコマ数を経過した時点。時刻はそれぞれの本編の分・秒・コマ。',font=font(21),fill=stone)
        pen.text((width-left,height-58),'1280 × 720     /     30 FPS',font=font(20),fill=stone,anchor='rt')
        page.save(dst/f'changes-{part+1}.png',compress_level=6)
    save(dst/'changes.json',key)


def comparisons(folder,rows):
    old=original()
    if folder.parent.name=='C':highlights(folder,rows,old)
    dst=folder/'comparison'
    pairs=list(select())
    refs=sorted(REF.glob('*.jpg'))
    assert len(refs)==31
    scenes=defaultdict(list)
    for row in pairs:
        s,f,g,k,N=[row[tag]for tag in ('scene','frame','G','K','v4_G')]
        orig=old/f'{N:04}.png'
        new=folder/f'decoded/{g:04}.png'
        a,b=[picture(path)for path in (orig,new)]
        assert rows[g-1]['G']==g and rows[g-1]['frame']==f and rows[g-1]['scene']==s
        assert rows[g-1]['rgb_sha256']==digest(b[:,:,::-1].tobytes())
        row.update(before=sha(orig),after=sha(new),current=rows[g-1]['mean'],within=rows[g-1]['mae'])
        label=f"v5    F{f}   G{g}   {timecode(g)}"
        prior=f"v4    K{k}   G{N}   {timecode(N)}"
        if row['cut']:
            i=row['cut']
            j=refs[i-1]
            assert j.name.startswith(f'{i:02}_')
            row.update(board=j.name,board_sha256=sha(j))
            vis=picture(j)
            board=cv2.resize(vis,(1280,720),interpolation=cv2.INTER_AREA)
            grid(dst/f'cut{i:02}.png',f'CUT  {i:02}     SCENE  {s:02}',
                 [('絵コンテ',board),(prior,a),(label,b)],3,745,'左から絵コンテ、旧通し、今回の通し。同じ動きを見るため各章の撮影時計で対応づけている。')
        scenes[s].extend([(prior,orig),(label,new)])
    for s,images in sorted(scenes.items()):
        for i in range(0,len(images),10):
            batch=[(label,picture(path)) for label,path in images[i:i+10]]
            grid(dst/f's{s:02}-{i//10+1:02}.png',f'0{s}   左がv4、右がv5',batch,2,820)
    save(dst/'pairs.json',pairs)


def montage(folder,rows):
    dst=folder/'sequence'
    dst.mkdir(exist_ok=True)
    def still(g,w):
        pic=picture(folder/f'decoded/{g:04}.png')
        assert digest(pic[:,:,::-1].tobytes())==rows[g-1]['rgb_sha256']
        return fit(pic,w)
    def label(g):
        r=rows[g-1]
        return f"F{r['frame']:03}  G{g}   {timecode(g)}"
    scanned=[]
    for s,n in enumerate(LENGTHS,1):
        for i in range(1,n+1,60):
            group=range(global_frame(s,i),global_frame(s,min(n,i+59))+1)
            path=dst/f's{s:02}-{i:03}.png'
            grid(path,f'0{s}   全コマ     F{i}  –  F{i+len(group)-1}',[(label(g),still(g,265))for g in group],6,265)
            scanned+=list(group)
    assert scanned==list(range(1,len(rows)+1))
    for j,(s,a,b,name) in enumerate(SEGMENTS,1):
        for start in range(a,b+1,24):
            end=min(b,start+23)
            group=range(global_frame(s,start),global_frame(s,end)+1)
            path=folder/f'detail/{j:02}-{start:03}.png'
            grid(path,f'0{s}    {name}     F{start}  –  F{end}',[(label(g),still(g,504)) for g in group],4,504)
    overview=[]
    for s in range(1,8):
        times=np.linspace(1,LENGTHS[s-1],10,dtype=int)
        overview.extend([(f"0{s}   {timecode(global_frame(s,int(f)))}",still(global_frame(s,int(f)),218))for f in times])
    grid(folder/'overview.png','DEAR MARS     全7章',overview,10,218)


def brightness_graphs(folder,rows):
    for s,n in enumerate(LENGTHS,1):
        samples=rows[OFFSETS[s-1]:OFFSETS[s]]
        t=[r['frame']for r in samples]
        axes=[('画面の平均輝度',{'原画':[r['src_mean']for r in samples],'復号':[r['mean']for r in samples]}),
              ('前コマとの差',{'原画':[r['src_delta']or 0 for r in samples],'復号':[r['delta']or 0 for r in samples]}),
              ('画面の動き  px/f',{tag:[r.get('optical_px',[0,0,0])[k]for r in samples]for k,tag in enumerate(['中央値','上位10%の下限','上位1%の下限'])}),
              ('符号化の輝度誤差',{'平均絶対差':[r['mae']for r in samples]})]
        dst=folder/'levels'
        dst.mkdir(exist_ok=True)
        curves(dst/f's{s:02}.png',f'0{s}    画の変化と圧縮後の再現性',t,axes,range(1,n+1,60),'横軸は章の原画番号。通しの先頭は差と動きの比較対象がないため0を表示する。')


def check(stage,index):
    before(stage)
    assert stage in ('B','C')
    folder=book(stage,index)
    rows=read(folder/'frames.json')
    assert sha(folder/'frames.json')==read(folder/'readout.json')['frames']
    brightness_graphs(folder,rows)
    comparisons(folder,rows)
    print('比較と輝度',folder,flush=True)
    montage(folder,rows)
    proof={}
    for name in ('comparison','sequence','detail','levels'):
        proof[name]={f.name:sha(f) for f in sorted((folder/name).glob('*.png'))}
    save(folder/'sheets.json',dict(frames=len(rows),files=proof,script=sha(Path(__file__)),source=sha(folder/'frames.json')))
    print({k:len(v)for k,v in proof.items()})


if __name__=='__main__':
    if sys.argv[1:] == ['reference']:original()
    else:check(*sys.argv[1:])
