"""幅1反ずつ異なる帆布。縦糸・塩染み・折り伏せ縫いと補強帯を UV 用に組む。"""
import cv2 as cv
import numpy as np
from clock9 import INPUT,save,sha,check

BOLT = .486
PERIOD = BOLT*6


def flax():
    rng = np.random.default_rng(1550)
    n=3072
    def noise(a,b):
        field=rng.standard_normal((b,a),dtype="f")
        padded = cv.copyMakeBorder(field,2,2,2,2,cv.BORDER_WRAP)
        return cv.remap(padded,x*a+1.5,y*b+1.5,cv.INTER_CUBIC)
    y,x=np.mgrid[0:n,0:n].astype('f')/n
    patina = noise(9,7)*.041+noise(23,19)*.025+noise(76,84)*.024
    lane = noise(94,6)*.019+noise(340,21)*.026+noise(906,8)*.024
    lane += noise(11,157)*.029+noise(36,580)*.032
    # 帆桁側から織り込む縦糸と、往復する横糸の上下を交互に替える。
    warp = np.cos((x*1134.+noise(30,17)*.071)*np.pi)
    weft = np.cos((y*1042.+noise(19,22)*.084)*np.pi)
    threads = .105*warp*weft + .044*(warp**2+weft**2-1.)
    threads += noise(1384,77)*.091+noise(63,1312)*.119+noise(2150,2304)*.074
    salt = np.clip(.7*noise(18,12)+.32*noise(79,82)+.15*noise(212,203)-.55,.0,1.1)
    fold = np.abs(np.mod(x*6.+.5+noise(27,32)*.002,1.)-.5)*BOLT
    y_m = y*PERIOD
    seam = np.where(fold<.009,.794,1.)*np.where(fold<.015,.89,1.)
    stitches = (np.abs(fold-.0063)<.00115)&(np.mod(y_m,.009)<.0053)
    seam[stitches] = 1.108
    salt *= .40+.64*np.exp(-np.square(fold/.048))
    tone = np.maximum(.39,.978+patina+lane+threads-.173*salt)
    tone *= seam
    # 斜めの幅広い補強布。端に並ぶ糸穴は海水を含む。
    dist = np.abs(y_m-1.134+noise(17,6)*.006)
    tone[dist<.057] *= .83
    tone[dist<.043] *= .932
    tone[(np.abs(dist-.048)<.0021)&(np.mod(x*PERIOD,.0134)<.0067)] *= 1.43
    tone[(dist<.056)&(dist>.053)] *= .731
    for i in range(854):
        u,v = rng.integers(0,n,2)
        cv.line(tone,(u,v),(u+int(rng.integers(-1,2)),v+int(rng.integers(2,76))),
                float(rng.uniform(.64,1.24)),int(rng.integers(1,3)))
    for i in range(780):
        u,v=rng.integers(0,n,2)
        cv.line(tone,(u,v),(u+int(rng.integers(3,66)),v+int(rng.integers(-1,2))),
                float(rng.uniform(.62,1.26)),1)
    return np.rint(np.clip(tone[::-1]*.625,.025,.996)*255.).astype("uint8")


if __name__ == "__main__":
    path=INPUT/"flax.png"
    path.parent.mkdir(parents=True,exist_ok=True)
    check(cv.imwrite(str(path),flax()),str(path))
    save(path.with_suffix(".json"),dict(period=PERIOD,sha256=sha(path)))
