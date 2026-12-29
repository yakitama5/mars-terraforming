"""原画の署名、初接触、影の進入、金刺繍と7章の引継ぎを同じ時間軸で測る。"""
from pathlib import Path
import json
import hashlib
import sys
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT/'assets/v6_retake_assets/scene06/suit54B'
NEXT = ROOT/'assets/v6_retake_assets/scene07/suit54B'
ASSETS = ROOT/'assets/v7_retake_assets/lunar'
FLAG = 'tripo_node_01a28cb8'
CREW = 'tripo_node_01a28cb2'
S = 14.5


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as src:
        return hashlib.file_digest(src,'sha256').hexdigest()


def rgb(path):
    image = cv2.imread(str(path),cv2.IMREAD_COLOR)
    assert image is not None and image.shape==(720,1280,3), path
    return cv2.cvtColor(image,cv2.COLOR_BGR2RGB)


def film(t):
    blank = np.ones((720,1280,4),'f')
    blank[:,:,:3] = t
    return hashlib.sha256(blank).hexdigest()


def view(path):
    rec = read(path.with_suffix('.json'))
    assert rec['sha256']==sha(path)
    return rgb(path),rec


def stamp(im,text,x,y):
    cv2.putText(im,text,(x,y),cv2.FONT_HERSHEY_SIMPLEX,.53,(0,0,0),3,cv2.LINE_AA)
    cv2.putText(im,text,(x,y),cv2.FONT_HERSHEY_SIMPLEX,.53,(244,222,156),1,cv2.LINE_AA)


def sheet(folder,dest,indices,title,width=512):
    rows = []
    for i in indices:
        pair = []
        for location,label in ((OLD,'V6'),(folder,'V7')):
            img = cv2.imread(str(location/'frames'/f'{i:04}.png'))
            pic = cv2.resize(img,(width,width*9//16),interpolation=cv2.INTER_AREA)
            stamp(pic,f'{label}  F{i:03}',12,24)
            pair.append(pic)
        rows.append(np.hstack(pair))
    assert cv2.imwrite(str(dest/(title+'.jpg')),np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,94])


def strip(folder,dest,indices,title,width=320,columns=4):
    tiles = []
    for i in indices:
        img = cv2.imread(str(folder/'frames'/f'{i:04}.png'))
        pic = cv2.resize(img,(width,width*9//16),interpolation=cv2.INTER_AREA)
        stamp(pic,f'F{i:03}',9,23)
        tiles.append(pic)
    while len(tiles)%columns:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i+columns]) for i in range(0,len(tiles),columns)]
    assert cv2.imwrite(str(dest/(title+'.jpg')),np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,94])


def cast(im):
    """F1〜F120 の左端で、低輝度の連結領域が占める割合。旗竿自身の影は中央。"""
    y = cv2.cvtColor(im[:,:382],cv2.COLOR_RGB2GRAY)
    n,labels,boxes,centres = cv2.connectedComponentsWithStats((y<24).astype('uint8'))
    al = boxes[1:,cv2.CC_STAT_AREA]
    return float(al.max(initial=0)/(720*1280))


def tip(rec, point):
    cam = rec['camera']
    m = np.linalg.inv(np.array(cam['camera_world'])) @ rec['body']['geometry'][FLAG]['world']
    xyz = m[:3,:3]@point + m[:3,3]
    return (np.array([640.,360.])-xyz[:2]*[1.,-1.]/xyz[2]*cam['lens_mm']*1280/36).tolist()


def local_grain(im):
    y = cv2.cvtColor(im,cv2.COLOR_RGB2GRAY).astype('f')
    band = y - cv2.GaussianBlur(y,(0,0),1.72)
    return [float(band[lo:hi,72:330].std()) for lo,hi in ((344,585),(535,688))]


