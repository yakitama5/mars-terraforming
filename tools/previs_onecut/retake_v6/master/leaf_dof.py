"""草原の二つの露光を照合。空の粒は解像度ごとに推定し、葉の反射は同時刻で受け渡す。"""
from leaf_entry import filtered,sky_power,gray,flow
from grass_entry import *
from carry_map import carry_map

class Leaf:
    def one(self,raw,f,field):
        h,w=raw.shape[:2]
        value=apply(raw,f,field).astype('f')
        lines=(np.arange(h)/h).astype('f')[:,None,None]
        info={}
        age=f-START
        t=1.-ease(age/8.)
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
                self.disp=filtered(self.disp,5.0*h/480.)
            self.old,self.last=ref,raw
            xy=self.grid+self.disp
            align=cv2.remap(ref.astype('f'),xy,None,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101)
            border=np.minimum(np.minimum(xy[:,:,0],w-1-xy[:,:,0]),np.minimum(xy[:,:,1],h-1-xy[:,:,1]))
            # 手前の穂は浅い被写界深度に入る。フレーム下辺に沿う硬い境界を作らず、
            # 被写体の大きさ、画面上の速さ、写像の伸縮、解像帯域ごとの信頼性を独立に扱う。
            pitch=h/480.
            strain=np.sqrt(sum(d*d for c in range(2) for d in np.gradient(self.disp[:,:,c])))
            travel=np.linalg.norm(self.disp,axis=2)/pitch
            moving=(1.-ease((travel-3.)/42.))*(1.-ease((strain-.24)/.53))
            safe=1.-ease((age-0.2)/3.)*(1.-ease((border/pitch)/76.))
            trust=filtered((moving*safe).astype('f'),7.*pitch)[:,:,None]
            layers=ease((lines-.32)/.135)
            length=8.-3.25*ease((lines-.49)/.34)
            alpha=np.clip((1-ease(age/length))*trust*layers,0.,1.)
            def energy(z):
                return np.sqrt(filtered(gray(z)**2,6.*pitch)+1.5)[:,:,None]
            def swap(a,b,mix):
                # 旧原画の合焦した細線が新原画のボケの輪郭に侵入しないよう、
                # 合焦帯ごとのエネルギーを新しい被写界深度に近づける。
                A,B=energy(a),energy(b)
                ramp=np.float32(ease(age/4.75))
                excess=ease((B/A-1.17)/1.25)
                q=np.clip(mix*(1-ramp*excess),0.,1.)
                target=(1.-q)*A+q*B
                band=(1.-q)*a+q*b
                return band*(1.+(np.clip(target/energy(band),.90,1.21)-1.)*ease(q/.20))
            low,ref_low=filtered(value,7.*pitch),filtered(align,7.*pitch)
            middle,ref_mid=filtered(value,1.35*pitch),filtered(align,1.35*pitch)
            value=low+swap(middle-low,ref_mid-ref_low,alpha)+swap(value-middle,align-ref_mid,alpha**1.2)
            info.update(peak=float(alpha.max()),bottom=float(alpha[round(h*.90):].mean()),
                        strain=float(np.max(strain*alpha[:,:,0])))
            info.update(weight=float(t),advect95=float(np.percentile(np.linalg.norm(self.disp,axis=2),95)))
        # 720pからの縮小とネイティブのノイズ差。細部のエネルギー差がない時は触らない。
        gain=self.sky*(1.-ease((f-START)/(END-START)))
        info['noise_match']=float(gain)
        value+=(filtered(value,1.12)-value)*np.float32(gain)*(1-ease((lines-.10)/.21))
        assert np.isfinite(value).all()
        return np.rint(value).clip(0,255).astype('uint8'),info
