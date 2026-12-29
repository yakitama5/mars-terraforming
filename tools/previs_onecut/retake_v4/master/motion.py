"""実ハンドルと評価済み原画カメラを照合。T前後を共通軸で図示する。"""
import math
import sys
import numpy as np
from PIL import Image, ImageDraw
from assemble import ROOT, A, SRC, COUNTS, take, read, save, sha, trial
from evidence import BG, ACCENT, font, zero
sys.path.insert(0,str(SRC))
from camera_c1 import world_spin, slope

COLORS = ['#ff9676','#50dfc4','#74afff','#fff1ad']
LINE = '#38414e'
POSITION = 'position_m'
V = 'velocity_world_m_s'
W = 'angular_velocity_world_rad_s'
Q = 'rotation_quaternion_wxyz'


def delta(a,b):
    x,y = np.array(a[Q]),np.array(b[Q])
    dot = x@y
    p = x[0]*y[1:]-y[0]*x[1:]-np.cross(y[1:],x[1:])
    if dot<0:
        dot,p = -dot,-p
    norm = np.linalg.norm(p)
    angle = 2*math.atan2(norm,dot)
    d = {V:np.subtract(b[POSITION],a[POSITION]),W:p*angle/max(norm,1e-30)}
    for k in ['lens_mm','fov_x_rad','fov_y_rad','focus_m','fstop','exposure_ev']:
        d[k+'_s'] = b[k]-a[k]
    return d


def c1(i,h,from_next,rows):
    handles = h['handles']
    channels = handles['post']['channels'] if 'post'in handles else handles
    origin = rows[0]
    cam = read(zero(i).with_suffix('.json'))
    if i==5:
        cam = read(A/'scene06/atmosphere01/front/0000.json')['state']
    if i==6:
        cam = cam['after']
    keys = [POSITION,Q,'camera_world','projection','lens_mm','fov_x_rad','fov_y_rad',
            'focus_m','fstop','exposure_ev','shift','sensor_mm','sensor_height_mm','pixel_aspect']
    assert all(origin[k]==cam['camera'][k]for k in keys)
    rates = {}
    for k,x in channels.items():
        a,b,c = x['keys'][1:4]
        assert a['interpolation']==b['interpolation']=='BEZIER'
        l = slope(b['left'],b['co'],30)
        r = slope(b['co'],b['right'],30)
        assert l==x['left']==r==x['right']
        rates[k] = l
    q = np.array([channels[f'rotation_quaternion[{j}]']['keys'][2]['co'][1]for j in range(4)])
    dq = np.array([rates[f'rotation_quaternion[{j}]']for j in range(4)])
    mm = rates['lens[0]']
    lens = channels['lens[0]']['keys'][2]['co'][1]
    def optic(sensor):
        return -sensor*mm/(lens**2+.25*sensor**2)
    tangent = {V:[rates[f'location[{j}]']for j in range(3)],W:world_spin(q,dq).tolist(),
               'lens_mm_s':mm,'focus_m_s':rates['dof.focus_distance[0]'],
               'fstop_s':rates['dof.aperture_fstop[0]'],'exposure_ev_s':0.,
               'fov_x_rad_s':optic(origin['sensor_mm']),'fov_y_rad_s':optic(origin['sensor_height_mm'])}
    assert tangent==h['actual']==h['actual_one_sided']['left']==h['actual_one_sided']['right']
    assert from_next==tangent,(i,from_next,tangent)
    errors = {}
    for dt in [.25,.125]:
        for sign,name in [(-1,'left'),(1,'right')]:
            key = f'{name}_{dt}'
            a,b = [delta(origin,rows[dt*sign*k]) for k in (1,2)]
            values = {k:np.asarray(60*sign/dt*a[k]-15*sign/dt*b[k]).tolist() for k in a}
            assert all(np.allclose(v,h['one_sided'][key][k],rtol=0,atol=1e-12)for k,v in values.items())
            errors[key] = {k:float(np.linalg.norm(np.subtract(v,tangent[k])))for k,v in values.items()}
    return dict(tangent=tangent,delta=h['actual_delta'],one_sided=h['one_sided'],residuals=errors,
                same_time={k:origin[k] for k in keys},handle_rates=rates,
                origin=h['stage_origin'],scale=h.get('stage_scale',1.),scale_rate=h.get('stage_scale_per_s',0.))