def gold(im,rec):
    """旗の基準面をカメラへ投影。検査用にのみ星と環を同じ尺度の格子で読む。"""
    cam = rec['camera']
    pov = np.linalg.inv(np.asarray(cam['camera_world']))
    m = np.array(rec['body']['geometry'][FLAG]['world'])
    t = pov@m
    x,z = np.meshgrid(np.linspace(.355,.947,192),np.linspace(1.728,2.218,159))
    xyz = t[:3,3] + x[:,:,None]*t[:3,0] + z[:,:,None]*t[:3,2]
    coords = np.array([640.,360.]) - xyz[:,:,:2]*[1.,-1.]/xyz[:,:,2:3]*cam['lens_mm']*1280/36
    patch = cv2.remap(im,(coords-.5).astype('f'),None,interpolation=cv2.INTER_LINEAR)
    r,g,b = patch.transpose(2,0,1).astype('f')
    region = (r>1.42*b)&(g>1.13*b)&(r>110.)&(r<1.55*np.maximum(1,g))
    assert region.sum()>1500, (rec['frame'],int(region.sum()))
    cursor = coords[region]
    return dict(area=int(region.sum()),centre=[float(1000*x[region].mean()),float(1000*z[region].mean())],
                right=float(1280.-cursor[:,0].max()),top=float(cursor[:,1].min()))


def boundaries(folder):
    contacts = read(folder/'contact.json')
    assert contacts['first_frame']==94 and abs(contacts['first_contact']-94.)<1e-5
    assert contacts['open_gap_mm']>0 and contacts['close_gap_mm']<0
    rail = read(folder/'rail.json')
    assert not any(rail['end_delta'].values()) and rail['width_m']<.11
    rows = np.asarray(rail['samples'])
    t,x,y,z,yaw,pitch,lens,focus,fstop = rows.T
    hold = (t>=.75)&(t<=94.25)
    assert not np.any(np.ptp(rows[hold,1:7],axis=0))
    distance = np.linalg.norm(rows[:,1:4],axis=1)
    width = distance*36./lens
    dolly = (t>=96.25)&(t<=133.)
    assert np.min(np.diff(width[dolly]))>0.
    speed = np.linalg.norm(np.diff(rows[:,1:4],axis=0),axis=1)*(8*30)
    late = (t[:-1]>135.)&(t[:-1]<360.)
    assert speed[late].min()>.03
    handles = read(folder/'handles.json')
    next_entry = read(NEXT/'entry.json')
    assert not any(next_entry['delta'].values())
    assert handles['post']['rates']==next_entry['rates']
    assert sha(folder/'plss.json')==sha(NEXT/'plss.json')
    assert sha(folder/'track.json')==sha(OLD/'track.json')
    clearance = read(folder/'clearance.json')
    assert clearance['boot_nodes']==0 and clearance['samples']==282 and clearance['separation_mm']>0.
    details = read(folder/'details.json')
    for mode in details['emblem']['modes']:
        assert mode['after_mm']<.001
    gloves = read(folder/'gloves.json')
    for info in gloves['summary'].values():
        assert info['overlap_max']==0 and 0.<info['min_mm']<=info['max_mm']<.5
    assert len(gloves['frames'])==271
    return dict(grip=gloves['summary'],first_contact=contacts['first_contact'],first_width_mm=rail['width_m']*1000,
                gap_mm=[contacts['open_gap_mm'],contacts['close_gap_mm']],
                position_samples=int(hold.sum()),projection_max_shift=float(np.max(np.ptp(rows[hold,1:7],axis=0))),
                focus_travel_mm=1000.*float(np.ptp(focus[hold])),
                width_at_133_m=float(width[t==133][0]),zoom_begin=float(t[np.argmax(width>width[0]+.00001)]),
                max_speed_mps=float(speed.max()),orbit_min_speed_mps=float(speed[late].min()),
                handoff_rates=rail['end_delta'],details=details,shadow={k:v for k,v in clearance.items() if k!='gaps_mm'})


