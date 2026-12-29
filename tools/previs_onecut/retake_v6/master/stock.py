"""全章を通す光学仕上げ。AgX変換済みの原画の表示光を線形化し、再度AgXに通さない。"""
from functools import lru_cache
import numpy as np
import cv2

from timeline import film,number
import skyplate
import clear_sky
import nanokit
nanokit.enable()
import lensfilm as kit

# G, 露光、彩度、コントラスト、圧縮、にじみ、周辺減光、細部の陰影、青い影の割合
# 章の切り換わりにキーを置かず、同じ色応答を連続で渡す。
STOCK=np.array([
    (1, .037,.996,1.021,2.75,.048,.034,.153,.022),
    (192,.043,.991,1.023,2.51,.059,.047,.144,.024),
    (402,.023,.988,1.016,2.85,.037,.026,.099,.018),
    (592,.002,.951,1.022,1.75,.049,.063,.097,.042),
    (752,.006,.926,1.054,1.86,.040,.102,.167,.081),
    (1010,.029,.921,1.042,1.83,.048,.111,.147,.082),
    (1144,.047,.939,1.018,2.12,.052,.078,.145,.052),
    (1305,.049,.973,1.029,2.42,.037,.051,.174,.028),
    (1432,.045,.966,1.028,2.34,.043,.067,.143,.031),
    (1587,.026,.942,1.031,1.94,.063,.083,.103,.055),
    (1795,.012,.944,1.027,1.91,.063,.089,.094,.058),
    (1946,.006,.946,1.045,1.71,.071,.068,.165,.076),
    (2118,.018,.930,1.053,1.62,.086,.071,.172,.094),
    (2567,.030,.947,1.028,1.88,.094,.051,.136,.069),
    (2704,.008,.984,1.023,2.96,.013,.023,.051,.017),
    (2994,.014,.981,1.019,2.85,.012,.019,.058,.019),
    (3130,.022,.971,1.036,2.38,.052,.060,.126,.037),
    (3289,.052,.954,1.034,2.27,.064,.071,.166,.042),
    (3469,.041,.984,1.021,2.51,.057,.044,.138,.025),
    (3600,.018,.982,1.012,2.89,.032,.029,.082,.016),
],float)
CODES=np.arange(256,dtype='f')/255.
LIGHT=np.where(CODES<=.04045,CODES/12.92,((CODES+.055)/1.055)**2.4).astype('f')

@lru_cache(maxsize=4096)
def response(g):
    i=max(1,min(len(STOCK)-1,int(np.searchsorted(STOCK[:,0],g))))
    a,b=STOCK[i-1],STOCK[i]
    p=a+(b-a)*film.smooth(g,a[0],b[0])
    ev,sat,contrast,shoulder,glow,loss,texture,split=p[1:].tolist()
    look=kit.load_look(dict(reference_width=1280,exposure=ev,
        halation=dict(amount=glow,radius=5.26,tint=[1.,.57,.291],knee=.409,limit=1.62),
        vignette=dict(amount=loss,power=2.7),
        tone=dict(contrast=contrast,pivot=.163,shoulder=shoulder,saturation=sat,hue_keep=.89)))
    return look,texture,split

def finish(bgr,s,f,measure=None,actor=None,lines=None,clear=False):
    # I14の補間は比較専用。I15以降は植え直した実際の3D原画を使い、検出枠だけ残す。
    if s==2 and (clear or lines is not None or measure is not None):
        restored,areas=clear_sky.recover(bgr,f)
        if clear:bgr=restored
        if lines is not None:lines.extend(areas)
        if measure is not None:measure['sky_marks']=areas
    g=number(s,f)
    preset,strength,tint=response(g)
    h,w=bgr.shape[:2]
    rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
    lin=LIGHT[rgb]
    y=lin@kit.LUMA
    lin,guard=skyplate.model(lin,y,s,f,measure,actor)
    # 砂の粒やフィルム粒子の1px帯域は強調しない。約3〜12pxの立体にだけ低コントラストの起伏を戻す。
    scale=w/1280.
    fine=cv2.GaussianBlur(y,(0,0),1.22*scale)
    broad=cv2.GaussianBlur(y,(0,0),5.41*scale)
    bias=np.clip((fine-broad)/(.058+broad),-.317,.318)
    # 黒、白、点光源を跨いだ色づきを抑え、暗部の中立面へ軽く青を返す。
    q=np.clip((y-.004)*13.,0.,1.)
    lift=q*(1.-np.clip(y*2.8,0.,1.))**2
    sep=np.array([-.595,.136,1.147],'f')
    color=lin*(1.+(strength*bias*guard)[:,:,None])*(1.+tint*lift[:,:,None]*sep)
    developed=kit.finish(color,preset,kit.VIEW,seed=19690720,frame=g)
    # 星と宇宙の暗部は減衰させず、題字と太陽の芯は白を残す。位置の変位は全章ゼロ。
    bright=np.clip((y-.779)/.205,0.,1.)
    protect=(1.-.81*bright*bright*(3.-2.*bright))
    extent=film.smooth(g,3,24)*(1.-film.smooth(g,3586,3600))
    if s==1 or s==7 or (s==2 and f<=203):
        night=film.smooth(g,510,563)*(1.-film.smooth(g,3125,3168))
        amount=np.clip((y-.0045)/.028,0.,1.)
        protect*=night+(1.-night)*amount*amount*(3.-2.*amount)
    base=rgb.astype('f')
    if (s in (1,2,7)) and not np.isscalar(guard):
        # 第7章の暗転で天体の補正だけが先に消えないよう、粒子と階調処理から分離。
        base=kit.to8(kit.display(lin,kit.VIEW)).astype('f')
    blended=base+(developed.astype('f')-base)*(protect*extent)[:,:,None]
    final=np.rint(blended).astype('uint8')
    if measure is not None:
        diff=final.astype('f')-rgb
        measure.update(G=g,preset=preset,detail=strength,tint=tint,
           mae=float(abs(diff).mean()),peak=float(abs(diff).max()),check=kit.compare(rgb,final),
           unchanged_dark_pixels=int(np.sum((y<.0045)&np.all(diff==0,axis=2))),
           dark_pixels=int(np.sum(y<.0045)),clipping=int(np.sum(np.any(final==255,axis=2))),
           previous_clipping=int(np.sum(np.any(rgb==255,axis=2))))
    return cv2.cvtColor(final,cv2.COLOR_RGB2BGR)
