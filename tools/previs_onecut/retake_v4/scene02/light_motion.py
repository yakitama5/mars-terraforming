"""静止と同じ露光で使った灯の1/8f全域・主光方位・次カット入口の変化率。"""
from illumination import *


def inspect(take):
    sequence=take.name.startswith(('preview','final'))
    src=take.parent/read(take/'settings.json')['approved_take']/'lamps.npz' if sequence else take/'lamps.npz'
    if sequence:assert digest(src)==read(take/'settings.json')['lamps_sha256']
    raw=np.load(src)
    names=raw['names'].tolist()
    rows=raw['data'].astype(float)
    t=raw['frames']
    assert len(t)==6249 and len(names)==27 and np.isfinite(rows).all()
    energy=rows[...,0]
    velocity=np.gradient(rows,axis=0)*240
    accel=np.gradient(velocity,axis=0)*240
    direction=rows[:,:,4:].reshape(len(t),len(names),4,4)[:,:,:3,2]
    direction=direction/np.linalg.norm(direction,axis=-1,keepdims=True)
    i=int(np.where(t==756)[0][0])
    results={}
    checks=[]
    for path in sorted((take/('frames'if sequence else'keys')).glob('*.json')):
        meta=read(path)
        f=meta['frame']
        lamps=meta['lighting']
        n=8*(f+1)
        assert sorted(lamps)==names
        levels=np.array([[v['energy'],*v['color'],*sum(v['transform'],[])]for v in (lamps[k]for k in names)])
        d=abs(levels-rows[n])
        checks.append(dict(f=f,energy_rgb=float(d[:,:4].max()),matrix=float(d[:,4:].max())))
        assert np.max(d)<1.e-5,(f,d.max(),names[np.unravel_index(d.argmax(),d.shape)[0]])
    for j,k in enumerate(names):
        spike=int(np.argmax(abs(velocity[:,j,0])))
        results[k]=dict(index=j,peak_energy_per_sec=velocity[spike,j,0],at=t[spike],end=rows[i,j].tolist(),
            end_derivative_per_sec=velocity[i,j].tolist(),end_acceleration_per_sec2=accel[i,j].tolist(),
            guard_first=rows[i+1,j].tolist(),toward_lamp_direction=direction[i,j].tolist())
    qa=take/'qa'
    save(qa/'light_motion.json',dict(source=digest(src),rows='energy, RGB, 4x4 matrix row-major',checks=checks,lamps=results))
    packet=[]
    for key,indices in [('main',[22,23,8]),('clouds / rock',[6,4,5,9,10,21]),('grass',[11,18,20,25,26]),
                        ('runners',[0,2,3,13,14,17]),('area W',[1,12,15,16,19,24]),('particles',[7])]:
        packet.append((key,{str(j):energy[:,j] for j in indices}))
    for j in (22,2,13):
        packet.append((f'{j} +Z',dict(zip('XYZ',direction[:,j].T))))
    plot(qa/'light_motion.png','光の出力と向き ／ 照明番号は light_motion.json。F756の先は次の露光のための保護区間。',t,packet,[214,341,421,541,554,590,648,694,720,756])
    print('LIGHT TRAJECTORY',len(t),len(checks),max(row['matrix']for row in checks),max(row['energy_rgb']for row in checks))

if __name__=='__main__':inspect(OUT/sys.argv[1])
