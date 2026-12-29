"""採用した月面360コマを単一のカメラとして検査する。"""
from itertools import groupby
import numpy as np
from quality import read,sha,S,NEXT,tip,summary,continuity
from retreat_check import camera06,BOARD


def camera(chosen):
    raw = np.asarray(read(BOARD/'rail.json')['samples'])
    t = raw[:,0]
    control = raw[:,1:].copy()
    original = control.copy()
    edits = []
    shots = []
    for home,items in groupby(range(1,361),key=chosen.__getitem__):
        first,*rest = items
        last = rest[-1] if rest else first
        shots.append(dict(take=home.name,F=[first,last],G=[2280+first,2280+last],
                          count=last-first+1))
        if home==BOARD:
            continue
        plate = np.asarray(read(home/'rail.json')['samples'])
        assert np.array_equal(t,plate[:,0])
        mask = (t<last+.75) if first==1 else (t>first-.75)&(t<last+.75)
        if first==1:
            shots[-1].update(used=[6,last],covered_by_smoke=[1,5])
        branch = plate[:,1:]
        assert np.array_equal(original[~mask],branch[~mask])
        assert np.array_equal(original[mask],control[mask])
        assert not any(read(home/'rail.json')['end_delta'].values())
        assert sha(home/'track.json')==sha(BOARD/'track.json')
        control[mask] = branch[mask]
        edits.append(dict(take=home.name,exact_to=None if first==1 else first-.75,exact_from=last+.75,
                          source=sha(home/'rail.json')))
    train = (t>=.75)&(t<=360.25)
    p = control[train]
    times = t[train]
    velocity = np.diff(p[:,:3],axis=0)*240
    speed = np.linalg.norm(velocity,axis=1)
    accel = np.linalg.norm(np.diff(velocity,axis=0)*240,axis=1)
    hold = times<=94.25
    assert np.all(p[hold,3:6]==p[0,3:6])
    # 横移動は引きの開始とは分ける。接触の直前から、元の位置が続く範囲を測る。
    fixed_from = .75 if chosen[1]==BOARD else 87.5
    anchor = p[times==94.][0]
    assert np.all(p[hold&(times>=fixed_from),:6]==anchor[:6])
    moved = np.flatnonzero((times>94.25)&np.any(p[:,:6]!=anchor[:6],axis=1))
    moving = np.flatnonzero(speed>1e-5)
    assert np.array_equal(control[t>=343.75],original[t>=343.75])
    report = dict(first_exposure=.75,last_exposure=360.25,samples=len(p),
                  sample_step=.125,shutter=[.5,'CENTER'],fps=30,
                  max_speed_mps=float(speed.max()),max_speed_at=float(times[speed.argmax()]+.0625),
                  max_acceleration_mps2=float(accel.max()),max_acceleration_at=float(times[accel.argmax()+1]),
                  first_motion_threshold_mps=1.e-5,first_motion_at=float(times[moving[0]]+.0625),
                  width_mm=float(36e3*np.linalg.norm(anchor[:3])/anchor[5]),
                  entry_fixed_from=fixed_from,entry_fixed_to=float(times[moved[0]-1]),contact_exposure_end=94.25,changes=edits,
                  note='速度は月面の実寸。1/8コマで制御点の差分を取り、区間の中央時刻を付ける。')
    if chosen[1]!=BOARD:
        # 横移動で斜距離は変わる。接地点を通るセンサー平行面の投影寸法は
        # 光軸方向の深さから計算し、接地時の距離に基づく基準写幅と分ける。
        depth = p[hold,:3] @ camera06.rotation(*anchor[3:5])[:,2]
        report['macro_scale'] = dict(plane_width_mm=float(36e3*depth[0]/anchor[5]),
            max_depth_shift_mm=float(1e3*np.ptp(depth)),
            note='width_mmは接地時の斜距離から計算する基準写幅。plane_width_mmは接地点を通る撮像面に平行な面の写幅。')
        assert report['macro_scale']['max_depth_shift_mm']<1.e-8
    return control[t.searchsorted(np.arange(361))],shots,report


