"""雲の層を月の寄りから窓の手前まで運ぶ。岩、海面、月の輪郭、点光源には手を入れない。"""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import argparse

import cv2
import numpy as np
import loft
from air import ROOT,OLD,OUT,tl,TAKE,W,H,anchor,get
from tone import U,V,cover,ramp,blur,ease,LIGHT

BASE=OLD/'C/01/show'
COLOUR='Gold03'
BANK='Shed01'
cv2.setNumThreads(1)


@lru_cache
def inputs():
    subset={r['G']:r for r in tl.read(ROOT/COLOUR/'index.json')}
    source=tl.read(BASE/'frames.json')
    return subset,source


def source(g):
    selected,original=inputs()
    name=f'{g:04}.png'
    if g in selected:
        return ROOT/COLOUR/'plates'/name,selected[g]['sha256']
    return BASE/'plates'/name,original[g-1]['source']


def mask(g):
    rot,focal,(cx,cy,r)=loft.sky(g)
    assert np.isfinite(focal)
    v=((H/2-V)/focal).astype('f')
    u=((U-W/2)/focal).astype('f')
    elevation=(rot[2,0].item()*u+rot[2,1].item()*v-rot[2,2].item())/np.sqrt(1.+u*u+v*v)
    sky=ramp(.029,.091,elevation)
    if g<=1194:
        _,terrain=get(TAKE,g)
        sky*=cover(g,terrain)
    delta=np.hypot(V-cy,U-cx)/r
    keep=ramp(1.,1.017,delta)
    return sky*keep,delta,elevation


def develop(input_bgr,g,raw):
    field=cv2.resize(raw,(W,H),interpolation=cv2.INTER_CUBIC)
    rho,light,hair=cv2.split(np.clip(field,0.,1.))
    keep,angle,el=mask(g)
    linear=LIGHT[input_bgr]
    y=linear[:,:,0]*.0722+linear[:,:,1]*.7152+linear[:,:,2]*.2126
    dusk=1.-ease(1122,1179,g)
    red=1.-ease(1137,1181,g)
    weight=ease(1112,1144,g)*(1.-ease(1343,1401,g))
    # 厚い層の陰から出る銀色の縁。高い筋雲には地平線の色が最後まで残る。
    scatter=np.exp(-np.maximum(0.,angle-1.)*.804)
    ambient=.0065+.002*scatter+.021*dusk
    light_col=np.array([1.346,.893,.665],'f')*(1.-red)+np.array([.812,.895,1.466],'f')*red
    key_col=np.array([1.193,.915,.77],'f')*(1.-red)+np.array([.55,.842,1.488],'f')*red
    # 半透明の薄い層を複数通る。雲の芯と背景星の間を不用意に塗りつぶさない。
    rim=rho-blur(rho,3.8)
    silver=np.clip(light+.117*rim,0.,rho)
    source=rho*ambient+silver*(.061+.082*scatter+.073*dusk)
    cover=rho*.273
    high=hair*.159
    pale=(.013+.025*scatter+.038*dusk)*high
    tint=linear*(1.-high)[...,None]+pale[...,None]*light_col
    result=tint*(1.-cover)[...,None]+(.273*source)[...,None]*key_col
    # 輝度の高い古い雲に、手前の筋雲のやわらかい遮光を反映する。
    pressure=blur(ramp(.021,.155,y),2.55)
    line=.124*pressure*(.062+.73*hair+.56*rho)
    result*=1.-line[...,None]
    # 薄明・月夜の前方散乱。月の縁に人工的な暗い輪を作らず、照らされた雲ほど明るくする。
    exterior=np.maximum(0.,angle-1.)
    aureole=(.0022+.0056*rho+.0062*hair)/(1.+4.9*exterior*exterior)
    aureole+=.0068*np.exp(-9.6*exterior)
    result+=aureole[...,None]*np.array([1.246,1.,.73],'f')
    stars=ramp(.009,.052,y-blur(y,1.45))
    alpha=weight*keep*(1.-stars)
    output=anchor.encode(linear+(result-linear)*alpha[...,None])
    assert np.array_equal(output[keep==0],input_bgr[keep==0])
    assert np.array_equal(output[el<=0.],input_bgr[el<=0.])
    impact=cv2.absdiff(output,input_bgr)
    overlap=0
    if g>=1278:
        ocean=tl.get(OUT/f'ocean/silver01/{g:04}.png')
        overlap=int(np.count_nonzero(((ocean!=128).any(axis=2)) & (impact.max(axis=2)>0)))
        assert overlap==0
    return output,dict(mean=float(impact.mean()),max=int(impact.max()),weight=weight,overlap=overlap,
                       area=int(np.count_nonzero(impact.max(axis=2))),moon_protected=int((angle<=1.).sum()))


def render(name,g):
    plate,origin=source(g)
    assert tl.sha(plate)==origin
    sky=ROOT/BANK/f'{g:04}.npz'
    meta=tl.read(sky.with_suffix('.json'))
    assert meta['recipe']==loft.recipe() and meta['sha256']==tl.sha(sky)
    folder=ROOT/name
    path=folder/f'plates/{g:04}.png'
    note=folder/f'log/{g:04}.json'
    recipe=tl.sha(Path(__file__))
    if note.exists():
        saved=tl.read(note)
        assert saved['recipe']==recipe and saved['sha256']==tl.sha(path) and saved['base']==origin
        return saved
    with np.load(sky,allow_pickle=False) as content:
        out,marks=develop(tl.get(plate),g,content['layer'].astype('f'))
    assert cv2.imwrite(str(path),out,[cv2.IMWRITE_PNG_COMPRESSION,2])
    row=dict(G=g,**marks,base=origin,sha256=tl.sha(path),recipe=recipe,cloud=meta['sha256'])
    tl.dump(note,row)
    return row


def run(take,spec,workers):
    assert take.isidentifier()
    folder=ROOT/take
    (folder/'plates').mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(workers) as pool:
        rows=[]
        for i,row in enumerate(pool.map(lambda g:render(take,g),loft.choose(spec))):
            if spec!='all' or i%25==0:
                print(row['G'],round(row['mean'],2),row['max'],row['area'],flush=True)
            rows.append(row)
    if spec=='all':
        assert len({r['sha256'] for r in rows})==loft.LAST-loft.FIRST+1
        tl.dump(folder/'index.json',rows)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('take')
    p.add_argument('spec')
    p.add_argument('--workers',type=int,default=2)
    run(**vars(p.parse_args()))
