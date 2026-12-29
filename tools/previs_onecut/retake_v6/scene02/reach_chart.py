"""旧の逆投影と統合角度の数値図。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
out=base/'reach08'
read=lambda path:json.loads(path.read_text())
sheet=Image.new('RGB',(2400,1380),'#f4f7f7')
draw=ImageDraw.Draw(sheet)
ink='#183244'
def text(x,y,s,size=16,color=ink):
    font=ImageFont.truetype(str(next(Path('/System/Library/Fonts').glob('* W4.ttc'))),2*size)
    draw.text((x*2,y*2),s,font=font,fill=color,anchor='lt')
def line(pts,col,size=2):
    draw.line([(2*x,2*y)for x,y in pts],fill=col,width=2*size)
text(36,22,'F639 の肘外縁を通る光線',25)
text(36,67,'旧画角の画素中心に最初に当たる面。青は前腕側、橙は奥にある上腕側。',17)
for j,(tag,title) in enumerate([('sun08','sun08'),('sun09','sun09'),('repair','旧リグ用の部分補正')]):
    left=45+j*390
    text(left,114,title,18)
    data=read(base/'reach07'/(tag+'.json'))
    for r in data:
        x,y=r['x'],r['y']
        if not (257<=x<=280 and 242<=y<=259) or r['d']>1.47:continue
        col='#1e7094' if r['d']<1.355 else '#c06837'
        a,b=left+(x-257)*13,151+(y-242)*13
        draw.rectangle((a*2,b*2,a*2+23,b*2+23),fill=col)
    text(left,397,'x257 〜 280　y242 〜 259',14)
text(36,450,'統合版 grip06 の屈曲角（度）　F624 〜 655、1/4 コマ刻み',19)
data=read(out/'integrated.json')
def plot(f,a):return 75+(f-624)*34,640-(a-78)*7
for v in [80,88,96]:
    line([plot(624,v),plot(655,v)],'#b1c6c5',1)
    text(41,plot(624,v)[1]-8,str(v),15)
for f in [624,630,639,648,655]:
    text(plot(f,78)[0]-16,650,str(f),15)
line([plot(i['frame'],i['angle'])for i in data],'#0a786b',3)
sheet.resize((1200,690),Image.Resampling.LANCZOS).save(out/'projection.png')

def reversal(row):
    x=[v for _,v,_ in row['edge']]
    peak=x.index(max(x))
    return max([max(x[:j+1])-x[j]for j in range(peak)]+[max(x[j:])-x[j]for j in range(peak,len(x))])
summary=dict(samples=len(data),max_reverse_px=max(reversal(row) for row in data),
             max_flexion=max(row['angle'] for row in data),
             patch_self_hits=sum(row['patch_pairs'] for row in data),
             max_local_hits=max(row['self_pairs'] for row in data),
             skin_overlap_frames=sum(row['skin_pairs']>0 for row in data))
(out/'contour.json').write_text(json.dumps(summary,indent=2))