def handoff(folder,dest):
    """引き継ぎの8コマは原寸の着用者と金面も残す。"""
    pairs = [(folder,n) for n in range(357,361)]+[(NEXT,n) for n in range(1,5)]
    full,detail = [],[]
    for loc,n in pairs:
        im = cv2.imread(str(loc/'frames'/f'{n:04}.png'))
        tile = cv2.resize(im,(400,225),interpolation=cv2.INTER_AREA)
        stamp(tile,('S6' if loc==folder else 'S7')+f' F{n:03}',9,24)
        full.append(tile)
        detail.append(im[96:430,414:814].copy())
    result = np.vstack([np.hstack(a[i:i+4]) for i in (0,4) for a in (full,detail)])
    assert cv2.imwrite(str(dest/'handoff.jpg'),result,[cv2.IMWRITE_JPEG_QUALITY,96])


def continuity(folder):
    paths = [loc/'frames'/f'{n:04}.png' for loc,n in ((folder,359),(folder,360),(NEXT,1),(NEXT,2))]
    shots = [view(path) for path in paths]
    def delta(a,b):
        return float(cv2.absdiff(a,b).mean())
    joins = [delta(a[0],b[0]) for a,b in zip(shots,shots[1:])]
    assert joins[1] < 1.3*max(joins[0],joins[2]), joins
    prior,old = view(OLD/'frames/0360.png')
    final,rec = shots[1]
    assert all(old['camera'][k]==v for k,v in rec['camera'].items() if k!='global_time_s')
    for k in (FLAG,CREW,'Gold visor'):
        assert old['body']['geometry'][k]==rec['body']['geometry'][k]
    residual = delta(prior,final)
    assert residual<.5, residual
    return dict(raw_mae=joins,terminal_v6_mae=residual)


def summary(data):
    centres = np.array([row['centre'] for row in data])
    area = np.array([row['area'] for row in data])
    return dict(minimum_image_margin_px=float(min(min(row['right'],row['top']) for row in data)),
                centroid_step_mm=np.percentile(np.linalg.norm(np.diff(centres,axis=0),axis=1),[50,95,100]).tolist(),
                area_percent_step=np.percentile(100.*np.abs(np.diff(area))/area[:-1],[50,95,100]).tolist())


def airborne(config):
    # 遠くに残したV6の靴型補修と弾道が重ならないことも確認する。
    source, = [ROOT/key for key in config['inputs'] if key.endswith('/flights10/paths.npz')]
    record = read(source.with_name('evidence.json'))
    floor = read(source.parent.parent/'bed10/geometry.json')
    sight = read(source.parent.parent/'bed10/sightlines.json')
    centres = np.asarray(sight['tangent'][8]['centres_m']).mean(0)[:2]
    assert record['ground']==floor['terrain'] and record['paths']==sha(source)
    assert record['gravity']==1.62 and record['first_frame']>94.
    for label in ('first_flight','bounce'):
        assert record[label]['below']==0 and record[label]['residual_mm']<.00001
    with np.load(source) as path:
        positions = np.stack([path[key][:,:2] for key in ('p','q','rest')])
        low,high = positions.min(0),positions.max(0)
        cross = ((low<centres+.32)&(high>centres-.32)).all(axis=1)
        assert not np.any(cross)
        early = ~path['phase']
        assert early.sum()==record['first_count']
        maximum = np.max(1e3*path['size'][early])
        times = np.percentile(path['first'][early],[5,50,95]).tolist()
    return dict(ground=floor,flights=record,max_early_mm=float(maximum),
                early_flight_s=times,far_stamp_intersections=int(cross.sum()))


