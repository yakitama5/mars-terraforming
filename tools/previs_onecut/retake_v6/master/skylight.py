"""雲の形に合わせた月前の減衰。風向と全層の幾何は三次元、濃淡は表示光を線形化して計算。"""
import cv2
import numpy as np
import clouds
from skyplate import smoothstep,kit
from timeline import BASE,read,prior,OLD

APERTURE=clouds.GRID/'aperture'
MASKS=read(APERTURE/'room.json')
assert MASKS['subpixels']==16
def opening(f,h,w,actor=None):
    # 棚・窓枠・展示模型・机上灯の実投影。遮蔽率を光量に一度だけ乗じる。
    rec=MASKS['frames'][f-1]
    path=APERTURE/f'{f:04}.png'
    assert rec['f']==f and clouds.sha(path)==rec['sha']
    assert clouds.sha((BASE/prior()[OLD[3]+f-1]['input']).with_suffix('.json'))==rec['camera']
    covered=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
    if isinstance(actor,dict):
        # 改修後の棚を旧位置と二重に覆わない。人物と全室内を一緒に測った開口を使う。
        assert actor['evaluated'].shape==covered.shape
        covered=actor['evaluated']
    elif actor is not None:
        assert actor.shape==covered.shape
        covered=np.maximum(covered,actor)
    if covered.shape!=(h,w):
        covered=cv2.resize(covered,(w,h),interpolation=cv2.INTER_AREA)
    return (255.-covered.astype('f'))*(1./255.)


def optical_mask(frame):
    """幾何開口から原板の再構成フィルタを通過した光の到達範囲を求める。"""
    # 完全被覆側の最初の一列へも光が回る。分母を2冪にして平坦部の1を保つ。
    psf=np.array([9.,46.,9.],np.float32)/64.
    return cv2.sepFilter2D(frame,cv2.CV_32F,psf,psf)


