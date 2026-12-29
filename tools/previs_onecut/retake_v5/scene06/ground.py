"""接地原点と着陸脚を残し、近景だけ粉の堆積・踏跡・圧入の崩れへ作り直す。"""
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
SRC = BASE / 'retake_v4/scene06'
sys.path.insert(0, str(SRC))
import topography06 as topo
import eject06
from mare import field, smooth, patch, rows
from base06 import HOME, dump, read, sha
from stunt06 import feet, rad

OUT = BASE / 'assets/v5_retake_assets/scene06'
DIR = OUT / 'bed02'
DST = OUT / 'flights02'
ORIGINAL = HOME / 'terrain02'


def use():
    topo.DIR = eject06.DIR = DIR
    eject06.DST = DST


def tread(a, z, tone, center, angle, seed):
    """ブーツを引き抜いた跡。押された底と外に流れた粉の稜線を別に作る。"""
    cx, cy = center
    iy, ix = patch(a, cx, cy, .275)
    x, y = a[None, ix] - cx, a[iy, None] - cy
    u = x * np.cos(angle) + y * np.sin(angle)
    v = y * np.cos(angle) - x * np.sin(angle)
    wear = field(seed, x,y,.017) + .34 * field(seed+1, x,y,.005)
    signed = ((abs(u)/(.074+.006*np.tanh(22*v)))**3.1 + (abs(v)/.153)**3.1)**(1/3.1)
    rim = signed + .044*wear + .011*field(seed+2,x,y,.0026)
    depth = (.014 + .0047*np.cos((v+.087)*15)) * (1-smooth((rim-.895)/.123))
    ribs = np.cos((v+.003*wear+.043*abs(u))*271.)
    grooves = .0078*smooth((ribs+.21)/.38) * (1-smooth((rim-.827)/.071))
    lost = 1-.42*smooth((wear+.23)/.85)
    lip = (.0068+.0042*wear+.0016*field(seed+2,x,y,.0043))*np.exp(-((rim-1.061)/.114)**2)*lost
    z[iy,ix] += lip - depth - grooves
    tone[iy,ix] -= .079*(1-smooth((rim-.83)/.20)) + .05*lip/.005