def controls(folder,dest):
    if not (folder/'nodust').is_dir():
        return None
    report = {}
    tiles = []
    for label in ('tips','rear','nodust'):
        if label=='nodust' and len(tiles)%2:
            tiles.append(np.zeros_like(tiles[0]))
        images = sorted((folder/label).glob('*.png'))
        assert images
        for image in images:
            current,rec = view(image)
            assert rec['variant']==label
            assert rec['identity']==sha(folder/'camera.json')
            assert rec['linear']['npz']==sha(image.with_suffix('.npz'))
            if label=='nodust':
                rendered,anchor = view(folder/'frames'/image.name)
                assert rec['camera']==anchor['camera']
                assert rec['optics']==anchor['optics']
                assert rec['body']['geometry']==anchor['body']['geometry']
                # 同じシャッター、粒状、レンズで砂のみ消す。差には粒の直射影・反射も含む。
                change = cv2.absdiff(rendered,current).astype('f').mean(2)
                window = change[28:657,600:1125]
                report[image.stem] = dict(mae=float(window.mean()),
                    over12_fraction=float(np.mean(window>12.)),
                    over30_pixels=int(np.count_nonzero(window>30.)))
                assert np.mean(window>12.)>.001
                targets = [('nodust',current),('frames',rendered)]
            else:
                targets = [(label,current)]
            for name,img in targets:
                tile = cv2.resize(cv2.cvtColor(img,cv2.COLOR_RGB2BGR),(480,270),interpolation=cv2.INTER_AREA)
                stamp(tile,f'{name}  F{image.stem}',12,25)
                tiles.append(tile)
    if len(tiles)%2:
        tiles.append(np.zeros_like(tiles[0]))
    assert cv2.imwrite(str(dest/'control.jpg'),np.vstack(
        [np.hstack(tiles[j:j+2]) for j in range(0,len(tiles),2)]),[cv2.IMWRITE_JPEG_QUALITY,96])
    return report