def unmix(lin,result,frame,geometry):
    """再構成後の部分被覆画素で原板の旧空を分離。手前の純粋な反射は保持する。

    画素ごとの開口率と原板の光量からPSF後の実効透過を推定し、一度だけ空を交換。
    背後の色・手前の色は各々の被覆100%側で測り、旧原板の空を二度足さない。
    """
    y,x=np.nonzero((frame>0.)&(frame<1.))
    if len(x)==0:return
    h,w=frame.shape
    # 空を直接見通せる光線では、隣接する別の雲の光量を借りない。
    # 柱の寄与は、手前の反射を確定した後で同じ再構成フィルタから求める。
    opening=geometry[y,x,None]
    direct=result[y,x].copy()
    dx=cv2.Sobel(frame,cv2.CV_32F,1,0)[y,x]
    dy=cv2.Sobel(frame,cv2.CV_32F,0,1)[y,x]
    scale=np.maximum(np.maximum(abs(dx),abs(dy)),1.e-7)
    dx/=scale; dy/=scale
    def neighbor(sign):
        best=np.zeros_like(x,bool)
        yi=y.copy();xi=x.copy()
        for dist in (1.,2.,3.,4.,5.):
            iy=np.clip(y+np.rint(dy*sign*dist).astype(int),0,h-1)
            ix=np.clip(x+np.rint(dx*sign*dist).astype(int),0,w-1)
            good=(frame[iy,ix]==(sign>0))&(~best)
            best|=good
            yi[good],xi[good]=iy[good],ix[good]
        return (yi,xi),best
    fg,has_f=neighbor(-1)
    bg,has_b=neighbor(1)
    old=lin[bg];new=result[bg]
    a=frame[y,x,None]
    q=lin[y,x]-lin[fg]
    ck=old-lin[fg]
    delta=np.sum(ck*ck,axis=1,keepdims=True)
    measured=np.sum(ck*q,axis=1,keepdims=True)/np.maximum(delta,1.e-9)
    trust=smoothstep(1.e-5,.0018,delta)
    # 旧銀縁と木の反射が同じ色でも横切る細線を二値化しない。実測を開口の
    # 内側に引き戻し、天空側に柱の色が飛び出すのを避ける。
    alpha=np.clip(a+np.clip(measured-a,-.14,.14)*trust*.55,0.,1.)
    # 観測光から、空の入れ替えで説明できる成分だけを動かす。手前の色の
    # 外挿はしない。空が暗くなった時に手前の棚板が白く太る逆転も禁止する。
    direction=new-old
    energy=np.sum(direction*direction,axis=1,keepdims=True)
    prediction=(new-lin[fg])*alpha-q
    gain=np.sum(prediction*direction,axis=1,keepdims=True)/np.maximum(energy,1.e-12)
    # 1ピクセル離れた空のほうが暗い極大部では、旧銀縁の勾配を
    # 含めて振幅を推定する。手前はぼけの裾以上の寄与を許さない。
    allowed=np.minimum(1.73,a+np.minimum(.78,2.*a))
    gain=np.clip(gain,.21*a,allowed)
    scale=smoothstep(.00001,.0017,energy)
    transfer=a+(gain-a)*scale
    estimate=lin[y,x]+transfer*direction
    # 空が明るい箇所では、旧雲の極大が純背景の標本より近いことがある。
    # 空と同方向の光が混色していればその光を除き、残る反射は保持する。
    # 逆に手前が明るい棚の輪郭では上の差分だけを用いる。
    spill=np.maximum(old,lin[y,x])-lin[fg]
    bright=smoothstep(.003,.029,np.mean(spill,axis=1,keepdims=True))
    # 窓の金属に写った細い反射は、旧空と手前の両方より明るいことがある。
    # その場合は隣の空を柱の色として使わない。
    crest=np.mean(lin[y,x]-np.maximum(old,lin[fg]),axis=1,keepdims=True)
    bright*=1.-smoothstep(.006,.041,crest)*(1.-smoothstep(.20,.69,opening))
    error=np.clip(q-measured*ck,-.0016,.0016)
    recovered=lin[y,x]+prediction+error
    active=smoothstep(.00003,.004,np.max(abs(direction),axis=1,keepdims=True))
    estimate+=active*bright*(recovered-estimate)
    result[y,x]=np.where((has_b&has_f)[:,None],np.maximum(estimate,0.),result[y,x])
    if np.any(opening>.58):
        bleed=optical_mask(result*(1.-geometry)[:,:,None])[y,x]
        # 空が裸で写る列を基準に、部分被覆へなだらかにつなぐ。
        ray=lin[y,x]+(direct-lin[y,x])/np.maximum(.58,opening)
        focus=ray*a+bleed
        updated=smoothstep(.00006,.0032,np.max(np.abs(direct-lin[y,x]),axis=1,keepdims=True))
        result[y,x]+=updated*smoothstep(.58,.948,opening)*(np.maximum(focus,0.)-result[y,x])
    # 光学的な縁に沿う一画素の極値だけを制限。元からある点光源や
    # 棚先のハイライトは元の局所コントラストを上限として保持する。
    yy=np.clip(y[:,None]+[-1,1,0,0],0,h-1)
    xx=np.clip(x[:,None]+[0,0,-1,1],0,w-1)
    orig_near=lin[yy,xx]@kit.LUMA
    next_near=result[yy,xx]@kit.LUMA
    l=lin[y,x]@kit.LUMA
    k=result[y,x]@kit.LUMA
    margin=.00034+.0091*k
    lo=next_near.min(1)-np.maximum(0.,orig_near.min(1)-l)-margin
    hi=next_near.max(1)+np.maximum(0.,l-orig_near.max(1))+margin
    result[y,x]*=(np.clip(k,lo,hi)/np.maximum(k,1.e-10))[:,None]