def sculpt():
    DIR.mkdir(parents=True, exist_ok=True)
    base = read(ORIGINAL/'geometry.json')
    assert base['terrain'] == sha(ORIGINAL/'floor.npz')
    with np.load(ORIGINAL/'floor.npz') as data:
        a,z,tone,delta = (data[k] for k in ('a','z','color','delta'))
    sl = rows(a,-1.24,1.24)
    x,y = a[None,sl],a[sl,None]
    r = np.hypot(x,y)
    relief = z[sl,sl]
    color = tone[sl,sl]
    # 低い流線状の堆積。圧入点の半径4mmと荷重を受ける靴底の高さは原寸を保つ。
    mask = (1-smooth((r-.48)/.62))*smooth((r-.004)/.007)
    for cx,cy,yaw in feet.values():
        dx,dy = x-cx,y-cy
        theta = rad(yaw+90)
        u,v = dx*np.cos(theta)+dy*np.sin(theta),dx*np.sin(theta)-dy*np.cos(theta)
        footprint = ((u/.090)**6+(v/.186)**6)**(1/6)
        mask *= smooth((footprint-1.035)/.26)
    belt = field(721,x,y,.084)
    veins = field(722,x,y,.031)
    fine = field(723,x,y,.0043)
    dust = field(724,x,y,.00131)
    bunch = smooth((.48+.38*belt+.28*veins))
    ripple = x*.714+y*.69+.013*belt+.0037*veins
    powder = .002*field(730,x,y,.115) + .00085*veins
    powder += .00057*(.2+.75*bunch)*np.sin(94*ripple+1.67*veins)
    powder += .00056*field(731,x,y,.0088)+(.00047*fine+.000291*dust)*(.55+1.02*bunch)
    powder += .000145*field(732,x,y,.00069)
    relief += mask*(powder-.85*relief)
    color += mask*(.039*belt+.021*veins+.026*dust-.94*color)
    # 荷重跡から遊離した粉の小さな縁。
    for index, (cx,cy,yaw) in enumerate(feet.values()):
        dx,dy = x-cx,y-cy
        theta = rad(yaw+90)
        u,v = dx*np.cos(theta)+dy*np.sin(theta),dx*np.sin(theta)-dy*np.cos(theta)
        rim = ((u/.090)**6+(v/.186)**6)**(1/6)
        ridge = np.exp(-((rim+.022*fine-1.168)/.092)**2)*smooth((rim-1.041)/.082)
        relief += ridge*(.0027+.0014*veins+.0007*fine)
    # 端だけ画面に入る既存歩行の最後の一歩と、遠景へ続く2歩。
    for j,(cx,cy,angle) in enumerate([(.355,.077,-1.64),(.747,-.160,-1.755),(1.182,-.085,-1.64)]):
        tread(a,z,tone,(cx,cy),angle,174+j*3)
    core = rows(a,-.076,.076)
    u,v = a[None,core],a[core,None]
    # 先端の両脇を二度の押し込みで盛り上げ、低い扇へ逃す。
    rho=np.hypot(u,v)
    noise=field(193,u,v,.0021)+.55*field(194,u,v,.00091)
    delta = delta*.78 + (.00073*noise+.00145)*np.exp(-((rho-.032-.004*noise)/.012)**2)
    delta *= 1-smooth((rho-.055)/.015)
    np.savez(DIR/'floor.npz',a=a,z=z,color=tone,delta=delta.astype('f'))
    # 実形状の細粒を近景に厚く。粒径の中心は解像できる凝集径に合わせる。
    rng=np.random.default_rng(1969072010)
    packs=[]
    for count, center, ext, size in [
      (104000,(.035,-.035),(.248,.215),(.000140,.000548)),
      (27000,(.011,-.012),(.20,.15),(.00024,.00084)),
      (26000,(.06,.09),(.51,.55),(.00023,.00102)),
      (10000,(0,0),(2.2,2.2),(.0005,.0029))]:
        x,y=rng.uniform(-1.,1.,(2,count*3))*np.array(ext)[:,None]+np.array(center)[:,None]
        cover=.61+.17*field(953,x,y,.044)+.23*field(954,x,y,.0076)
        keep=(np.hypot(x,y)>.007)&(rng.random(len(x))<cover)
        for cx,cy,yaw in feet.values():
            keep &= np.hypot(x-cx,y-cy)>.202
        length=min(count,keep.sum())
        rr=size[0]+(size[1]-size[0])*rng.random(length)**2.35
        packs.append(np.stack([x[keep][:length],y[keep][:length],rr],axis=1))
    cloud=np.vstack(packs).astype('f')
    np.save(DIR/'clumps.npy',cloud)
    use()
    bed=topo.Floor()
    flag=np.load(HOME/'survey01/flag.npy')
    below=flag[flag[:,2]<.24]
    plane=bed.sample(*below[:,:2].T)-below[:,2]
    assert abs(float(plane.max())-base['z'])<1.e-10
    rec=dict(source=sha(Path(__file__)),substrate=base['terrain'],
             terrain=sha(DIR/'floor.npz'),clumps=sha(DIR/'clumps.npy'),grains=len(cloud),
             z=float(plane.max()),contact_vertex=below[plane.argmax()].tolist(),
             diameter_mm=np.percentile(2e3*cloud[:,2],[1,50,90,99]).tolist(),
             pitch_m=float(a[len(a)//2+1]),sun=topo.sun().tolist())
    dump(DIR/'geometry.json',rec)
    print('VERIFIED grains',rec,flush=True)


if __name__=='__main__':
    sculpt()
    eject06.generate()
