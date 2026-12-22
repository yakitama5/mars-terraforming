"""接写で旧面光源が前脚を横切る位置と、移設後の距離を調べる。"""
import ast
import json
import sys
import re
import subprocess
import numpy as np
from run import OUT
from encode import command


def dust(name,previous):
    # 同じ姿勢の原版と比較。蹴り土の投影範囲に入る輝度差を測る。遮蔽は画でも確認。
    camera=json.loads((OUT/name/'camera.json').read_text())['rows']
    hits={}
    with (OUT/(name+'.log')).open() as log:
        for line in log:
            if not line.startswith('KICK '):
                continue
            _,person,frame,rest=line.split(' ',3)
            point,heading=[np.array(ast.literal_eval(x)) for x in re.findall(r'\[[^\]]+\]',rest)]
            hits[int(person),float(frame)]=(point,heading)
    def tail(source):
        raw=subprocess.check_output(command('-i',OUT/(source+'.mp4'),'-vf',
            "trim=start_frame=339,setpts=PTS-STARTPTS",'-pix_fmt','gray','-f','rawvideo','-'))
        return np.frombuffer(raw,dtype='uint8').reshape(20,480,854).astype('f')
    delta=tail(name)-tail(previous)
    values=[]
    for row,f in enumerate(range(679,718,2)):
        pose=camera[f-1]
        view=np.linalg.inv(pose['camera_world'])
        for j in range(1,4):
            stamp=min((s for k,s in hits if k==j and s<f),key=lambda s:abs(f-6-s))
            origin,heading=hits[j,stamp]
            p=origin-heading*(.09+.91*(f-stamp)/30)+np.array([0.,0.,.32])
            x,y,z=view[:3,:3]@p+view[:3,3]
            zoom=854*pose['lens_mm']/pose['sensor_mm']/-z
            u,v=round(427+zoom*x),round(240-zoom*y)
            radius=round(.39*zoom)
            area=delta[row,max(v-radius,0):v+radius,max(u-radius,0):u+radius]
            if not area.size:
                raise ValueError((j,stamp,u,v))
            values.append(dict(frame=f,person=j,support=stamp,center=[u,v],radius=radius,
                mean=float(np.mean(area)),p90=float(np.percentile(area,90)),pixels_over_12=int((area>12).sum())))
    (OUT/name/'dust_projection.json').write_text(json.dumps(dict(reference=previous,rows=values),indent=2))
    for i in range(1,4):
        print(i,'median p90',np.median([r['p90'] for r in values if r['person']==i]))


def check(name):
    folder=OUT/name
    with (OUT/(name+'.log')).open() as file:
        found=[line.strip().split('HOOF_LIGHT ',1)[1] for line in file if line.startswith('HOOF_LIGHT ')]
    notes=ast.literal_eval(found[-1])
    data=json.loads((folder/'camera.json').read_text())['rows']
    frames=[r for r in data if notes['keys'][0][0]-.25<=r['frame']<=notes['keys'][-1][0]+.25]
    report=dict(keys=notes['keys'],marker='tripo::0_Right_Limb_2')
    for stage,width in [('old',.74),('new',1.68)]:
        lamp=np.array(notes[stage])
        normal=-lamp[:3,2]
        origin=lamp[:3,3]
        corners=origin+width*.5*(np.array([[-1,-1],[-1,1],[1,1],[1,-1]])@lamp[:3,:2].T)
        poses=[]
        for r in frames:
            eye=np.linalg.inv(r['camera_world'])
            position=corners@eye[:3,:3].T+eye[:3,3]
            uv=.5+position[:,:2]/position[:,2:]*np.array([-1,16/9])*r['lens_mm']/r['sensor_mm']
            leg=np.array(r['animal'][report['marker']])
            poses.append(dict(frame=r['frame'],ankle_m=float((leg-origin)@normal),
                center_distance_m=float(np.linalg.norm(leg-origin)),quad_uv=uv.tolist()))
        report[stage]=dict(poses=poses,closest_m=min(r['center_distance_m'] for r in poses),
            crosses=[(a['frame'],b['frame']) for a,b in zip(poses,poses[1:]) if a['ankle_m']*b['ankle_m']<0])
    (folder/'foot_light.json').write_text(json.dumps(report,indent=2))
    print(report['keys'])
    for stage in ('old','new'):
        r=report[stage]
        print(stage,r['closest_m'],r['crosses'])


if __name__=='__main__':
    check(sys.argv[1])
    if len(sys.argv)>2:
        dust(*sys.argv[1:])
