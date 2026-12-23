"""月面の折り返しで、カメラの方向と復号された旗・金面の実移動の両方を計測。"""
import json
import sys
import subprocess
import numpy as np
from release import read
from edge_motion import match
from encode import command,OUT


def motion(folder):
    shots=read(folder/'camera.json')['rows']
    p=read(folder/'end_state.json')['moon']
    mode=read(folder/'settings.json')['mode']
    pts=np.asarray([r['position_m'] for r in shots[183:232]])
    v=np.diff(pts,axis=0)
    speed=np.linalg.norm(v,axis=-1)
    direction=v/speed[:,None]
    turn=np.degrees(np.arccos(np.sum(direction[1:]*direction[:-1],axis=1).clip(-1.,1.)))
    k=int(turn.argmax())
    result=dict(turn_max_deg=float(turn.max()),turn_frame=185+k,
                min_speed_m_s=float(speed.min())*30.,min_frame=185+int(speed.argmin()),
                angles=turn.tolist(),tracked=[],errors=[])
    if not (turn.max()<10. and speed.min()*30.>1.7):
        result['errors'].append('折り返しの方向と速度')
    if mode in ('preview','final'):
        frames=read(folder/'motion_metrics.json')
        w,h=frames['size']
        times=[r['source'] for r in frames['luma'] if r['source']>=205]
        n=len(frames['luma'])-len(times)
        raw=subprocess.check_output(command('-i',folder.with_suffix('.mp4'),'-vf',f"select='gte(n,{n})'",
                                     '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'))
        seq=np.frombuffer(raw,'u1').reshape(len(times),h,w)
        visor=np.array(p['bodies']['Gold visor'])@np.array([.167,0.,-.014,1.])
        mark=np.array(p['datum'])@np.array([.61,0.,1.739,1.])
        for j,n in enumerate(times[:-1]):
            row=shots[n-1]
            inv=np.linalg.inv(row['camera_world'])
            step=times[j+1]-n
            record=dict(pair=[n,n+step])
            for label,point,radius in [('visor',visor,15),('badge',mark,17)]:
                x,y,z,_=inv@point
                center=np.array([w,h])*.5+np.array([x,-y])*(-row['lens_mm']*w/(36.*z))
                r=round(radius*w/854.)
                x,y=map(round,center)
                start=match(seq[j+1],seq[j],x,y,r=r,window=7)
                if start is None:
                    result['errors'].append(label+' 追尾不能 '+str(n))
                    continue
                dx,dy,peak=start
                rev=match(seq[j],seq[j+1],x+round(dx),y+round(dy),r=r,window=7)
                norm=np.hypot(dx,dy)
                rate=norm*854./w*2./step
                record[label]=dict(window_xy=[x,y],delta_px=[dx,dy],correlation=peak,
                                   length_px=float(norm),equivalent_480p15=float(rate))
                if (rev is None or np.linalg.norm(np.add(rev[:2],start[:2]))>.68
                        or not .74<rate<4.3):
                    result['errors'].append(label+' 速度の不連続 '+str(n))
            result['tracked'].append(record)
    result['verdict']='FAIL' if result['errors'] else 'PASS'
    (folder/'turn.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
    return result


if __name__=='__main__':
    q=motion(OUT/sys.argv[1])
    print({k:v for k,v in q.items() if k not in ('angles','tracked')})
    if q['errors']:
        raise ValueError(q['errors'][:5])
