"""片側だけの場合はその側のみを作図する。合流後に両側を同一縦軸で再描画する。"""
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont
import numpy as np

from capture import ROOT


def series(data,point):
    rows = data['samples']
    t = np.asarray([r['relative_frame'] for r in rows])
    assert np.all(np.diff(t)>0) and np.max(np.diff(t))<=.25
    def field(name):
        return np.asarray([r[name] for r in rows])
    def derivative(a):
        return np.gradient(a,t/30,axis=0,edge_order=2)
    velocity = field('velocity_world_m_s')
    angular = field('angular_velocity_world_rad_s')
    arrows = [field('position_m'),velocity,derivative(velocity),angular,derivative(angular),
              np.column_stack((field('fov_x_rad'),field('fov_y_rad'))),
              np.column_stack((field('fov_x_rad_s'),field('fov_y_rad_s'))),derivative(field(point))]
    result = [np.column_stack((v,np.linalg.norm(v,axis=1))) if i not in (5,6) else v
              for i,v in enumerate(arrows)]
    assert all(np.isfinite(a).all() for a in result)
    return t,result


def chart(folder,point):
    data = json.loads((folder/'qa/transfer.json').read_text())
    t,result = series(data,point)
    end = int(data['terminal']['frame'])
    canvas = Image.new('RGB',(1370,1450),'#111922')
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('/System/Library/Fonts/SFNSMono.ttf',15)
    colors = ['#ff957e','#75d6b1','#8aaeff','#ffe292']
    labels = ['Position (m)','Velocity (m/s)','Acceleration (m/s²)','Angular velocity (rad/s)',
              'Angular acceleration (rad/s²)','FOV (rad)','FOV rate (rad/s)',point+' rate (px/s)']
    draw.text((24,12),f'OUTGOING ONLY     T = F{end}     exposure +/-0.25f     |     30 fps',font=font,fill='white')
    for i,name in enumerate(['X','Y','Z','norm']):
        draw.text((930+i*80,12),name,font=font,fill=colors[i])
    def x(v):
        return 76+(v+15)*80
    for i,matrix in enumerate(result):
        lo,hi = float(matrix.min()),float(matrix.max())
        span = max(hi-lo,1e-9)
        top = 50+172*i
        draw.text((22,top),f'{labels[i]}     min {lo:.7g}     max {hi:.7g}',font=font,fill='white')
        for f in range(-15,1):
            draw.rectangle((x(f-.25),top+23,x(f+.25),top+140),fill='#202f3d')
            draw.line((x(f),top+23,x(f),top+140),fill='#4d6477' if f else 'white')
            draw.text((x(f)-13,top+142),str(end+f),font=font,fill='#c4d3dd')
        for j,line in enumerate(matrix.T):
            color = colors[3] if j==2 and i==7 else colors[j]
            draw.line([(x(u),top+138-110*(v-lo)/span) for u,v in zip(t,line)],fill=color,width=2)
    canvas.save(folder/'qa/outgoing.png')
    (folder/'qa/outgoing.json').write_text(json.dumps(dict(relative_frames=t.tolist(),units=labels,
                 series=[a.tolist() for a in result]),allow_nan=False))


if __name__=='__main__':
    chart(ROOT/sys.argv[1]/sys.argv[2],sys.argv[3])