def optical(row,cam):
    err = [np.max(abs(np.array(cam['position_m'])/S-row[:3])),
           np.max(abs(np.array(cam['camera_world'])[:3,:3]-camera06.rotation(*row[3:5]))),
           abs(cam['lens_mm']-row[5]),abs(cam['focus_m']/S-row[6]),abs(cam['fstop']*S-row[7])]
    assert max(err)<1.e-5,(cam['frame'],err)
    return err


def ready(rec):
    # V6と同じ金刺繍を読むための格子。旗の自由端や竿は含めない。
    rectangle = np.array([tip(rec,[x,0,z])for x in (.355,.947) for z in (1.728,2.218)])
    return np.all((rectangle>=0.)&(rectangle<[1280.,720.]))


def emblem(samples):
    first = min(samples)
    assert sorted(samples)==list(range(first,361))
    def stats(start,stop):
        points = [samples[f]for f in range(start,stop+1)]
        sizes = np.array([d['area']for d in points],float)
        changes = np.abs(np.diff(sizes))/sizes[:-1]
        margins = [min(a['right'],a['top'])for a in points]
        out = summary(points)
        out.update(frames=[start,stop],max_area_step_at=int(start+changes.argmax()+1),
                   p95_area_percent_step=out['area_percent_step'][1],max_area_percent_step=out['area_percent_step'][2],
                   min_margin_at=int(start+np.argmin(margins)))
        assert out['minimum_image_margin_px']>0.
        return out
    assert first<=158
    result = stats(first,360)
    common = stats(158,344)
    assert common['minimum_image_margin_px']>18.
    return dict(gold=result,gold_frames=[first,360],gold_common=common,
                gold_note='初めて検査格子が全て入ったコマから章末までを採用。金色の抽出領域と上・右の画面端との最短距離を測る。'
                          '金色の面積の前コマ比の絶対変化は%で、[中央値、95パーセンタイル、最大値]の順。'
                          'gold_commonは全案で同じ時刻を比べる区間。')


def events(dark,opening):
    clearance = read(opening/'clearance.json')
    hit = read(BOARD/'contact.json')
    assert hit['first_frame']==94 and hit['open_gap_mm']>0 and hit['close_gap_mm']<0
    contact = {k:hit[k]for k in ('first_frame','first_contact','open_gap_mm','close_gap_mm','error_mm')}
    contact.update(G=2280+hit['first_frame'],seconds=(2279+hit['first_contact'])/30.)
    first = lambda threshold:min(f for f,x in dark if x>threshold)
    assert first(.001)>94 and first(.001)<=first(.004)
    shadow = {k:clearance[k]for k in ('samples','separation_mm','boot_nodes','guard_mm','interval')}
    shadow.update(first_entry=first(.001),first_over_01pct=first(.001),first_over_04pct=first(.004),
                  G_over_01pct=2280+first(.001),G_over_04pct=2280+first(.004),
                  note='接地までの離隔は実際の三角形の投影。進入時刻は原画の左382列のうちグレー24未満の'
                       '最大連結領域が画面の0.1%、0.4%を超える最初のコマ。')
    handles = read(BOARD/'handles.json')
    entry = read(NEXT/'entry.json')
    assert entry['rates']==handles['post']['rates'] and not any(entry['delta'].values())
    assert sha(BOARD/'plss.json')==sha(NEXT/'plss.json')
    handoff = continuity(BOARD)
    handoff.update(end_delta=read(BOARD/'rail.json')['end_delta'],next_delta=entry['delta'],
                   camera_unchanged_from=343.75,gear_matched=True)
    metrics = dict(contact=contact,shadow=shadow,handoff=handoff,first_shadow_over_04pct=first(.004))
    if opening!=BOARD:
        test = read(opening/'qc/review.json')
        assert not test['trial'] and test['slide']['used']==[6,87]
        assert test['slide']['separation_mm']==shadow['separation_mm']
        metrics['slide'] = test['slide']
    return metrics
