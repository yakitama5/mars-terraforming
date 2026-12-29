"""月側の髪・袖、ランプの笠、額・頬と紙面を固定窓で照合。スポットの頂点と面の平均は分ける。"""
import sys
import json
from compare import ROOT,Image,ImageDraw,np

SAMPLES={
    120:{
        'pilaster':(90,29,100,215),
        'compass':(448,561,540,609),
        'square':(463,635,635,660),
        'glass_top':(287,320,355,347),
        'glass_crown':(251,331,325,350),
        'glass_lip':(255,366,350,379),
        'table_silver':(410,621,443,648),
        'table_amber':(329,553,435,581),
        'hair_highlight':(1000,202,1059,221),
        'temple':(998,247,1051,277),
        'lit_cheek':(954,304,980,324),
        'shaded_cheek':(990,308,1010,326),
        'tweed':(1057,383,1100,413),
        'paper':(717,518,774,548),
    },
    230:{
        'lamp_crown':(0,300,79,335),
        'book':(287,402,393,436),
        'desk_near':(152,546,354,613),
        'arm_R':(773,441,796,462),
        'arm_L':(996,541,1039,559),
        'temple':(840,156,916,196),
        'hair_highlight':(839,133,935,157),
        'right_shoulder':(820,369,850,402),
        'paper':(537,477,662,523),
        'forehead':(840,233,870,257),
        'ruler':(661,569,741,581),
    },
    325:{
        'table':(73,358,196,468),
        'paper':(563,53,683,160),
        'right_sleeve':(909,68,1042,123),
        'right_hand':(682,286,728,336)
    }
}
def measure(path):
    out={}
    for f,rectangles in SAMPLES.items():
        im=Image.open(path/f'frames/{f:04}.png').convert('RGB')
        annotated=im.copy()
        draw=ImageDraw.Draw(annotated)
        out[f]={}
        for key,box in rectangles.items():
            a=np.asarray(im.crop(box))/255
            rgb=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
            y=rgb@[.2126,.7152,.0722]
            out[f][key]=dict(rgb=(a.mean(axis=(0,1))*255).round(2).tolist(),
                display_luma=round(float(y.mean()),5),peak95=round(float(np.percentile(y,95)),5),
                clipped_channels=round(float((a>=.999).mean()),6))
            draw.rectangle(box,outline='#d0e6d3')
            draw.text((box[0],box[1]-14),key,font_size=11)
        yield annotated,out

def board(before,after):
    sheet=Image.new('RGB',(2560,2160))
    doc=dict(rois=SAMPLES)
    for j,take in enumerate([before,after]):
        for i,(im,info) in enumerate(measure(ROOT/take)):
            sheet.paste(im,(1280*j,720*i))
            doc[take]=info
    sheet.save(ROOT/after/'windows.png')
    (ROOT/after/'photometry.json').write_text(json.dumps(doc,indent=2))
    for f in SAMPLES:
        for key in SAMPLES[f]:
            old,new=[doc[t][f][key] for t in (before,after)]
            print(f,key,old['rgb'],new['rgb'],new['clipped_channels'])
if __name__=='__main__':board(*sys.argv[1:])