def quality(take,sample=False):
    if not take.isidentifier():
        raise ValueError(take)
    folder = ASSETS/'scene06'/take
    dest = folder/'qc'
    dest.mkdir(exist_ok=True)
    config = read(folder/'camera.json')
    identity = sha(folder/'camera.json')
    assert config['fps']==30 and config['resolution']==[1280,720,100]
    assert config['shutter']==[True,.5,'CENTER'] and config['samples']==36
    assert config['device']=='GPU' and config['oidn_gpu']
    for record in ('inputs','sources'):
        for path,digest in config[record].items():
            assert sha(ROOT/path)==digest, path
    motion = boundaries(folder)
    survey = [int(p.stem) for p in sorted((folder/'frames').glob('*.json'))]
    if not sample:
        assert survey==list(range(1,361))
        assert {p.stem for p in (folder/'frames').glob('*.png')}=={f'{f:04}' for f in survey}
    report = dict(take=take,test=sample,frames=len(survey),camera_sha256=identity,motion=motion)
    f,t = film(0.),film(1.)
    digests = set()
    streak = []
    rows = []
    pins = []
    old_edge,new_edge = [],[]
    tip_xyz = np.array(read(folder/'contact.json')['support'][1:4])
    tip_track = []
    fixed = read(folder/'rail.json')['initial']
    previous = None
    for j in survey:
        name = f'{j:04}.png'
        path = folder/'frames'/name
        im,rec = view(path)
        assert rec['linear']['npz']==sha(path.with_suffix('.npz'))
        assert rec['identity']==identity and rec['samples']==36
        assert rec['frame']==j and rec['G']==2280+j and rec['variant']=='main'
        assert rec['sha256'] not in digests
        digests.add(rec['sha256'])
        opt = rec['optics']
        assert opt['F']==f and opt['T']==t and not opt['identity']
        cam = rec['camera']
        assert cam['fps']==30 and cam['shutter_position']=='CENTER' and cam['shutter_frames']==.5
        assert abs(cam['global_time_s']-((2280+j-1)/30.))<1e-5
        if j<=94:
            assert all(cam[k]==fixed[k] for k in ('camera_world','lens_mm','projection'))
            assert rec['body']['press']==0.
        if j<94:
            assert not any(sum(a) for a in rec['body']['dust']['count'])
        if 96<=j<=109:
            assert sum(a[0] for a in rec['body']['dust']['count'])>0
        if j>=179:
            assert rec['body']['dust']['idle']
        if 87<=j<=96:
            tip_track.append([j,*tip(rec,tip_xyz)])
        if j<=120:
            streak.append((j,cast(im)))
        if j in (18,47,62,82,90):
            old_img,_ = view(OLD/'frames'/name)
            pins.append((j,local_grain(old_img),local_grain(im)))
        old = read((OLD/'frames'/name).with_suffix('.json'))
        if 136<=j<=344:
            old_edge.append(gold(rgb(OLD/'frames'/name),old))
            new_edge.append(gold(im,rec))
        geom = rec['body']['geometry']
        prior = old['body']['geometry']
        if j<=63 or j>=94:
            assert geom[CREW]==prior[CREW],j
        if j>=298:
            assert geom[FLAG]==prior[FLAG],j
        if j>=344:
            assert all(cam[k]==old['camera'][k] for k in cam if k!='global_time_s')
        if previous is None:
            diff = None
        else:
            diff = float(cv2.absdiff(im,previous).mean())
            assert diff>0
        rows.append(dict(F=j,G=rec['G'],mae=diff,sha256=rec['sha256'],seconds=round(rec['seconds'],4),
                         linear=rec['linear']['npz'],state_sha256=sha(path.with_suffix('.json')),
                         dust=rec['body']['dust']['count'],pressure=rec['body']['press']))
        previous = im
    report['duration_render_s'] = round(sum(row['seconds'] for row in rows),2)
    report['grain_v6_v7'] = pins
    report['left_component'] = streak
    report['tip_px'] = tip_track
    report['unique_png'] = len(digests)
    report['controls'] = controls(folder,dest)
    if sample and 359 in survey and 360 in survey:
        report['join'] = continuity(folder)
    report['airborne'] = airborne(config)
    if len(old_edge)>1:
        report['gold_v6_v7'] = [summary(old_edge),summary(new_edge)]
        if not sample:
            assert report['gold_v6_v7'][1]['minimum_image_margin_px']>18
    if sample:
        strip(folder,dest,survey,'sample')
    else:
        assert max(a for j,a in streak if j<=94)<.001
        enter = min(j for j,a in streak if a>.004)
        assert 94<enter<111
        first = min(j for j,x,y in tip_track if 0<=y<720)
        assert first<=91 and np.min(np.diff(np.array(tip_track)[:,2]))>0
        report['tip_first_in_view'] = first
        report['first_shadow_over_04pct'] = enter
        report['join'] = continuity(folder)
        handoff(folder,dest)
        report['largest_mae'] = sorted([(row['F'],row['mae']) for row in rows[1:]],
                                       key=lambda v:v[1],reverse=True)[:8]
        sheet(folder,dest,[1,18,62,91,94,97],'entry')
        sheet(folder,dest,[98,101,105,112,118,135],'pull')
        sheet(folder,dest,[153,191,213,225,272,344,360],'orbit')
        strip(folder,dest,range(89,113),'contact')
        strip(folder,dest,range(112,143,2),'reveal')
        strip(folder,dest,range(143,360,7),'arc')
        strip(folder,dest,range(195,243,2),'comm')
        (dest/'gold.json').write_text(json.dumps(dict(frames=[136,344],v6=old_edge,v7=new_edge)))
    (dest/'frames.json').write_text(json.dumps(rows))
    (dest/'qc.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print('VERIFIED',len(survey),'total',report['duration_render_s'],'shadow',motion['shadow']['separation_mm'],
          'terminal', report.get('join'), 'gold', report.get('gold_v6_v7'))


if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('take')
    parser.add_argument('--sample',action='store_true')
    args = parser.parse_args()
    quality(args.take,args.sample)
