"""等倍と局所拡大。時系列は左から右、上から下。研究映像は隔離した資料だけに使用。"""
from source03 import *
import sys,math
sys.path[:0]=[str(PRIOR),str(LOCAL.parent)]
from lab import Image,ImageDraw,ImageFont,JP,FONT,SMALL,WHITE,BG,INK
import numpy as np
V3OLD=BASE/'assets/v2_gallery_models/_pipeline_runs/v3/scene03_720p30_mb_v3'
STUDY=PAST.parent/'references/study_only/comparison'
T={q['frame']:q for q in read(CACHE/'survey01/trace.json')['rows']}
LANCZOS=Image.Resampling.LANCZOS

def photo(folder,f,variant='frames'):
    if f<0:return Image.open(PAST/f'frames/{756+f:04}.png').convert('RGB')
    return Image.open(folder/variant/f'{f:04}.png').convert('RGB')

def crop(pic,center,w,h):
    x,y=np.round(center).astype(int)
    x=np.clip(x-w//2,0,pic.width-w)
    y=np.clip(y-h//2,0,pic.height-h)
    return pic.crop((x,y,x+w,y+h))

def tile(path,title,listing,cols,w,h):
    rows=math.ceil(len(listing)/cols)
    canvas=Image.new('RGB',(cols*(w+4)+4,44+rows*(h+30)),BG)
    pen=ImageDraw.Draw(canvas)
    pen.text((14,8),title,fill=WHITE,font=JP)
    for index,(label,im) in enumerate(listing):
        x=4+index%cols*(w+4)
        y=44+index//cols*(h+30)
        pen.text((x+3,y+2),label,font=FONT,fill=WHITE)
        pic=im if im.size==(w,h)else im.resize((w,h),LANCZOS)
        canvas.paste(pic,(x,y+25))
    canvas.save(path)

def sheet(take):
    qa=take/'qa'
    qa.mkdir(exist_ok=True)
    frames=sorted(int(p.stem)for p in (take/'frames').glob('*.png'))
    for j in range(0,len(frames),16):
        tile(qa/f'contact_{j//16+1:02}.png','静止確認　局所F / 通し原画G / 30fps',
           [(f'F{n:03}    G{1116+n:04}',photo(take,n))for n in frames[j:j+16]],4,480,270)
    labels=['地表の並走','薄暮','地上が切れる直前','月の最大径','水面の初出付近','窓へ向かう引き']
    for j in range(2):
        rows=[]
        for q,(a,b)in enumerate([(34,38),(55,55),(95,119),(124,206),(195,255),(300,420)][3*j:3*j+3]):
            rows += [(f'v3   F{b}',Image.open(V3OLD/f'{b:04}.png')),(f'v4   F{a}',photo(take,a))]
        tile(qa/f'comparison_{j+1}.png','左はv3、右は新原画。同じ演出の時刻を選択　'+'・'.join(labels[3*j:3*j+3]),rows,2,800,450)
    for j,(name,center,wh)in enumerate([
            ('blade',lambda a:np.mean([a['B']['tip'],a['B']['butt']],axis=0),(136,80)),
            ('animal',lambda a:np.add(a['prey']['tripo::Spine_4'],[-37,35]),(300,164)),
            ('cast',lambda a:np.add(a['B']['head'],[38,5]),(222,118))]):
        for i in range(0,36,12):
            samples=[]
            for n in range(-14+i,-14+i+12):
                if n>=0 and n not in frames:continue
                pic=crop(photo(take,n),center(T[n]['cast']),*wh)
                samples.append((f'F{n:+03}  G{1116+n}',pic))
            tile(qa/f'{name}_{i//12+1}.png',['穂先と石突き　4倍','マンモスの足・毛　2倍','3人と投げ手の空手　2倍'][j]+'　被写体を中心に追跡',samples,3,
                 wh[0]*(4 if not j else 2),wh[1]*(4 if not j else 2))
    for label,seq,title,box,size,cols in [
         ('dusk',[22,34,45,55,62,70,78,85],'夕景　足と胴、木の影、低い霞　等倍', (0,237,980,720),(980,483),2),
         ('land_exit',range(95,103),'最後の稜線　画面下端・等倍',(0,590,1280,720),(1280,130),1),
         ('sea_entry',range(192,199),'水平線の出現　画面下端・等倍',(0,630,1280,720),(1280,90),1),
         ('turn',range(119,130),'寄りから引きへ　円盤等倍',(354,60,930,636),(576,576),3),
         ('pull',[192,195,210,225,240,255,270,285,292,296,299,300],'引き　月と水平線の距離・等倍',(354,60,930,720),(576,660),3),
         ('sparkle',range(286,301),'波のうねりと反射帯　終端15コマ・等倍',(350,415,930,720),(580,305),3)]:
        items=[(f'F{n}',photo(take,n).crop(box))for n in seq if n in frames]
        if items:tile(qa/(label+'.png'),title,items,cols,*size)
    for k in (0,55,124,300):
        a=photo(take,k)
        b=photo(take,k,'repeat')
        diff=Image.fromarray(np.clip(abs(np.asarray(a,int)-np.asarray(b,int))*16,0,255).astype('uint8'))
        tile(qa/f'restart_{k:03}.png',f'再起動・逆順　F{k}　比較用縮小',list(zip(('original','reverse','difference x16'),(a,b,diff))),3,640,360)
    for f in (65,85,98,124,156,300):
        rows=[]
        for variant in ('frames','clear_moon','clear_sky'):
            pic=photo(take,f,variant)
            rows.append((f'{variant}  F{f}',crop(pic,T[f]['moon_px'],600,600)))
        tile(qa/f'rim_{f:03}.png','月の縁　雲あり・晴天空・月を隠した晴天空　等倍',rows,3,600,600)

def side(take):
    records=read(STUDY/'phase.json')
    dst=take/'study_only'
    dst.mkdir(exist_ok=True)
    log=[]
    for j in range(3):
        original=Image.open(STUDY/f'phase_{j+1}.png').convert('RGB')
        out=Image.new('RGB',(original.width+414,original.height),BG)
        out.paste(original)
        pen=ImageDraw.Draw(out)
        pen.text((original.width+10,10),'Scene 3　原画で同位相を照合',font=JP,fill=WHITE)
        for i,r in enumerate(records[j*7:j*7+7]):
            exact=(r['target_f']-756)%22
            f=math.floor(exact+.5)
            im=photo(take,f)
            point=T[f]['cast']['prey']['tripo::Spine_4']
            frame=crop(im,np.add(point,[-32,30]),320,146)
            origin=original.width+12,82+192*i
            out.paste(frame.resize((400,182),LANCZOS),origin)
            pen.text((origin[0]+3,origin[1]+3),f'F{f}  {f-exact:+.3f}f',font=FONT,fill=WHITE,stroke_width=2,stroke_fill=BG)
            log.append(dict(movie=1,real=r['k'],donor=r['donor_k'],exact=exact,frame=f,delta=f-exact,
                           image=sha(take/f'frames/{f:04}.png')))
        out.save(dst/f'phase_{j+1}.png')
    dump(dst/'phase.json',log)
if __name__=='__main__':
    take=CACHE/sys.argv[1]
    sheet(take)
    side(take)
