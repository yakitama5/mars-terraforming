"""審査用。全画面と切り出し、検査用別視点と本線を分けて保存する。"""
from grade06 import *
from shots06 import DECK,PRIMARY
def scene(folder,qa,group):
    pic=lambda t:image(folder,t,group)
    def views(label,title,times,rect=None,n=3,rows=4,size=(491,276)):
        entries=[]
        for t in times:
            im=pic(t)
            if rect:im=im.crop(rect(t)if callable(rect)else rect)
            entries.append((f't{t}  |  G{G0+t}',im))
        pages(qa,label,title,entries,n,rows,size)
    views('overview','月面　全原画　t0は前作終端の同時刻検査',PRIMARY)
    prev=[(f'S5 f{t}  G{t+2052}',image(LAST5,t,'frames'))for t in range(249,264)]
    nxt=[(f'S6 t{t}  G{t+2315}',pic(t))for t in range(1,16)]
    pages(qa,'boundary','入口　前作本番末尾15コマと月面の原画先頭15コマ　重複なし',prev+nxt,5,3,(376,212))
    views('shadow','打ち込む前の影　同じ座標を切り出し',[30,45,60,72,82,85,88,91,93,94],(522,0,1122,260),2,5,(750,325))
    views('impact','実接触と主群　94fから初めて侵入する',range(89,107),(124,90,917,710),2,3,(699,546))
    views('load','押し込み　上手、下手、肩、膝、根元の同時投影',range(121,154),(270,0,980,720),3,3,(550,558))
    views('hands','把持から開放　右を先に、左を遅らせて開く',[121,124,130,136,143,149,*range(151,189)],(450,130,851,543),4,3,(400,412))
    views('plume','二度目の飛散と着地　上辺の黒は実際の腕と竿の影',range(124,158),(533,513,879,720),3,5,(520,311))
    views('speak','右の指腹が胸のダイヤルに接触してから戻る　示指の裏側は別角度も参照',[188,194,198,200,202,*range(203,225),226,229,236],(401,152,864,571),3,4,(510,462))
    views('rising','地球がヘルメットの裏から現れる　先端とバイザーの抜け',[136,145,153,162,168,*range(169,192),194,196,200,204,212],(376,0,827,352),4,4,(450,351))
    views('sky','聴く・視線を上げる・寄りながら胸を返す',[204,212,226,236,248,256,266,278,288,300,312,324,336,345,352,358,359,360],None,2,3,(780,439))
    views('gold','金蒸着面と稜線・装具の反射',[136,181,212,240,266,288,312,324,336,345,352,360],(458,0,864,461),4,3,(427,485))
    ref=Image.open(HOME/'references/AS11-40-5878.jpg').convert('RGB')
    old=lambda f:Image.open(OLD6/f'{f:04}.png').convert('RGB')
    sheets=[('Apollo 11 | AS11-40-5878',ref),('v3 / 96',old(96)),('v4 / 82',pic(82)),
            ('Apollo 11 / soil',ref.crop((0,0,ref.width//3,ref.height//2))),('v3 / 96',old(96).crop((300,250,900,700))),('v4 / 82',pic(82).crop((270,252,870,702)))]
    pages(qa,'powder','粉と小塊　NASA資料は比較専用、版ごとに光と画角が異なる',sheets,3,2,(600,455))
    entries=[]
    for t in [82,136]:
        for take in ['field01','field02','field03']:
            entries.append((f'{take}  t{t}',image(HOME/take,t)))
        entries.append((f'candidate  t{t}',pic(t)))
    pages(qa,'process','検討原画　地面・低角の影・両手・地球の抜け',entries,2,4,(796,448))
    entries=[]
    for v,f in [(29,29),(75,82),(104,93),(105,94),(108,98),(113,102),(122,111),(132,125),(143,136),(156,149),(175,170),(200,212),(240,278)]:
        entries.extend([(f'v3 / {v}',old(v)),(f'v4 / {f}',pic(f))])
    pages(qa,'legacy','旧原画との演技対応　速度・尺が違うので時刻一致の比較ではない',entries,2,4,(744,419))
    for control in DECK['contact']:
        entries=[(f't{f}   {control}',image(folder,f,control))for f in DECK['contact'][control]]
        pages(qa,'detail_'+control,'検査カメラ　'+dict(tips='両手と竿先側',rear='反対側の掌と肘',console='胸部操作　示指の側面',boots='靴の接地と膝')[control],entries,2,4,(760,428))
        if control in ('tips','rear','console'):
            entries=[(label+' / display sqrt',Image.fromarray(np.rint(255*np.sqrt(np.asarray(im,'f')/255)).astype('uint8')))for label,im in entries]
            pages(qa,'lift_'+control,'暗部検査用　表示RGBの平方根　撮影条件・原画は不変',entries,2,4,(760,428))
def metrics(folder,qa,group):
    fields={}
    for key in ['oldT','raw','lunar','reverse','repeat']:
        fields[key]=comparison(folder,group,qa,key,boost=32 if key in ('raw','oldT')else 8)
    for key in ['left','right','noarms','nopost']:
        fields[key]=comparison(folder,group,qa,key,(510,0,1130,311))
    for key in ['nodust','fine','flat']:
        fields[key]=comparison(folder,group,qa,key,lambda t:(95,91,986,720)if t<=109 else (546,505,885,720),boost=8)
    for key in ['ground','suit','sky','plain','nolander']:
        fields[key]=comparison(folder,group,qa,key,(466,42,867,441),boost=12)
    summary=[]
    for f in PRIMARY:
        a=image(folder,f,group);meta=read(folder/group/f'{f:04}.json')
        Y=y(a)
        bright=Y[34:450,432:755]
        summary.append(dict(frame=f,seconds=meta['seconds'],y=ranges(Y),clip_white=float((Y>251).mean()),region_white=float((bright>251).mean()),below_4=float((Y<4).mean())))
    dump(qa/'levels.json',summary)
    dump(qa/'controls.json',fields)
    print('VERIFIED controls',{k:len(v)for k,v in fields.items()})
def sky(folder,qa):
    rows=read(folder/'visibility.json')
    t=np.array([r['t']for r in rows])
    visible=np.array([r['visible']/r['rays']for r in rows])
    mask=t>=120.
    report=dict(first=t[visible>0].min(),clear=t[visible==1].min(),falls=int((np.diff(visible)<0).sum()),minimum_clearance=min(r['edge_px']for r in rows if 121<=r['t']<=190))
    plot(qa/'planet.png','地球の視線と遮蔽　ヘルメット・手・旗の実面を通る可視率',t[mask],[
       ('ratio',dict(visible=visible[mask],**{k:np.array([r['blocked'][k]/r['rays']for r in rows])[mask]for k in ('suit','helmet','visor','flag')})),
       ('px',dict(helmet_to_pole=np.array([r['edge_px']for r in rows])[mask])),
       ('px',{k:np.array([r['center'][j]for r in rows])[mask]for j,k in enumerate(('x','y'))})],[136,169,181,190,204])
    dump(qa/'planet.json',report)
    print('STEP planet',report)
if __name__=='__main__':
    folder=HOME/sys.argv[1];qa=folder/'qa';qa.mkdir(exist_ok=True)
    scene(folder,qa,'main')
    metrics(folder,qa,'main')
    sky(HOME/'sky05',qa)
