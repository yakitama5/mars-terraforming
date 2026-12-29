"""煙から月面を経て金面まで同じ乳剤時計を使う。入力はAgXで現像済みのBGR原板。"""
from functools import lru_cache
import cv2
import numpy as np

GRAIN_SEED = 0x19690720
KNEE = 204.
EDGE_LOSS = .118
FRINGE = .535
SCATTER = (.384, .071)


def clock(scene, frame):
    return {5:frame-263,6:frame,7:360+frame}.get(scene, -20)


def smooth(t, start, end):
    u = max(0., min(1., (t-start)/(end-start)))
    return u*u*u*(10+u*(-15+6*u))


def opacity(t):
    return smooth(t,-20,24)*(1-smooth(t,318,420))


@lru_cache(maxsize=2)
def lens(h, w):
    y, x = np.indices((h,w),dtype=np.float32)
    x = (x - (w-1)/2) / (w/2)
    y = (y - (h-1)/2) / (w/2)
    r2 = (x*x+y*y)/(1+(h/w)**2)
    # 撮影位置、主点、合焦面は不変。レンズ周辺だけ色の分離が進む。
    return (1-EDGE_LOSS*(.42*r2+.58*r2*r2)),x*r2*FRINGE*w/1280,y*r2*FRINGE*w/1280


def blur(image, sigma):
    return cv2.GaussianBlur(image,(0,0),sigma,borderType=cv2.BORDER_REFLECT_101)


def luminance(bgr):
    return cv2.transform(bgr,np.array([[.0722,.7152,.2126]],np.float32))


def grain(Y, t):
    rng = np.random.default_rng([GRAIN_SEED,t+263])
    # 新しい粒子は光量に従って発生。v4の粒子と同じ乱数を重ねて増幅しない。
    layer = rng.standard_normal(Y.shape,dtype=np.float32)
    kernel = np.array([.146, 1, .146], np.float32)
    layer = cv2.sepFilter2D(layer,-1,kernel,kernel)/(1+2*.146**2)
    clumps = blur(rng.standard_normal(Y.shape,dtype=np.float32),1.04)
    density = np.clip(Y/255.,0.,1.)
    amplitude = 1.42+1.47*density+3.53*(4*density*(1-density))
    z = (.935*layer+1.28*clumps)*amplitude
    b,r = [blur(rng.standard_normal(Y.shape,dtype=np.float32),.61)*amplitude*.283 for _ in (1,2)]
    # 色素雲の揺れが輝度を変えないよう緑を補償。
    return cv2.merge([z+b,z-.101*b-.2973*r,z+r])


def develop(bgr, t, diagnostics=None, noisy=True):
    amount = opacity(t)
    assert bgr.dtype == np.uint8 and bgr.ndim == 3 and bgr.shape[2]==3
    if amount == 0:
        if diagnostics is not None:
            diagnostics.update(t=t,mix=amount,mae=0.,sigma=0.,identical=True)
        return bgr
    h,w = bgr.shape[:2]
    ratio = w/1280
    original = bgr.astype(np.float32)
    Y = luminance(original)
    edge,dx,dy = lens(h,w)
    # 軟焦点の中心像を残しつつ明部の反射光だけを二つの距離で散らす。
    soft = (original*(1-sum(SCATTER)) + SCATTER[0]*blur(original,max(.49,.638*ratio))
            + SCATTER[1]*blur(original,max(.8,1.45*ratio)))
    for c,s in ((0,-.75),(2,1.)):
        plane = soft[:,:,c]
        gx = cv2.Sobel(plane,-1,1,0,ksize=3,scale=.125)
        gy = cv2.Sobel(plane,-1,0,1,ksize=3,scale=.125)
        plane += s*(gx*dx+gy*dy)
    highlights = np.maximum((Y-142.)/113.,0.)**2
    fog = blur(highlights,3.8*ratio)*.61+blur(highlights,13.1*ratio)*.39
    halo = fog*(1-Y/255.)
    neutral = luminance(soft)[:,:,None]
    soft = neutral + (soft-neutral)*.9
    soft += halo[:,:,None] * np.array([19.,33.,51.],np.float32)
    # 暗部のわずかな青かぶりと黒浮き、白い布の階調を保つ連続なニー。
    negative = np.maximum(0.,soft)*edge[:,:,None]
    value = negative/255.
    negative += (1-value)**2*np.array([10.6,8.2,7.9],np.float32)
    negative += value*(1-value)*np.array([-14.9,-1.,13.8],np.float32)
    high = np.maximum(negative-KNEE,0.)
    negative -= high*high/(high+217.)
    grains = grain(Y,t) if noisy else None
    output = original + amount*(negative-original)
    if noisy:
        output += amount*grains
    result = np.clip(np.rint(output),0,255).astype(np.uint8)
    if diagnostics is not None:
        diff=abs(result.astype(np.float32)-original)
        bright=Y>=220
        flat=(Y>73)&(Y<185)&(abs(cv2.Laplacian(blur(Y,1.5),-1))<.7)
        mid=flat if flat.sum()>1024 else np.ones_like(Y,dtype=bool)
        sky=Y<2
        diagnostics.update(t=t,mix=amount,mae=float(diff.mean()),n_flat=int(flat.sum()),
                           n_bright=int(bright.sum()),n_black=int(sky.sum()),
                           sigma=float(luminance(grains)[mid].std()*amount) if noisy else 0.,
                           halation_p999=float(np.percentile(halo,99.9)*35*amount),
                           corner_loss=float((1-edge.min())*amount),
                           red_max_dx_px=float(np.max(abs(dx))*amount),
                           black=float(luminance(result.astype(np.float32))[sky].mean()) if sky.any() else None,
                           whites=float((luminance(result.astype(np.float32))-Y)[bright].mean()) if bright.any() else None,
                           identical=bool(np.array_equal(result,bgr)))
    return result
