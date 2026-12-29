"""草原の二つの露光を照合。空の粒は解像度ごとに推定し、葉の反射は同時刻で受け渡す。"""
import grass_entry as base
from grass_entry import *
from carry_map import carry_map

def gray(bgr):
    return cv2.cvtColor(bgr,cv2.COLOR_BGR2GRAY)

def flow(first,second):
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    disp=dis.calc(gray(first),gray(second),None)
    return cv2.GaussianBlur(disp,(0,0),2.1*first.shape[0]/480)

def sky_power(img):
    y=gray(img)[:img.shape[0]//15].astype('f')
    return float(np.std(y-cv2.GaussianBlur(y,(0,0),1.5)))

def filtered(a,sigma):
    return cv2.GaussianBlur(a,(0,0),sigma)

class Leaf:
    def one(self,raw,f,field):
        h,w=raw.shape[:2]
        value=apply(raw,f,field).astype('f')
        lines=(np.arange(h)/h).astype('f')[:,None,None]
        info={}
        t=1.-ease((f-START)/12)
        if t>0:
            source=old(2,f)
            ref=get(source)
            if w==854:ref=cv2.resize(ref,(w,h),interpolation=cv2.INTER_AREA)
            assert ref.shape==raw.shape
            info.update(reference=source,hash=sha(source),tick=f)
            if f==START:
                self.disp=np.zeros((h,w,2),np.float32)
                self.grid=np.indices((h,w),dtype=np.float32)[::-1].transpose(1,2,0)
                self.sky=np.clip((1.-sky_power(ref)/sky_power(raw))*1.38,0,.69)
            else:
                self.disp,_=carry_map(flow(raw,self.last),self.disp,flow(self.old,ref))
                self.disp=filtered(self.disp,2.4*h/480.)
            self.old,self.last=ref,raw
            xy=self.grid+self.disp
            align=cv2.remap(ref.astype('f'),xy,None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101)
            border=np.minimum(np.minimum(xy[:,:,0],w-1-xy[:,:,0]),np.minimum(xy[:,:,1],h-1-xy[:,:,1]))
            band=np.clip(11.+.64*np.linalg.norm(self.disp,axis=2),11.,108.)*h/480.
            mask=ease((border+3.)/band)[:,:,None]
            # 遠景を除き、葉の反射の細部だけ。低周波領域には同時刻の主原画を使う。
            blend=np.float32(t)*ease((lines-.32)/.135)*mask
            radius=7.2*h/480.
            low=filtered(value,radius)
            detail=value-low
            earlier=align-filtered(align,radius)
            composite=detail+blend*(earlier-detail)
            # 動く帯域の局所的なコントラストを保ち、二つの反射が打ち消す箇所の増幅を制限する。
            def rms(a):return np.sqrt(filtered(gray(a)**2,radius)+5.)[:,:,None]
            target=rms(detail)*(1-blend)+rms(earlier)*blend
            scale=np.clip(target/rms(composite),.9,1.32)
            value+=blend*(earlier-detail)+(scale-1)*composite*ease(blend/.10)
            info.update(weight=float(t),advect95=float(np.percentile(np.linalg.norm(self.disp,axis=2),95)))
        # 720pからの縮小とネイティブのノイズ差。細部のエネルギー差がない時は触らない。
        gain=self.sky*(1.-ease((f-START)/(END-START)))
        info['noise_match']=float(gain)
        value+=(filtered(value,1.12)-value)*np.float32(gain)*(1-ease((lines-.10)/.21))
        return np.rint(value).clip(0,255).astype('uint8'),info