def norm(values):
    return np.linalg.norm(values,axis=1)


def grad(x):
    return np.gradient(x,axis=0,edge_order=2)*240


def charts(out,heading,b,series):
    height = 214
    canvas = Image.new('RGB',(1560,117+height*8),BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((32,20),heading,font=font(28),fill='white')
    draw.text((32,66),f'T = G{b}    |    30 fps    |    網掛けは中央露光 ±0.25 コマ    |    標本間隔 0.125 コマ',font=font(19),fill=ACCENT)
    panels = [('p','位置  m','XYZ'),('v','移動速度  m/s','XYZ|'),('a','加速度  m/s²','XYZ|'),
              ('w','角速度  rad/s','XYZ|'),('alpha','角加速度  rad/s²','XYZ|'),
              ('field','水平・垂直画角  °','HV'),('rate','画角変化率  °/s','HV'),('screen','画面上の速度  px/s','XY|')]
    for j,(k,label,names) in enumerate(panels):
        y = 116+height*j
        draw.text((32,y),label,font=font(19),fill='white')
        for m,tag in enumerate(names):
            draw.text((514+118*m,y),'大きさ' if tag=='|' else tag,font=font(18),fill=COLORS[m])
        data = []
        xmap = lambda t: 166+(t+15)*45
        for group in series:
            values = group[k]
            if '|' in names:
                values = np.column_stack((values,norm(values)))
            assert np.all(np.isfinite(values))
            data.append((group['t'],values))
        lo = min(float(v.min())for _,v in data)
        hi = max(float(v.max())for _,v in data)
        if hi==lo:
            hi,lo = hi+1,lo-1
        ymap = lambda v:y+169-(v-lo)*126/(hi-lo)
        for t in range(-15,16):
            x = xmap(t)
            draw.rectangle((x-11,y+37,x+11,y+175),fill='#1e2934')
            if t%5==0:
                draw.text((x,y+187),f'G{b+t}',anchor='mt',font=font(15),fill=ACCENT if t==0 else '#c0c8d4')
                draw.line((x,y+37,x,y+175),fill=ACCENT if t==0 else LINE,width=2)
        for v in (hi,(lo+hi)/2,lo):
            draw.text((144,ymap(v)),f'{v:.6g}',anchor='rm',font=font(15),fill='#c0c8d4')
            draw.line((155,ymap(v),1530,ymap(v)),fill=LINE)
        for ts,values in data:
            for m,col in enumerate(values.T):
                draw.line([(xmap(t),ymap(v))for t,v in zip(ts,col,strict=True)],fill=COLORS[m],width=3)
    canvas.save(out)


def assemble(i):
    folder = take(i+1)/'qa'
    handoff = take(i)/'handoff.json'
    h = read(handoff)
    rows = {r['relative_frame']:r for r in h['samples']}
    links = [handoff]
    def qa(key):
        p = folder/(key+'.json')
        links.append(p)
        return read(p)
    if i==1:
        data = qa('edge')
        parts = []
        for key in ('outgoing','incoming'):
            x = {k:np.array(v) for k,v in data[key].items()}
            mask = ((x['t']<=0)&(x['t']>=-15) if key=='outgoing' else (x['t']>=0)&(x['t']<=15))
            assert np.sum(mask)==121
            x['rate'] = x['field_rate']
            x['w'],x['alpha'] = np.radians(x['w']),np.radians(x['alpha'])
            parts.append({k:v[mask]for k,v in x.items()})
        return parts,dict(exception='match_cut'),links,'火星'
    t = np.arange(-120,121)/8
    if i==2:
        info = qa('continuity')
        assert info['observed_pair_C1'] and not any(info['recorded_pair_delta'].values())
        target = info['subjects']['mammoth']
        assert info['incoming']['left']==info['incoming']['right']
        actual = info['incoming']['right']
        label = 'マンモスの頭'
    elif i==3:
        info = qa('continuity')['entry']
        target = [p['moon']for p in info['targets']]
        assert info['shift_matches'] and info['actual_rates']['left']==info['actual_rates']['right']
        actual = info['actual_rates']['right']
        label = '月'
    elif i in (4,5):
        info = qa('boundaries')['entry']
        target = info['screen' if i==4 else 'projected']
        actual = info['derivatives' if i==4 else 'rates']['tangent']
        label = '発射台の基準点' if i==4 else '煙幕の基準点'
    else:
        info = qa('67')
        target = [r['center_px'] for r in info['same']]
        assert info['curves']['rates']['left']==info['curves']['rates']['right']
        actual = info['curves']['rates']['right']
        label = '金面の重心'
    check = c1(i,h,actual,rows)
    def col(k):
        return np.array([rows[f][k]for f in t])
    def deriv(k):
        return grad(np.array([rows[f][k]for f in np.arange(-121,122)/8]))[1:-1]
    v,w = col(V),col(W)
    assert len(target)==241 and np.min(norm(v))>0 and np.min((v[1:]*v[:-1]).sum(axis=1))>0
    group = dict(t=t,p=col(POSITION),q=col(Q),v=v,w=w,a=deriv(V),alpha=deriv(W),
        field=np.degrees(np.column_stack((col('fov_x_rad'),col('fov_y_rad')))),
        rate=np.degrees(np.column_stack((col('fov_x_rad_s'),col('fov_y_rad_s')))),
        focus=col('focus_m'),exposure=col('exposure_ev'),target=np.array(target),screen=grad(target))
    return [group],check,links,label


def main(out):
    for i in range(1,7):
        b = sum(COUNTS[:i])
        folder = out/f'{i}{i+1}'
        folder.mkdir(exist_ok=True)
        parts,check,links,label = assemble(i)
        summary = []
        for x in parts:
            assert np.all(np.diff(x['t'])==.125)
            metrics = {}
            for key in ('v','w','a','alpha','screen'):
                val = norm(x[key])
                metrics[key]=dict(low=val.min(),low_f=x['t'][val.argmin()],high=val.max(),high_f=x['t'][val.argmax()])
            summary.append(metrics)
        heading = f'S0{i}  /  S0{i+1}      {label}'+('   (マッチカット・前後独立)'if i==1 else '')
        charts(folder/'motion.png',heading,b,parts)
        save(folder/'motion.json',dict(G=b,subject=label,inputs={str(p.relative_to(A)):sha(p) for p in links},
             checks=check,summary=summary,series=[{k:v.tolist()for k,v in x.items()}for x in parts]))
        print(i,summary[0]['v'],summary[0]['a'],flush=True)
    path = A/'scene06/optics720/fixed.json'
    m = read(path)['720']
    assert m['max_mm']==m['max_px']==0 and len(m['probes'])==9 and m['count']==885
    assert np.array_equal(m['measures'],np.column_stack((np.arange(-130,755)/8,np.zeros((885,2)))))
    canvas = Image.new('RGB',(1560,520),BG)
    d = ImageDraw.Draw(canvas)
    d.text((32,25),'S05 / S06    月面カメラ    |    885 時刻    |    地表の固定点 9 か所',font=font(26),fill='white')
    for j,label in enumerate(('カメラ変位   0.000 mm','地表の投影差   0 px')):
        y = 155+j*178
        d.text((32,y-62),label,font=font(21),fill='#bcccdc')
        for f in (-16.25,0,15,30,45,60,75,94.25):
            x = 115+(f+16.25)*12
            d.line((x,y-30,x,y+30),fill=ACCENT if f in (0,94.25)else LINE,width=2)
            d.text((x,y+43),f'F{f:g}',font=font(17),fill=ACCENT,anchor='mt')
        d.line((115,y,1441,y),fill=COLORS[1],width=4)
    d.text((32,466),'F0 = G2315     |     初接地 F94 = G2409     |     露光終了 F94.25',font=font(20),fill='white')
    canvas.save(out/'56/fixed.png')
    save(out/'56/fixed.json',dict(source=sha(path),**m))


if __name__=='__main__':
    main(trial())
