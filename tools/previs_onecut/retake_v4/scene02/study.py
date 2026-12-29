"""公開動画の画素観察。生データ、輪郭由来の仮説、欠測を区別する。"""
from pathlib import Path
import hashlib,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2]/'assets/v4_retake_assets/scene02/references'
STUDY=ROOT/'study_only'
FONT=ImageFont.truetype('/System/Library/Fonts/SFNSMono.ttf',14)
# 画面左に見える腰側の稜線を探索する窓。速度差のある動画は独立に指定。
LANDMARKS={1:[(14,-24),(24,26),(34,72),(44,121),(54,170),(64,219),(74,267),(85,320)],
           2:[(26,-32),(48,1),(96,69),(120,104),(139,133),(168,171),(192,205),(216,238),(252,288)]}


def clusters(a):
    px=np.where(np.sum(a[151:156]<65,axis=0)>=3)[0]
    return [[int(g[0]),int(g[-1])] for g in np.split(px,np.where(np.diff(px)>1)[0]+1) if len(g)>=3]


def sample(m,k,a,reference):
    cols=clusters(a)
    x=int(round(np.interp(k,*zip(*LANDMARKS[m]))))
    in_view=(8<=k<=84 if m==1 else 10<=k<=254)
    # 左右が分離しない逆光。足先候補は四肢に割り当てない。
    missing='遮蔽・左右未同定' if in_view else '画角外または判読不能'
    obs={key:dict(toe_xy=None,contact=None,liftoff=None,visibility=missing,confidence=0)
         for key in ('LH','LF','RH','RF')}
    row=dict(movie=m,k=k,time_s=k*.033366,observed=obs,
             shoulder_xy=None,hip_xy=None,head_xy=None,trunk_tip_xy=None,confidence=0,
             candidates=cols,estimates={})
    if not in_view: return row
    # 画面奥の樹木と重なる肩・鼻先は補完しない。背面の逆光エッジは腰の代理。
    if 7<=x<=309:
        diff=a-reference
        region=diff[105:128,x-7:x+9]
        yy,xx=np.where((region>21)&(a[105:128,x-7:x+9]>72))
        if len(xx)>=5:
            row['estimates']['rump_edge']=dict(xy=[float(x-7+np.median(xx)),float(105+np.median(yy))],confidence=.45)
    # 連続した黒い帯は同じ場所を後肢が再利用する。先行脚・後続脚を末端像から分離しない。
    for leg,start,width in [('fore',24,10),('hind',29,9)] if m==1 else [('fore',105,21),('hind',125,21)]:
        period=10 if m==1 else 23.5
        idx=int(np.floor((k-start)/period))
        base=82+49.5*idx if m==1 else (147+33*idx if leg=='fore' else 133+33*idx)
        if not (4<=base<=315 and k-start-idx*period<width): continue
        choices=[g for g in cols if abs(sum(g)/2-base)<=6]
        if choices:
            lo,hi=min(choices,key=lambda g:abs(sum(g)/2-base))
            foot=a[148:159,lo:hi+1]
            idx_y=np.where((foot<65).sum(axis=1)>=2)[0]
            if len(idx_y):
                row['estimates'][leg]=dict(xy=[(lo+hi)/2,int(idx_y[-1]+148)],
                     group=idx%2,confidence=.35,contact='候補',left_right=None)
    return row


def main():
    all_rows=[]
    for m in (1,2):
        meta=json.loads((STUDY/f'movie{m}.json').read_text())
        files=sorted((STUDY/f'movie{m}').glob('*.png'))
        assert len(meta)==len(files)
        for file,ref in zip(files,meta):
            assert hashlib.sha256(file.read_bytes()).hexdigest()==ref['sha256']
        values=np.array([np.asarray(Image.open(p).convert('L')) for p in files],dtype=np.int16)
        ref=np.median(values[::3],axis=0)
        rows=[sample(m,k,a,ref) for k,a in enumerate(values)]
        pairs=[(24,44),(34,54),(44,64)] if m==1 else [(120,139),(120,167)]
        sheet=Image.new('RGB',(960,len(pairs)*166),'#101820')
        draw=ImageDraw.Draw(sheet)
        for n,pair in enumerate(pairs):
            for j,k in enumerate(pair):
                row=rows[k]
                x,y=j*480,n*166
                strip=Image.open(files[k]).crop((0,70,320,164)).resize((480,141))
                sheet.paste(strip,(x,y+21))
                draw.text((x+8,y+2),f'M{m} k{k:03}   {k*.033366:.3f}s',font=FONT,fill='white')
                for lo,hi in row['candidates']:
                    draw.line((x+lo*1.5,y+152,x+hi*1.5,y+152),fill='#46e7ff',width=3)
        sheet.save(STUDY/f'pairs{m}.png')
        all_rows.extend(rows)
    assert len(all_rows)==359
    report=dict(records=len(all_rows),source='Hutchinson et al. 2003 DOI:10.1038/422493a, Supplementary Movies 1 and 2',
       units='320x240 px, top left, k=0-based',measurement='y151〜155のうち3画素以上が灰度65未満の列を3列以上連続して抽出。柱・ロープ・歩行者・重なりを含む。',
       limitations='左・右は個別同定不能。observedは欠測。estimatesは輪郭・足先候補を基にした探索窓内の実測で、groupは仮の交替番号。収録速度、個体速度、厳密な肩高・頭鼻・支持率は未決定。',
       candidate_pairs=[[24,44],[34,54],[44,64]],candidate_period_frames=20,rows=all_rows)
    (STUDY/'observations.json').write_text(json.dumps(report,ensure_ascii=False,indent=1))
    for m in (1,2):
        print(m,{k:sum(k in row['estimates'] for row in all_rows if row['movie']==m)
                 for k in ('fore','hind','rump_edge')})
if __name__=='__main__':
    main()
