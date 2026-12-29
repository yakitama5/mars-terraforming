"""上の口金だけを削り、工具を掛ける二面と片側の抜け止めを作る。"""
import numpy as np
from gasket45 import collar
from pack import ALLOY, SEAL, WEB, finish

# life31 の断面番号、半径 mm、次の帯、粉、擦れ、削り込み、爪の高さ mm
OXIDE = 6
PROFILE = [
    (90,    23,   SEAL,  .56, 0,   0, 0),
    (90.6,  24,   ALLOY, .37, .1, .6, 0),
    (91,    26,   ALLOY, .08, 1,   1, 0),
    (91.3,  26.3, ALLOY, .09, .6,  1, 0),
    (94.85, 26.3, ALLOY, .13, .3,  1, 0),
    (95.25, 26,   ALLOY, .04, 1,   1, 0),
    (95.6,  24,   SEAL,  .69, .1, .8, 0),
    (96,    23.8, SEAL,  .9,  0,  .5, 0),
    (97,    24,   OXIDE, .53, 0,   0, 0),
    (98,    27,   ALLOY, .13, .8,  0, 1),
    (98.6,  28,   OXIDE, .14, .9, .3, 3),
    (99.1,  28,   OXIDE, .34, .1, .6, 5),
    (99.5,  27,   OXIDE, .49, 0,   1, 6),
    (99.75, 27,   OXIDE, .12, 0,   1, 6),
    (100.5, 27,   OXIDE, .18, 0,   1, 6),
    (100.7, 27,   OXIDE, .45, 0,   1, 5),
    (101,   28.6, WEB,   .08, .8, .3, 1),
    (102,   27,   WEB,   .53, 0,   0, 0),
]


def machine(cut):
    # 蛇腹以下の座標・変形・汚れはそのまま。隣接する二断面の間で軸と重みを補間。
    n = 40
    count = 13*n
    rings = np.array(cut.vertices[-count:]).reshape(13,n,3)
    centres = rings.mean(1)
    rays = rings-centres[:,None]
    rays /= np.linalg.norm(rays,axis=2,keepdims=True)
    skin = np.array(cut.skin[-count:]).reshape(13,n,-1)
    del cut.vertices[-count:], cut.skin[-count:]
    del cut.faces[-count+n:], cut.slots[-count+n:]
    pts, weights, bands, marks = [], [], [], []
    i = np.arange(n)
    for h,r,metal,dust,wear,amount,height in PROFILE:
        j = min(11,int(h)-90)
        fraction = h-90-j
        def blend(a):
            return a[j]+fraction*(a[j+1]-a[j])
        # 工具面は中心から ±27°。受け側では位相をずらす。
        phase = 4 if h<97 else 7
        angle = (i-phase+5)%10-5
        plane = np.minimum(1.,np.cos(.48)/np.cos(angle*np.pi/20))
        radius = r*(1+amount*(plane-1))
        lug = np.interp(i,[0,6,7,8,10,11,12,39],[0,0,.8,1,1,.8,0,0])
        radius += height*lug
        pts.append(blend(centres)+radius[:,None]*blend(rays))
        weights.append(blend(skin))
        band = np.full(n,metal)
        deposit = np.tile([dust,wear,1.],(n,1))
        if height>=3:
            band[6:11] = [SEAL,ALLOY,ALLOY,ALLOY,SEAL]
            deposit[[6,12],0] = .83
            deposit[[7,11],1] = 1.
            if h==99.75:
                band[8:10] = OXIDE
        if metal==ALLOY:
            deposit[np.abs(angle)==3,1] = 1.
        bands.append(band)
        marks.append(deposit)
    pts[0],pts[-1] = rings[0],rings[-1]
    cut.deposit = np.vstack([cut.deposit[:-count], np.array(marks).reshape(-1,3)])
    # 直接つなぎ、爪の裏に筒の面を残さない。
    collar.pack.Pattern.grid(cut,np.array(pts),np.array(weights),np.array(bands),True)


def fit(body):
    cut = collar.Collar(body)
    cut.panel()
    indices = cut.hose()
    machine(cut)
    # Blender は未割り当ての材質番号を丸めるため、追加後に面番号を確定。
    obj = cut.link()
    mesh = obj.data
    oxide = finish('Anodised socket',(.197,.158,.109),.7,.48,.055)
    collar.weather(oxide,True)
    assert len(mesh.materials)==OXIDE
    mesh.materials.append(oxide)
    mesh.polygons.foreach_set('material_index',np.array(cut.slots,'i'))
    # 小口と工具面の境で法線を分ける。爪は側面だけ角を残す。
    start = len(mesh.polygons)-(len(PROFILE)-1)*40
    for j,(h,*_) in enumerate(PROFILE[:-1]):
        for i in range(40):
            if (h==91.3 and 1<=i%10<7) or (98.6<=h<=100.7 and i in (6,10)):
                mesh.polygons[start+j*40+i].use_smooth = False
    mesh.update()
    return obj,indices
