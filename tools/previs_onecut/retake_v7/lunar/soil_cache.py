"""月面マクロの地表と、変位した三角面に着地する二段の飛砂を焼き込む。"""
from pathlib import Path
import ctypes
import shutil
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'retake_v6/scene06'))
import deposit
import reflight
from deposit import read, dump, sha, smooth, field, rows, eject06

CACHE = ROOT / 'assets/v7_retake_assets/lunar'
SOIL = CACHE / 'regolith02/bed10'
FLIGHT = SOIL.parent / 'flights10'
SOURCE = deposit.OUT / 'bed10'
PATHS = deposit.OUT / 'flights10/paths.npz'


def shoulder(a, delta):
    """圧入時の排除量を保ち、狭い山の頂点を踏み崩した3方向へ分散する。"""
    q = a[rows(a, -.076, .076)]
    x, y = q[None,:], q[:,None]
    d = np.hypot(x,y)
    chip = field(176,x,y,.0023)
    shelf = field(760,x,y,.006)
    drift = field(621,x,y,.015)
    radius = d + .0037*drift + .0015*shelf + .00051*chip
    skirt = .0049*np.exp(-((radius-.026)/.018)**2)
    for a0,b0,c,w,h in ((-.026,-.018,.0093,.015,.024), (.024,-.024,.008,.021,.026),
                        (.012,.037,.005,.031,.019),(-.039,.021,.006,.023,.018)):
        u = (x+.003*shelf-a0)/w
        v = (y+.0024*drift-b0)/h
        skirt += c*np.exp(-u*u-v*v)
    skirt *= smooth((d-.005)/.015)*smooth((.073-d)/.018)
    lift = skirt*np.clip(1.+.14*drift+.119*shelf+.072*chip,.55,1.43) + .064*delta*smooth((d-.005)/.01)
    motion = (lift*(delta.sum(dtype=float)/lift.sum(dtype=float))).astype('f')
    volume = float(motion.sum(dtype=float)*.48**2)
    assert abs(volume-45.4244)<.001 and not np.any(motion[d<.005])
    return motion, dict(volume_cm3=volume, before_mm=1000.*float(delta.max()),
                        peak_mm=1000.*float(motion.max()))


def surface():
    """足跡とポール支持点を残し、その間の実地形に崩れた細い土手を作る。"""
    original = read(SOURCE / 'geometry.json')
    assert sha(SOURCE/'floor.npz') == original['terrain']
    with np.load(SOURCE / 'floor.npz') as src:
        a, z, color, delta = (src[k] for k in ('a','z','color','delta'))
    cut = rows(a, -.132, .132)
    q = a[cut]
    x, y = q[None,:], q[:,None]
    radius = np.hypot(x,y)
    mask = smooth((radius-.005)/.005) * smooth((.13-radius)/.034)
    # 斜光に向いた薄層と風化した小片の崩落。0.48 mm格子で標本化。
    fine = field(1052,x,y,.00075)
    pocket = field(1489,x,y,.0037)
    crust = field(2403,x,y,.012)
    ledge = field(9332,x,y,.021)
    slope = (.16*x + .98*y + .0125*ledge + .0026*pocket + .00017*fine)
    chip = np.exp(-((slope-.023)/.0028)**2) - .81*np.exp(-((slope-.027)/.00185)**2)
    bank = .00085*chip*smooth((crust+.49)/1.07)
    loose = .00031*pocket + .00014*fine + .00039*crust + .00082*ledge
    height = (bank + loose)*mask
    prev = z[cut, cut].copy()
    z[cut,cut] += height
    color[cut,cut] += mask*(.047*pocket + .076*crust - .045*ledge)
    assert np.array_equal(prev[radius<=.005], z[cut,cut][radius<=.005])
    delta, displaced = shoulder(a, delta)
    np.savez(SOIL/'floor.npz', a=a, z=z, color=color, delta=delta)
    for name in ('sightlines.json','flexion.json','flexion.npz'):
        shutil.copyfile(SOURCE/name, SOIL/name)
    # 細い粉が割れ目に寄り、所々に大きめの凝集粒を残す。
    rng = np.random.default_rng(875110)
    base = np.load(SOURCE/'clumps.npy')
    xx, yy = rng.uniform(-.125,.125,(2,95000))
    dist = np.hypot(xx,yy)
    breakup = field(1489,xx,yy,.0037)
    keep = (dist>.004) & (rng.random(len(xx)) < (.71-.4*breakup)*smooth((.125-dist)/.028))
    xx, yy = xx[keep], yy[keep]
    r = .000072+.00016*rng.random(len(xx))**2.5
    extra = np.column_stack((xx, yy, r))
    cloud = np.vstack((base, extra)).astype('f')
    np.save(SOIL/'clumps.npy', cloud)
    stats = dict(base=original['terrain'], terrain=sha(SOIL/'floor.npz'), z=original['z'],
                 contact_vertex=original['contact_vertex'], clumps=sha(SOIL/'clumps.npy'),
                 grains=len(cloud), additional=len(extra), source=sha(Path(__file__)),
                 movement_mm=np.percentile(height*1000, [0, 5, 50, 95, 100]).tolist(),
                 after=deposit.depth_metrics(a,z), displacement=displaced)
    dump(SOIL/'geometry.json', stats)
    print('VERIFIED', stats,flush=True)


