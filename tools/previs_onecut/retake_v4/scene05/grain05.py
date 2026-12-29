"""単枚の符号化対照。連番映像の承認とは別に、粒子とアダプティブな光の残差を点検する。"""
from proof05 import *
from movie import FFMPEG
import subprocess

def codec(rgb,folder,name):
    # 唯一のIフレームで保存時の色変換だけを再現。通しのGOP評価は試写以降。
    w,h=rgb.size
    cmd=[*FFMPEG,'-f','rawvideo','-pixel_format','rgb24','-s',f'{w}x{h}','-framerate','30','-i','-',
        '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709',
        '-color_trc','iec61966-2-1','-frames:v','1','-c:v','libx264','-preset','medium','-crf','8','-f','h264','-']
    bits=subprocess.run(cmd,input=rgb.tobytes(),stdout=subprocess.PIPE,check=True).stdout
    data=subprocess.run([*FFMPEG,'-f','h264','-i','-','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'],
                input=bits,stdout=subprocess.PIPE,check=True).stdout
    assert len(data)==w*h*3
    shot=Image.frombytes('RGB',(w,h),data)
    shot.save(folder/name)
    return shot,dict(size=len(bits),encoded_sha=hashlib.sha256(bits).hexdigest(),decoded_sha=sha(folder/name))
def summary(m,prior=None):
    a=m.astype(float)
    u=a-a.mean()
    h,w=a.shape
    y,x=np.ogrid[:h,:w]
    r=np.hypot(np.minimum(x,w-x)/w,np.minimum(y,h-y)/h)
    p=abs(np.fft.fft2(u))**2
    def corr(b,c):
        return np.sum(b*c)/math.sqrt(np.sum(b*b)*np.sum(c*c))
    return dict(sigma=a.std(),mean=a.mean(),variance=a.var(),horizontal=corr(u[:,1:],u[:,:-1]),
        temporal=None if prior is None else corr(u,prior-prior.mean()),
        fraction_hi=p[r>.35].sum()/p.sum(),fraction_lo=p[r<.10].sum()/p.sum())
def probe(take,source,qa):
    directory=qa/'codec'
    directory.mkdir(exist_ok=True)
    entries=[];results=[];last={}
    for n in (340,347,357,359,360):
        f=n-97
        clean=image(source,f,'clean')
        raw=image(take,f)
        variants={}
        for name,size in [('full',raw.size),('small',(854,480))]:
            A=raw.resize(size,Image.Resampling.LANCZOS)
            B=clean.resize(size,Image.Resampling.LANCZOS)
            C,s1=codec(A,directory,f'{name}_{n}.png')
            D,s2=codec(B,directory,f'{name}_base_{n}.png')
            for tag,x,z in [(name,A,B),(name+'_decoded',C,D)]:
                delta=y(x)-y(z)
                variants[tag]=summary(delta,last.get(tag))
                last[tag]=delta
            variants[name+'_codec']=dict(grain=s1,reference=s2)
        y0=y(raw);dy=y0-y(clean)
        results.append(dict(n=n,f=f,render=read(take/f'frames/{f:04}.json')['vfx']['film'],residuals=variants))
        entries.extend([(f'n{n}  bare',clean.crop((80,104,580,404))),('film',raw.crop((80,104,580,404))),
            ('difference x16',Image.fromarray(np.clip(128+16*dy,0,255).astype('uint8')).crop((80,104,580,404)))])
    sheet(qa/'grain.png','粒子処理のみを外した対照と等倍像　差分の128は変化なし',entries,3,(500,300))
    dump(qa/'grain.json',results)
    for f in range(142,150):
        src=image(take,f)
        codec(src,directory,f'{f:04}.png')

def clocks(qa):
    # Blenderを使わず撮影関数の同じソースを読み、全域で統計を再評価する。
    import ast
    func=next(node for node in ast.parse((SRC/'smoke05.py').read_text()).body if isinstance(node,ast.FunctionDef)and node.name=='grain')
    def curve(t,start,length):
        u=min(max((t-start)/length,0),1)
        return u**3*(10-15*u+6*u*u)
    env=dict(np=np,math=math,G5=G5,curve=curve)
    exec(compile(ast.Module(body=[func],type_ignores=[]),'smoke05.py','exec'),env)
    last=None;rows=[]
    h,w=720,1280
    x,y0=np.ogrid[-1:1:h*1j,-1:1:w*1j]
    edge=1-.032*(y0**2+.78*x**2)**2
    for n in range(338,378):
        field,params=env['grain'](G5+n-97,w,h)
        image=np.ones((h,w,4),'f')
        image[:,:,:3]=field[:,:,None]
        a=field-edge
        xx=summary(a,last)
        rows.append(dict(n=n,params=params,field=hashlib.sha256(image.tobytes()).hexdigest(),data=xx))
        last=a
    dump(qa/'film_field.json',rows)
    plot(qa/'film_field.png','露出前の粒子場　画面移動なし　n360で次作時計ゼロ',np.arange(338,378),[
        ('sigma',dict(request=[r['params']['sigma']for r in rows],actual=[r['data']['sigma']for r in rows])),
        ('correlation',dict(x=[r['data']['horizontal']for r in rows],time=[r['data']['temporal']or 0 for r in rows])),
        ('cycles/px',{'fraction > .35':[r['data']['fraction_hi']for r in rows],'fraction < .10':[r['data']['fraction_lo']for r in rows]})],[340,360,376])
    return rows
