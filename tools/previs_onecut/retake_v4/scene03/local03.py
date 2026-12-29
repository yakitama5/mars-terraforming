"""区画内の前後差が大きい時刻を追跡して局所点滅と移動を区別する。"""
from screen03 import *
from PIL import ImageDraw

def detail(take):
    qa=take/'qa'
    data=read(qa/'timing.json')
    rows=data['records']
    w,h=read(take/'settings.json')['resolution']
    dx=w//14
    dy=h//10
    result=[]
    for f in (26,98,100,119,162,196):
        x,y,z=[np.array(rows[i]['decoded']['cells']) for i in (f-2,f-1,f)]
        excursion=np.maximum(y-np.maximum(x,z),np.minimum(x,z)-y)
        j,i=map(int,np.unravel_index(excursion.argmax(),excursion.shape))
        area=(i*dx,j*dy,(i+1)*dx-1,(j+1)*dy-1)
        images=[]
        for layer in ('frames','decoded'):
            for n in range(f-2,f+3):
                im=image(take,n,layer)
                b=np.array([(i+.5)*dx,(j+.5)*dy])
                box=crop(im,b,4*dx,4*dy)
                offset=np.clip(np.round(b).astype(int)-[dx*2,dy*2],0,[w-4*dx,h-4*dy])
                rectangle=tuple(np.array(area)-np.tile(offset,2))
                ImageDraw.Draw(box).rectangle(rectangle,outline='#fbc156',width=1)
                v=rows[n-1][layer]['cells'][j][i]
                images.append((f'F{n}  {layer}   {v:.2f}',box))
        tile(qa/f'local_{f:03}.png',f'F{f}付近　前後に対する局所突出が最大の区画　上は原画、下は復号',images,5,342,268)
        result.append(dict(frame=f,area=area,peak=excursion[j,i],prior=x[j,i],current=y[j,i],next=z[j,i]))
    dump(qa/'local.json',result)
if __name__=='__main__':detail(CACHE/sys.argv[1])
