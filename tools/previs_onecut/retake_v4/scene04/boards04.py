"""本光・復号を同寸で対置。追跡中心の補間は切り出しにだけ使用、映像自体の時刻補間はしない。"""
from screen04 import *

class Board:
    def __init__(self,take):
        self.take=take
        self.qa=take/'qa'
        self.out=self.qa/'sheets'
        self.out.mkdir(exist_ok=True)
        self.scale=np.divide(read(take/'settings.json')['resolution'],[1280,720])
        self.hands=read(HAND/'projected.json')
        self.tips={r['frame']:r['projection']for r in read(HAND/'tip.json')['rows']}
        self.light=read(self.qa/'light.json')['rows']
        self.files={}
        self.tracks={}
    def fit(self,im,bounds):
        x,y,w,h=bounds
        l,t=np.round(self.scale*[x-w/2,y-h/2]).astype(int)
        W,H=np.round(self.scale*[w,h]).astype(int)
        l=min(max(l,0),im.width-W)
        t=min(max(t,0),im.height-H)
        return im.crop((int(l),int(t),int(l+W),int(t+H)))
    def hand(self,f,k):
        return np.array([np.interp(f,[v['f']for v in self.hands],[v[k]['center'][j]for v in self.hands])for j in (0,1)])
    def pointer(self,f):
        eye=self.light[f-1].get('eye')
        return np.divide(eye['at'],self.scale)if eye else [910,285]
    def orient(self,f,key):
        if key=='head':return (*self.pointer(f),264,210)
        if key=='jaw':return (959,382,420,358)
        if key=='desk':return (834,456,770,498)
        if key=='left':return (*self.hand(f,'L_Index3'),270,232)
        if key=='right':return (*(.6*self.hand(f,'R_Index3')+.4*self.hand(f,'R_Thumb3')),245,210)
        if key=='line':return (746,450,635,455)
        if key=='tip':return (*self.tips[f],229,174)
        if key=='leave':return (840,483,880,474)
        if key=='rule':return (*self.hand(f,'L_Index3'),470,320)
        if key=='rig':return (692,359,472,710)
        if key=='seam':
            x,y=T[f]['targets']['joint']
            return (x+34,y+28,328,306)
        if key=='lamp':return (224,411,448,490)
        if key=='column':return (300,360,600,704)
        if key=='horizon':return (640,114,1280,228)
        raise KeyError(key)
    def pages(self,label,title,frames,groups,cols,rows,size,region=None):
        entries=[]
        first=None
        anchors={}
        sheets=[]
        frames=list(frames)
        assert cols*rows%len(groups)==0
        for f in frames:
            first=f if first is None else first
            for key in groups:
                if key=='still':im=image(STILL,f)
                elif key=='v3':im=image(STILL,f,'v3')
                else:im=image(self.take,f,key)
                if region:
                    bounds=self.orient(f,region)
                    anchors[f]=np.array(bounds).tolist()
                    im=self.fit(im,bounds)
                entries.append((f'{key}   F{f}',im))
            if len(entries)>=cols*rows or f==frames[-1]:
                dest=self.out/f'{label}_{first:04}-{f:04}.png'
                sheet(dest,title,entries,cols,size)
                sheets.append(dest.name)
                entries=[]
                first=None
        self.files[label]=dict(frames=frames,groups=list(groups),pages=sheets,regions_1280=anchors)
    def viewing(self):
        groups=('frames','decoded')
        pair='　左から原画・復号の順'
        self.pages('all','全コマ　復号',range(1,637),('decoded',),6,8,(256,144))
        self.pages('raw','全コマ　原画',range(1,637),('frames',),6,8,(256,144))
        self.pages('window','光帯から窓へ'+pair,range(1,88),groups,4,5,(427,240))
        self.pages('column','窓枠・柱の初出'+pair,range(17,64),groups,4,4,(387,450),'column')
        self.pages('lamp','卓上灯と月の離隔'+pair,range(54,144),groups,4,5,(376,410),'lamp')
        self.pages('jaw','左手の顎支持'+pair,range(87,155),groups,4,5,(420,358),'jaw')
        self.pages('eye','眼と顔　反射と視線'+pair,range(123,186),groups,4,5,(396,315),'head')
        for tag,title,dims in [('desk','固定倍率の手元',(500,324)),('left','左示指・顎から定規へ',(405,348)),('right','右のつまみと持替え',(420,360))]:
            self.pages(tag,title+pair,range(87,236),groups,4,5,dims,tag)
        self.pages('contact','手首の反転と支持交代'+pair,range(189,205),groups,2,4,(735,630),'right')
        self.pages('stroke','紙と定規・支持する左手'+pair,range(236,319),groups,4,5,(508,364),'line')
        self.pages('graphite','鉛筆先と線分'+pair,range(251,317),groups,4,5,(458,348),'tip')
        self.pages('nib','離紙と退避'+pair,range(265,319),groups,4,5,(420,360),'right')
        self.pages('leave','退避の時期と画面下縁'+pair,range(319,451),groups,4,5,(500,272),'leave')
        self.pages('rule','定規の退避と画外への抜け'+pair,range(319,439),groups,4,5,(470,320),'rule')
        self.pages('paper','正立真俯瞰と骨格への移行'+pair,range(451,521),groups,4,5,(488,275))
        self.pages('rig','骨格から外殻へ　塔腕と組立'+pair,range(510,637),groups,4,3,(382,575),'rig')
        self.pages('seam','下段の継ぎ目と塔の動き'+pair,range(520,637),groups,4,4,(404,377),'seam')
        self.pages('horizon','射場の水平線'+pair,range(620,637),groups,2,6,(992,177),'horizon')
        self.pages('launch','予拍と最初のカウント'+pair,range(570,637),groups,4,5,(472,266))
        expected=[r['f']for r in read(self.qa/'poses.json')['rows']if r['still']and r['f']>0]
        self.pages('compare','承認静止720p ・ 試写用原画 ・ 復号',expected,('still','frames','decoded'),3,5,(554,312))
        keys=[f for f in (57,87,111,115,130,145,164,176,182,196,215,250,270,289,307,313,345,381,411,450,490,510,511,559,570,585,600,610,629,630,635,636)if (FORMER/f'{f:04}.png').exists()]
        if keys:self.pages('former','旧版の同番号・今回の復号　動作時刻は改訂あり',keys,('v3','decoded'),2,4,(690,388))
        self.pages('switch','表示切替の前後　窓・人物・道具・海と発射台'+pair,
                sorted(set(i for n in (17,57,164,196,294,495,511,575,630,634)for i in range(n-2,n+3)if 1<=i<=636)),
                groups,2,5,(640,360))
        dump(self.qa/'boards.json',self.files)
    def watches(self):
        # 画面上は追跡せず固定倍率で比較。任意の動き補正による自然さの誤認を避ける。
        meta={}
        for key,start,end,bounds in [('expression',87,235,(825,374,830,586)),('pencil',164,218,(773,475,452,308)),
                              ('drawing',247,330,(740,420,750,556)),('retreat',319,435,(756,422,1000,580)),
                              ('rise',510,636,(677,360,580,720))]:
            def frames():
                for f in range(start,end+1):
                    h=504
                    w=2*round(h*bounds[2]/(2*bounds[3]))
                    board=Image.new('RGB',(2*w+12,h+40),BG)
                    d=ImageDraw.Draw(board)
                    for i,group in enumerate(('frames','decoded')):
                        part=self.fit(image(self.take,f,group),bounds)
                        x=(w+12)*i
                        board.paste(part.resize((w,h),Image.Resampling.LANCZOS),(x,0))
                        d.text((x+8,h+10),f'{group}     F{f}    G{1416+f}',font=FONT,fill=WHITE)
                    yield board
            dest=self.qa/(key+'.mp4')
            meta[key]=dict(start=start,end=end,box=bounds,**replay.play(dest,frames(),end-start+1))
        dump(self.qa/'excerpts.json',meta)
    def outliers(self):
        ranked=[]
        cols=np.array_split(np.arange(round(1280*self.scale[0])),32)
        rows=np.array_split(np.arange(round(720*self.scale[1])),18)
        for a,b in CUTS:
            valid=[r for r in self.light[a-1:b]if 'pulse'in r]
            for key in ('peak','absolute','mean'):
                for i in range(2):
                    best=max(valid,key=lambda r:abs(r['pulse'][i][key]))
                    f=best['frame']
                    if f not in ranked:ranked.append(f)
        for j in range(0,len(ranked),5):
            items=[]
            for f in ranked[j:j+5]:
                r=self.light[f-1]['pulse'][1]
                p=[cols[r['col']].mean()/self.scale[0],rows[r['row']].mean()/self.scale[1]]
                for n in (f-1,f,f+1):
                    part=self.fit(image(self.take,n,'decoded'),(*p,292,210))
                    items.append((f'F{n}    focus F{f}',part))
            sheet(self.qa/f'outliers_{j//5+1}.png','明暗変化の大きい箇所　復号の前後1コマを対照',items,3,(470,338))
        dump(self.qa/'outliers.json',ranked)
if __name__=='__main__':
    b=Board(CACHE/sys.argv[1])
    b.outliers()
    b.viewing()
    b.watches()

