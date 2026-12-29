"""同一時刻の踏圧入力だけを変え、実画上の差と再撮残差を分ける。"""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image,ImageDraw
from boards import V5,read,mark


def load(path):
    return np.asarray(Image.open(path).convert('RGB'),dtype=float)


def compare(root):
    data=read(root/'control.json')
    gate=V5/'gate04/frames/0542.png'
    ref=load(gate)
    outputs={}
    for angle in ('front','top'):
        a=load(root/f'{angle}_free.png')
        b=load(root/f'{angle}_press.png')
        diff=np.abs(a-b)
        panel=Image.new('RGB',(1280,2160))
        for j,(im,tag) in enumerate([(a,'F542  wind only'),(b,'F542  pressure'),(np.minimum(255,diff*5),'F542  |delta| x5')]):
            tile=Image.fromarray(im.astype('uint8'))
            if angle=='top':
                foot=read(V5/'gate04/foot.json')['projected']
                p=np.array(foot['points'])[:,:2]
                xy=[640,360]+(p-np.array(data['center'])[:2])*[1280/data['width'],-1280/data['width']]
                # 投影面の和集合を描き、隣接画素との差分で穴も含む輪郭を抽出。
                shape=Image.new('L',tile.size)
                draw=ImageDraw.Draw(shape)
                for tri in xy[np.asarray(foot['faces'])]:
                    draw.polygon(list(map(tuple,tri)),fill=255)
                from PIL import ImageFilter,ImageChops
                boundary=ImageChops.subtract(shape.filter(ImageFilter.MaxFilter(3)),shape.filter(ImageFilter.MinFilter(3)))
                tile.paste((71,221,226),mask=boundary)
            panel.paste(mark(tile,tag),(0,j*720))
        panel.save(root/f'{angle}_compare.png')
        panel.resize((640,1080)).save(root/f'{angle}_small.jpg',quality=94)
        crop=np.s_[364:720,355:1060] if angle=='front' else np.s_[128:592,408:872]
        def measures(d):
            return dict(mae=float(d.mean()),max=float(d.max()),over16=int((d.max(2)>16).sum()),pixels=int(d.shape[0]*d.shape[1]))
        outputs[angle]=dict(full=measures(diff),crop=measures(diff[crop]))
        if angle=='front':outputs['reshoot']=measures(np.abs(ref-b))
    exp=read(root/'exposure.json')
    before=[e for e in exp if e['frame']<541]
    outputs['exposure']=dict(samples=len(exp),pre_samples=len(before),
        pre_max=max(max(e['keys']+e['nodes'])for e in before),after=[e for e in exp if e['frame']>=541])
    grip=read(root/'grip.json')
    outputs['grip']=dict(peak_mm=grip['peak_pre_mm'],peak_deg=grip['peak_pre_deg'],
        release=[r for r in grip['rows']if 687.75<=r['frame']<=689])
    (root/'summary.json').write_text(json.dumps(outputs,indent=2))
    print(outputs)


if __name__=='__main__':compare(V5/sys.argv[1])
