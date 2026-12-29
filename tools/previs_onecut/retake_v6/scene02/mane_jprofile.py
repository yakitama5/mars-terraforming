"""実三角面で耳の外縁を横断。各行で既存の皮膚と毛の外に見える新しい毛束を計測。"""
import json,numpy as np
from PIL import Image
from mane_report import out as ref,project
out=ref.parent/'mane02'
def profile(f,source,stem,coords=None):
    lo,hi={612:(122,149),639:(108,136),655:(180,211)}[f]
    record=next(a for a in json.loads((ref/'light.json').read_text()) if a['f']==f)
    if coords is None:coords=np.load(source/f'{stem}-{f}.npz')['path']
    v=project(coords.reshape(-1,3),f)
    faces=(np.arange(len(v)//10)[:,None,None,None]*10+2*np.arange(4)[None,:,None,None]+np.array([[0,1,3],[0,3,2]])).reshape(-1,3)
    x,y=v.T
    rgb=np.asarray(Image.open(ref.parent/f'cast07/frames/{f:04}.png').convert('RGB'))
    left={612:735,639:755,655:720}[f]
    old=np.array([left+np.flatnonzero(row[:,0]>row[:,2])[-1] for row in rgb[lo:hi,left:left+35]])
    widths=[]
    for r,row in zip(old,np.arange(lo,hi)+.5):
        sel=faces[(y[faces].min(1)<=row)&(row<y[faces].max(1))&(x[faces].max(1)>r)]
        a,b=sel,np.roll(sel,-1,axis=1)
        cond=(y[a]<=row)!=(y[b]<=row)
        a,b=a[cond],b[cond]
        hit=(x[a]+(row-y[a])*(x[b]-x[a])/(y[b]-y[a])).reshape(-1,2)
        bins=np.arange(.1,21,.2)+r
        fill=((hit.min(1)[:,None]<=bins)&(bins<=hit.max(1)[:,None])).any(0)
        widths.append(round(float(fill.sum()*.2),2))
    return np.array(widths)

if __name__=='__main__':
    result={}
    for f in [612,639,655]:
        stats={}
        for source,stem in [(ref,'earFinal'),(out,'trial')]:
            widths=profile(f,source,stem)
            blurred=np.convolve(np.pad(widths,3,mode='edge'),[.04,.1,.2,.32,.2,.1,.04],mode='valid')
            stats[stem]=dict(width=widths.tolist(),smoothed=blurred.tolist(),sd=blurred.std(),max_px=blurred.max())
            print(f,stem,round(blurred.std(),2),np.round(blurred,1))
        result[f]=stats
    (out/'profile.json').write_text(json.dumps(result))
