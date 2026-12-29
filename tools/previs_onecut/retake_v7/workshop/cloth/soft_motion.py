"""同じ面の上で材質由来の輝度差を追い、切り替え直前・直後まで30fpsで比較する。"""
import subprocess
import sys
sys.dont_write_bytecode = True
import cv2
import numpy as np
from soft_config import HERE, ASSETS, STORE, ORIGINAL, PROOF, SHOTS, FRAMES, sha, read, write
from zones import surfaces
sys.path.insert(0,str(HERE.parents[1]))
from ocean import cradle, cloth


def screen(xyz, focal):
    x,y,z = xyz.T
    return np.stack((640.-focal*x/z,360.+focal*y/z,-z),axis=1).astype('f')


class Projection:
    def __init__(self):
        with np.load(PROOF/'profile.npz') as movie, np.load(STORE/'scan87.npz') as raw:
            xyz = movie['xyz']
            self.clock = {int(f):(xyz[i],p) for i,(f,p) in enumerate(movie['records'])}
            self.tri = movie['triangles'].astype('i')
            # 照合済みの位置から検査用の部分メッシュと全身の頂点対応を復元。
            idx = cv2.flann_Index(raw['xyz'],dict(algorithm=1,trees=1))
            order, dist = idx.knnSearch(self.clock[87][0],1,params=dict(checks=32))
            order = order[:,0]
            assert np.all(np.diff(order)>0.) and np.max(dist)<.01**2
            assert np.array_equal(movie['tags'],raw['tags'][order])
            tags = movie['tags']
            left = np.char.startswith(tags,'L_')
            arm = raw['Cuff weave'][order]
            head = raw['Portrait head'][order]
            hair = raw['S04_HairZone'][order]
            self.weights = dict(face=head*(1.-hair), hair=head*hair, arm=arm*left,
                                hand=raw['K40 skin'][order]*left)
        self.max_alignment = 0.
        for f in SHOTS:
            with np.load(STORE/f'scan{f}.npz') as sample:
                gap = np.linalg.norm(self.clock[f][0]-sample['xyz'][order],axis=1)
                assert gap.max()<.01
                self.max_alignment = max(self.max_alignment,float(gap.max()))
        self.previous = None

    def sample(self, f, change):
        xyz, focal = self.clock[f]
        depth, hit, bary = surfaces(screen(xyz,focal),self.tri,1280,720)
        depth[hit<0] = 1.e5
        use = hit>=0
        y,x = np.nonzero(use)
        corners, weights = self.tri[hit[use]], bary[use]
        result = {}
        if self.previous and len(corners):
            q, lens, last_depth, last = self.previous
            prev = (q[corners]*weights[:,:,None]).sum(1)
            pos = screen(prev,lens)
            coordinates = pos[:,:2]-.5
            # 再投影先が異なる面なら除く。OpenCVの座標上限に備えて横幅を固定。
            def fetch(a):
                points = np.pad(coordinates,((0,(-len(pos))%512),(0,0)))
                values = cv2.remap(a,points.reshape(-1,512,2),None,cv2.INTER_LINEAR,
                                   borderMode=cv2.BORDER_CONSTANT,borderValue=1.e5)
                return values.ravel()[:len(pos)]
            seen = np.abs(fetch(last_depth)-pos[:,2])<2.
            moved = change[use]-fetch(last)
        for part, field in self.weights.items():
            mask = np.zeros_like(depth,'u1')
            mask[use]=(field[corners]*weights).sum(1)>.91
            inside = cv2.erode(mask,np.ones((7,7),'u1'))[y,x]>0
            if inside.sum()<100:
                continue
            values = change[use][inside]
            item = dict(pixels=len(values), shift=float(values.mean()),mae=float(np.abs(values).mean()))
            if self.previous and np.count_nonzero(inside&seen)>100:
                delta = moved[inside&seen]
                item.update(visible=len(delta),surface_step=float(np.abs(delta).mean()),
                            signed_step=float(delta.mean()),p95=float(np.percentile(np.abs(delta),95)))
            result[part]=item
        self.previous = xyz,focal,depth,change
        return result


def image(home,f):
    path = home/f'plates/{f:04}.png' if f in FRAMES else ASSETS/f'v6_retake_assets/C/01/show/plates/{f+1384:04}.png'
    result = cv2.imread(str(path))
    assert result.shape==(720,1280,3)
    return result


def compare():
    mesh = Projection()
    timeline = range(44,179)
    report = []
    video = STORE/'comparison.mp4'
    temp = video.with_suffix('.writing.mp4')
    command = ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24',
               '-s','1280x672','-r','30','-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p',
               '-threads','2','-crf','13','-preset','fast','-movflags','+faststart',str(temp)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as ff:
        for f in timeline:
            a,b = image(ORIGINAL,f), image(STORE,f)
            # 海面の変化を肌の変化と混同しないよう原画で測り、試写時には両方の海を戻す。
            field = cv2.cvtColor(b.astype('f')-a,cv2.COLOR_BGR2GRAY)
            parts = mesh.sample(f,field)
            frame = np.empty((672,1280,3),'u1')
            frame[:32] = (21,18,15)
            for x,src,home,fn in [(0,a,ORIGINAL,cradle.apply),(640,b,STORE,cloth.apply)]:
                result = fn(src,4,f)
                frame[32:,x:x+640] = result[80:,640:]
                cv2.putText(frame,f'{home.name}    G{f+1384}    F{f:03}    30 fps',
                            (x+16,23),0,.58,(201,215,231),1,cv2.LINE_AA)
            ff.stdin.write(frame.tobytes())
            report.append(dict(F=f,G=f+1384,regions=parts,new_clip=int(np.sum((b==255)&(a<255)))))
        ff.stdin.close()
        assert ff.wait()==0
    temp.replace(video)
    preview = cv2.VideoCapture(str(video))
    assert preview.isOpened() and preview.get(cv2.CAP_PROP_FPS)==30
    for _ in timeline:
        ok, frame = preview.read()
        assert ok and frame.shape==(672,1280,3)
    assert not preview.read()[0]
    preview.release()
    summary = {}
    for part in ('arm','face','hair','hand'):
        changes = [(r['regions'][part]['surface_step'],r['F']) for r in report
                   if 'surface_step' in r['regions'].get(part,{})]
        worst, peak = max(changes)
        summary[part] = dict(max_mean_change=worst, F=peak,
                             p95=float(np.percentile([d for d,f in changes],95)))
    write(STORE/'movement.json',dict(records=report,summary=summary,alignment_mm=mesh.max_alignment,
                                     movie_sha256=sha(video),profile_sha256=sha(PROOF/'profile.npz')))
    print('VERIFIED',len(report),summary,flush=True)


if __name__ == '__main__':
    compare()