def install():
    deposit.ground.DIR = SOIL
    deposit.ground.DST = FLIGHT
    deposit.ground.use()


def solve():
    """V6 で実測した放射方向を維持し、接写で見える初撃の粒径と速度を決め直す。"""
    install()
    assert sha(PATHS) == read(PATHS.with_name('evidence.json'))['paths']
    rng = np.random.default_rng(13893)
    with np.load(PATHS) as raw:
        phase = raw['phase']
        # 2回目の圧入はすでに全景。最初の打撃だけレンズ前に散る大粒を減らす。
        keep = phase | (rng.random(len(phase)) < np.choose(raw['level'], [.36, .119, .037]))
        data = {k:raw[k][keep].copy() for k in ('born','phase','size','level','edge','p','v','spin','yaw')}
    p, v, edge, b = (data[k] for k in ('p','v','edge','born'))
    early = ~data['phase']
    d = np.choose(data['level'][early], [1., .803, .703])
    data['size'][early] *= d
    edge[early] *= d
    amplitude = rng.uniform(.60, .99, early.sum())
    v[early,:2] *= (.57*amplitude)[:,None]
    v[early,2] *= .773*amplitude
    g = eject06.Floor()
    g.a = g.a.astype(float)
    g.z = g.z.astype(float)
    g.settled = g.settled.astype(float)
    delta = g.settled-g.z
    contact = reflight.solver(FLIGHT)

    def floor(x, y, frame):
        at = g.sample(x,y)
        return at+eject06.compression(frame)*(g.sample(x,y,True)-at)

    def gap(a, vel, begin, dt):
        point, _ = eject06.flight(a,vel,np.broadcast_to(dt,len(a)))
        return point[:,2] - edge - floor(*point[:,:2].T,begin+30*dt)

    def hit(a, vel, begin):
        dt = np.empty(len(a))
        faces = ctypes.c_longlong()
        rc = contact(len(g.a), g.a, g.z.ravel(), delta.ravel(),
                     len(a), a, vel, begin, edge, dt, ctypes.byref(faces))
        assert rc == -1, (rc, a[rc])
        residual = np.max(abs(gap(a,vel,begin,dt)))
        assert residual < 1e-8
        return dt, dict(segments=faces.value, residual_mm=float(1e3*residual))

    p[:,2] = floor(*p[:,:2].T,b) + edge
    for t in (.00001,.00012,.0004,.001,.003,.008):
        v[gap(p,v,b,t)<.018*t,:2] *= .61
    first, audit = hit(p,v,b)
    q, landing = eject06.flight(p,v,first)
    impulse = landing*rng.uniform(.11,.42,(len(p),1))
    impulse[:,2] = np.maximum(0.,-landing[:,2])*rng.uniform(.041,.231,len(p))
    second, rebound = hit(q,impulse,b+30*first)
    second[second<.0003] = 0.
    rest, _ = eject06.flight(q,impulse,second)
    rest[:,2] = g.sample(*rest[:,:2].T,True)+edge
    stop = b+30*(first+second)
    data.update(first=first,q=q,rebound=impulse,second=second,rest=rest,stop=stop)
    np.savez(FLIGHT/'paths.npz', **data)
    # 各飛翔区間の端点・着地の照合と別に、内部31時点で地中への潜りを検査。
    for row,pos,vel,start,span in ((audit,p,v,b,first),(rebound,q,impulse,b+30*first,second)):
        lo = np.full(len(b), np.inf)
        for u in np.arange(1,32)/32:
            lo = np.minimum(lo, gap(pos,vel,start,span*u))
        row['minimum_inside_mm'] = float(1000*lo[span>0].min())
        row['below'] = int(np.sum((span>0) & (lo < -1e-8)))
        assert not row['below'], row
    rec = dict(ground=sha(SOIL/'floor.npz'), paths=sha(FLIGHT/'paths.npz'),
               source=sha(PATHS), host=sha(Path(__file__)), solver=sha(reflight.CPP),
               n=len(b), first_count=int(early.sum()), gravity=eject06.G,
               loft_mm=np.percentile(1e3*v[early,2]**2/(2*eject06.G), [5,50,95,100]).tolist(),
               first_flight=audit, bounce=rebound, last_frame=float(stop.max()),
               first_frame=float(b.min()))
    dump(FLIGHT/'evidence.json',rec)
    print('VERIFIED', rec,flush=True)


if __name__ == '__main__':
    SOIL.mkdir(parents=True, exist_ok=False)
    FLIGHT.mkdir()
    surface()
    solve()
