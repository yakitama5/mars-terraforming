"""露光中に飛行し続ける砂を投影し、カメラだけによる流れと合成移動を分ける。"""
import json
import sys
import numpy as np
from retreat_check import ASSETS,BOARD,Floor,read,sha,screen,soil_cache,camera06
from retreat_rail import path


def projected(cameras,samples,size):
    start,mid,end = cameras
    opened,centre,closed = samples
    p = screen(mid,centre)
    visible = np.all((p>=[0.,0.])&(p<[1280.,720.]),axis=1)
    z = -((centre-mid[:3])@camera06.rotation(*mid[3:5])[:,2])
    diameter = 2*size*mid[5]*1280./(36.*z)
    line = np.linalg.norm(screen(end,closed)-screen(start,opened),axis=1)
    drift = np.linalg.norm(screen(end,centre)-screen(start,centre),axis=1)
    def percentiles(metric):
        return np.percentile(metric[visible],[50,90,99]).tolist() if np.any(visible) else []
    return dict(in_frame=int(visible.sum()),over_pixel=int((visible&(diameter>=1.)).sum()),
                diameter=percentiles(diameter),travel=percentiles(line),camera=percentiles(drift))


def inspect(take):
    assert take.startswith('Retreat') and take.isidentifier()
    folder = ASSETS/'scene06'/take
    dest = folder/'qc'
    dest.mkdir(exist_ok=True,parents=True)
    raw = np.array(read(BOARD/'rail.json')['samples'])
    t,a = raw[:,0],raw[:,1:]
    b = path(t,a)
    test = folder/'rail.json'
    if test.exists():
        assert np.max(abs(np.asarray(read(test)['samples'])[:,1:]-b))<1e-10
    cloud = soil_cache.eject06.Cloud(Floor())
    source = soil_cache.FLIGHT/'paths.npz'
    assert sha(source)==read(soil_cache.FLIGHT/'evidence.json')['paths']
    rows = []
    for f in range(95,179):
        rec = read(BOARD/'frames'/f'{f:04}.json')
        assert cloud.count(f)==rec['body']['dust']['count']
        times = f+np.array([-.25,0.,.25])
        live = (cloud.born<=times[0])&(cloud.stop>times[-1])
        if not np.any(live):
            continue
        xyz = [cloud.state(when)[0][live] for when in times]
        index = t.searchsorted(times)
        values = dict(frame=f,full_exposure=int(live.sum()))
        for key,rail in (('a',a),('b',b)):
            values[key] = projected(rail[index],xyz,cloud.size[live])
        rows.append(values)
    report = dict(source=sha(source),camera_verified=test.exists(),percentile=[50,90,99],
                  note='露光中に飛行している粒の中心が中央時刻で画面に入るもの。直径は公称値、単位はpx。'
                       '地表・竿・他の飛砂による遮蔽や反射、被写界深度は含めない。'
                       'travelは露光の両端での中心位置の距離、cameraは粒を中央時刻の位置に固定した場合。',rows=rows)
    (dest/'dust.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    for row in rows:
        if row['frame'] in (101,104,108,118,132,140):
            print(row['frame'],[(key,row[key]['over_pixel'],*[round(row[key][measure][1],2)
                    for measure in ('diameter','travel','camera')])for key in ('a','b')])


if __name__=='__main__':
    inspect(*sys.argv[1:])