def moon(lin,y,s,f,depth,radius,amount,log,actor=None):
    h,w=y.shape
    scale=max(.25,radius/133.)
    layers,alt,slope=clouds.integrate(s,f,640,360,True)
    def image(x,sigma=.0):
        x=cv2.resize(x,(w,h),interpolation=cv2.INTER_LINEAR)
        return kit.gauss(x,sigma) if sigma>.28 else x
    on=smoothstep(-1.67*scale,.975*scale,depth)
    front=np.maximum(0.,sum(r[:,:,0]for r in layers))
    silver=sum(r[:,:,1]for r in layers)
    vapor=image(1.-np.exp(-front),.89*scale)
    density=image(1.-np.exp(-front*1.61),2.4*scale)
    white=image(silver,2.47*scale)
    # 低い雲が海面へ漏れたり、窓の組子や手前の人物に加算されないようにする。
    sky=smoothstep(.006,.021,image(slope))
    if s==4:
        blue=lin[:,:,2]-lin[:,:,0]
        glass=smoothstep(-.0017,.005,blue)
        frame=opening(f,h,w,actor)
        sky*=glass*frame
    # 風下と低い層。薄くなった所から同じ仰角の空が透ける。厚い側には銀色と陰を別に入れる。
    altitudes=np.array([.0,.021,.048,.076,.104,.131,.158,.185,.212,.238,.31])
    base=np.array([[27,61,88],[20,53,78],[10,39,62],[8,35,57],[7,32,53],[5,28,48],
                   [3,24,44],[1,20,39],[1,18,36],[0,16,34],[0,15,30]])/255.
    base=np.where(base>.04045,((base+.055)/1.055)**2.4,base/12.92)
    backdrop=image(np.stack([np.interp(slope,altitudes,a)for a in base.T],axis=2).astype('f'))
    # 同じ雲の他の部分を動かさず、欠けた箇所は透過、新しく沸いた箇所には入射光と自己遮蔽を適用。
    cool=np.array([.647,.836,1.156],'f')
    changed=lin.copy()
    weight=amount*(1.-smoothstep(-2.61*scale,1.6*scale,depth))
    for layer,new,k in [(layers[1],alt[0],1),(layers[2],alt[1],2)]:
        before=1.-np.exp(-layer[:,:,0])
        after=1.-np.exp(-new[:,:,0])
        source=layer[:,:,1]
        scatter=new[:,:,1]
        # 積分値の差分のみを加算すると旧銀縁が残る。入れ替えた体積が光路を
        # 占める範囲を、原雲と新雲の和集合から求め、同じ天空光で再露光する。
        active=np.maximum(before,after)+np.maximum(source,scatter)*.87
        active=smoothstep(.001,.057,active)
        if k==1:
            x=np.where(after>before,new[:,:,2],layer[:,:,2])
            active*=smoothstep(133.,177.,x)*(1.-smoothstep(228.,355.,x))
        if k==2:
            active*=np.exp(-layers[4][:,:,0]*2.62)
        cover=image(cv2.dilate(active,np.ones((3,3),'uint8')),2.55*scale)
        glow=image(scatter,1.73*scale)
        body=image(after,1.85*scale)
        fog=backdrop*(1.-.57*body[:,:,None])+(glow*.167+body*.01)[:,:,None]*cool
        changed+=(fog-changed)*(weight*cover)[:,:,None]
    bright=on*smoothstep(.03,.36,y)*y
    light=kit.soft_limit(bright,.86)
    cold=kit.gauss(light,10.3*scale)
    glint=kit.gauss(light,2.29*scale)
    shine=kit.gauss(light,47.3*scale)
    beam=kit.gauss(light,17.4*scale)
    spread=1.-smoothstep(-.02,7.1,depth/scale)
    # 暗い海の模様は残し、実際に雲が横切る時だけ透過率を落とす。
    edge=1.-smoothstep(.3,9.,abs(depth)/scale)
    cloudiness=1.-np.exp(-.99*vapor-.71*density)
    scatter=(.019*cold+.028*glint+.009*shine)*spread
    scatter+=beam*(.26*density+.035*white)
    transfer=(.04+.24*edge)+(.885-.22*edge)*cloudiness
    shade=on*amount*np.minimum(.88,transfer)
    screen=1.-smoothstep(3.,14.5,np.abs(depth)/scale)
    feather=kit.gauss(changed,1.22*scale)
    if s==4:
        feather=kit.gauss(changed*frame[:,:,None],1.22*scale)/np.maximum(
             .0001,kit.gauss(frame,1.22*scale))[:,:,None]
    blur=(.16+.55*density)*screen*amount
    changed+=(feather-changed)*blur[:,:,None]
    given=changed*(1.-shade[:,:,None])+(scatter*amount)[:,:,None]*cool
    # 光を受ける薄雲では、多重散乱した光が月の内外の同じ角度分布へ広がる。
    # VDBの光学厚と銀縁の明るさで直接光を分け、晴れた面では月の模様を保持する。
    layershine=smoothstep(.098,.351,white+.296*density)
    phase=(1.-np.exp(-4.53*density))*layershine
    bridge=(1.-smoothstep(4.,27.,np.abs(depth)/scale))*phase*amount
    if np.max(bridge)>.000001:
        broad=kit.gauss(given,5.61*scale)
        near=kit.gauss(given,1.89*scale)
        given+=((.652*broad+.348*near)-given)*bridge[:,:,None]
    # 窓、地平線以下には照り返しも掛けない。
    given=lin+(given-lin)*sky[:,:,None]
    if s==4:
        sensor=optical_mask(frame)
        unmix(lin,given,sensor,frame)
    guard=1.-.978*amount*screen
    if log is not None:
        if s==4:
            log['geometry_mask_pixels']=int((frame==0).sum())
            log['frame_mask_pixels']=int((sensor==0).sum())
            log['frame_mask_delta']=float(np.max(abs(given-lin)[sensor==0]))if np.any(sensor==0)else 0.
            assert log['frame_mask_delta']==0.
        inside=on>.5
        log['volume']=dict(layers=5,orb_pixels=int(inside.sum()),
            transmission=float(np.exp(-image(front)[inside]).mean())if inside.any()else None,
            cloud_extent=float(density.max()),response=float(np.max(abs(changed-lin))),
            peak_ground=float(np.max(abs(given-lin)[sky==0]))if np.any(sky==0)else None)
    return given,guard
