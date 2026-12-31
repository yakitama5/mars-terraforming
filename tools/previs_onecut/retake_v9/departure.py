"""01〜04。背景はV8と同系の空、月像は最初の遮蔽まで。"""
import numpy as np
from develop import mix, mat, fade, to_frame, pixels
from clock9 import cut_frame, smooth


def voyage(take,g,rgba,info,background=None):
    cut,f = cut_frame(g)
    rgb, mask = rgba[:,:,:3], rgba[:,:,3:]/255.
    h,w = rgb.shape[:2]
    if cut==1:
        if np.min(mask)<1.:
            # 雲は既存の引きの少し先まで使い、カメラが下を向いた側にも画を確保。
            at = info["reference"]
            sky = to_frame(int(at),info["disk"],w,background).astype("f")
            if at%1:
                sky = mix(sky,to_frame(int(at)+1,info["disk"],w,background),at%1)
            rgb = mix(sky,rgb,mask)
        return rgb
    if cut==2:
        from weather import sea_sky
        sky=sea_sky(info['view'],w,f/30.+16.)
        frame=mix(sky,rgb,mask)*(.836+.164*smooth(1.,11.,f))
        # 波頭がレンズのすぐ前を横切る間は反射の白だけを抑える。
        if f<19:
            frame*=1.-.098*smooth(19.,10.,f)*fade(148.,232.,frame[:,:,1:2])
        # 手前のうねりが通り過ぎる間、月の道から風下へ離れた強い照りを圧縮。
        # 軸上の反射と暗い波の腹は変えず、飛沫の細いハイライトを少し残す。
        if f<23:
            from develop import blur
            u,_=pixels(w)
            silver=frame[:,:,1]
            edge=fade(.59,.965,u/1280.)
            glint=(.74+.26*fade(28.,124.,blur(silver,12.*w/1280.)))*fade(56.,182.,silver)
            frame*=1.-(.328*smooth(23.,11.,f)*edge*glint)[...,None]
        # 暖色の光源だけを拾ってレンズ内で拡散。索に隠れた分は光らせない。
        x,y,_=info["lamp"]
        u,v=pixels(w)
        d2=(u-x)**2+(v-y)**2
        source=(d2<116.)*np.clip((frame[:,:,2]-148.)/97.,0.,1.)*np.clip((frame[:,:,2]-frame[:,:,0])/41.,0.,1.)
        power=min(float(np.sum(source))*(1280./w)**2/66.,1.)
        warm=power*(.67*np.exp(-d2/216.)+.33*np.exp(-d2/1280.))
        return frame+warm[...,None]*mat([6.,23.,48.])*(1.-frame/255.)
    if cut==3:
        from weather import sea_sky,directions
        sky=sea_sky(info['view'],w,f/30.+22.,soft=True)
        u,v=pixels(w)
        rays=directions(info['view'],w)
        dz=rays[5]+rays[8]*(u*w/1280.-.5)+rays[11]*(v*w/1280.-.5)
        clear=mat([44.,29.,15.])+np.exp(-np.maximum(0.,dz)*2.65)[...,None]*mat([53.,46.,34.])
        fall=np.exp(-np.maximum(0.,dz)*5.)*.74
        sky=mix(clear,sky,fall[...,None])
        # 北極星は無限遠。二つの照準孔を結んだ先で一度だけ合う。
        x,y,_=info['pole']
        a,b=u-x,v-y
        r=a*a+b*b
        blur_radius=1.36+.18*smooth(47.,66.,f)*smooth(80.,66.,f)
        halo=np.exp(-r/(2.*blur_radius**2))*1.31+np.exp(-r/52.)*.26+np.exp(-r/558.)*.075
        halo+=(np.exp(-np.square(a/.78)-np.abs(b)*.128)+np.exp(-np.square(b/.78)-np.abs(a)*.175))*.46
        # 焦点が落ち着いた短い間だけ、星の像が薄い夜気の中で広がる。
        reveal=smooth(51.,65.,f)*smooth(80.,70.,f)
        halo+=reveal*(.233*np.exp(-r/103.)+.066*np.exp(-r/750.))
        sky+=halo[...,None]*mat([247.,240.,231.])
        # 真鍮の反射は目盛りの刻みを残す。孔を透ける星の輝きはそのまま。
        brass=fade(163.,238.,rgb[:,:,1:2])*fade(0.,26.,rgb[:,:,2:]-rgb[:,:,:1])
        return mix(sky,rgb*(1.-.091*brass),mask)
    return rgb
