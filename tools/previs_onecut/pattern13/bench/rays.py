"""新05の一本の炎。実物・風防の平面反射・両凸透過の光路を撮影票と原画から照合。"""
import argparse
import json
import math
import re

import cv2 as cv
import numpy as np

from proof import HOME, check, inspect, save
from readability import projection
from review import spans, extremes
from sight import unit, bend


class Optics:
    def __init__(self,card,width):
        surface=card['surface']
        optic=np.array(card['lens'])
        camera=card['exposure']
        frame=np.array(camera['matrix'])
        check(camera['type']=='PERSP' and camera['shift']==[0.,0.],'シフトなしの透視投影')
        self.eye=frame[:3,3]
        self.camera=frame[:3,:3]
        self.screen=np.array([width*.5,width*.28125])
        self.scale=camera['focal']*width/camera['sensor']
        self.centre=optic[:3,3]
        self.axis=optic[:3,1]
        self.r=surface['curve']
        self.b=surface['polished']
        self.edge=surface['edge']
        self.h=math.sqrt(self.r**2-self.b**2)-surface['edge']*.5
        self.n=surface['ior']
        guard=card['reflector']
        self.mirror=np.array(guard['centre'])
        self.normal=np.array(guard['normal'])
        self.plane=np.array([guard['u'],guard['v']])
        self.rim=np.array([guard['width'],guard['height']])*.5
        self.source=np.array(card['source'])

    def project(self,point):
        q=(point-self.eye)@self.camera
        return self.screen+q[:2]*np.array([1.,-1.])*self.scale/-q[2]

    def reflect(self,vector):
        return vector-2.*(vector@self.normal)*self.normal

    def cross(self,pixel):
        """原画の一点から球面前後の主光線をたどる。散乱や色収差を除いた緑の主波長。"""
        x,y=(pixel-self.screen)/self.scale
        beam=unit(self.camera@np.array((x,-y,-1.)))
        point=self.eye
        outside=False
        for side,eta in ((1.,1./self.n),(-1.,self.n)):
            sphere=self.centre+self.axis*(side*self.h)
            delta=point-sphere
            q=delta@beam
            discr=q*q+self.r**2-delta@delta
            if discr<0.:
                return None
            t=-q-side*math.sqrt(discr)
            if t<=0.:
                return None
            point=point+t*beam
            normal=unit(point-sphere)*side
            if side*((point-self.centre)@self.axis)>-.5*self.edge:
                outside=True
            beam=bend(beam,normal,eta)
            if beam is None:
                return None
        return point,beam,outside

    def fold(self,point,beam):
        den=beam@self.normal
        if den>=-1.e-7:
            return None
        distance=((self.mirror-point)@self.normal)/den
        if distance<0.:
            return None
        impact=point+beam*distance
        uv=self.plane@(impact-self.mirror)
        if np.any(abs(uv)>self.rim):
            return None
        return impact,self.reflect(beam),uv

    def predict(self,source,mirror):
        """瞳から像面を探索。開口や反射板から外れる理想解には実際の経路がない。"""
        virtual=self.mirror+self.reflect(source-self.mirror) if mirror else source
        pixel=self.project(virtual)

        def gap(xy):
            ray=self.cross(xy)
            if ray is None:
                return None
            p,d,_=ray
            if d@self.axis<=1.e-6:
                return None
            distance=((virtual-p)@self.axis)/(d@self.axis)
            if distance<=0.:
                return None
            residual=p+distance*d-virtual
            return (residual@self.camera)[:2]

        for _ in range(14):
            delta=gap(pixel)
            if delta is None:
                return None
            if np.linalg.norm(delta)<1.e-7:
                break
            a,b=gap(pixel+np.array([.01,0.])),gap(pixel+np.array([.0,.01]))
            if a is None or b is None:
                return None
            J=np.column_stack((a-delta,b-delta))/.01
            if abs(np.linalg.det(J))<1.e-10:
                return None
            pixel-=np.linalg.solve(J,delta)
        ray=self.cross(pixel)
        if not ray or ray[2]:
            return None
        p,d,_=ray
        spot=self.fold(p,d)
        if mirror:
            if not spot:
                return None
            p,d,_=spot
        elif spot and np.linalg.norm(spot[0]-p)<np.linalg.norm(source-p):
            return None
        size=np.linalg.norm(np.cross(source-p,d))
        if (source-p)@d<=0. or size>1.e-6:
            return None
        return pixel

    def side_image(self,pixel):
        """レンズの外で小さく見える磨き板の像を、反射面を一度だけ通して検査する。"""
        x,y=(pixel-self.screen)/self.scale
        beam=unit(self.camera@np.array((x,-y,-1.)))
        spot=self.fold(self.eye,beam)
        if not spot:
            return None
        p,d,uv=spot
        if (self.source-p)@d<=0.:
            return None
        return dict(guard_mm=np.round(uv*1000.,3).tolist(),
                    margin_mm=round(float(np.min(self.rim-abs(uv))*1000.),4),
                    miss_mm=round(float(np.linalg.norm(np.cross(self.source-p,d))*1.e3),4))

    def measure(self,pixel):
        ray=self.cross(pixel)
        if not ray or ray[2]:
            return None
        p,d,_=ray
        out={}
        spot=self.fold(p,d)
        if spot:
            other,b,uv=spot
            out['guard_mm']=np.round(uv*1000.,3).tolist()
            out['margin_mm']=round(float(np.min(self.rim-abs(uv))*1000.),4)
            if (self.source-other)@b>0.:
                out['folded_mm']=round(float(np.linalg.norm(np.cross(self.source-other,b))*1.e3),4)
        if (self.source-p)@d>0.:
            out['direct_mm']=round(float(np.linalg.norm(np.cross(self.source-p,d))*1.e3),4)
        return out


def reading(folder,g):
    image,record=inspect(folder,g)
    h,w=image.shape[:2]
    card=record['camera']
    model=Optics(card,w)
    _,border,_=projection(card,w)
    mask=np.zeros((h,w),np.uint8)
    cv.fillConvexPoly(mask,np.rint(border).astype(np.int32),1)
    b,m,r=cv.split(image)
    warm=((r>222)&(m>132)&(b>46)&(r>1.07*b)).astype(np.uint8)
    count,_,boxes,spots=cv.connectedComponentsWithStats(warm*mask)
    components=[(spots[i]+.5,int(boxes[i,4])) for i in range(1,count) if boxes[i,4]>=7*w/640.]
    source=model.source
    src=model.project(source)
    direct=cv.pointPolygonTest(border,tuple(src),True)
    out=dict(source=np.round(src,2).tolist(),clearance_px=round(-float(direct),2))
    point=model.project(model.mirror+model.reflect(source-model.mirror))
    side=model.side_image(point)
    if (side and 0.<point[0]<w and 0.<point[1]<h and
            cv.pointPolygonTest(border,tuple(point),True)<0.):
        row=dict(px=np.round(point,3).tolist(),ray=side)
        small=((r>168)&(m>95)&(b>29)&(r>1.125*b)).astype(np.uint8)
        n,_,boxes,spots=cv.connectedComponentsWithStats(small*(1-mask))
        options=[(float(np.linalg.norm(p+.5-point)),i) for i,p in enumerate(spots[1:],1)
                 if boxes[i,4]>=7*w/640.]
        if options:
            delta,i=min(options)
            if delta<.032*w:
                px=spots[i]+.5
                row.update(distance=round(delta,3),area=int(boxes[i,4]),
                           spot=np.round(px,2).tolist(),observed=model.side_image(px))
        out['side']=row
    above=source+np.array([0.,0.,.001])
    for mirror,key in ((False,'through'),(True,'folded')):
        point=model.predict(source,mirror)
        if point is None:
            continue
        row=dict(px=np.round(point,3).tolist(),ray=model.measure(point))
        peak=model.predict(above,mirror)
        if peak is not None:
            row['scale']=round(float((peak-point)[1]/(model.project(above)-src)[1]),4)
        if components:
            distance,area,spot=min((float(np.linalg.norm(p-point)),a,p) for p,a in components)
            if distance<.043*w:
                row.update(distance=round(distance,3),area=area,
                           spot=np.round(spot,2).tolist(),observed=model.measure(spot))
        out[key]=row
    return out


def aperture(card):
    """置いた玉から32 mm奥の管口を見込む割合。光路の幾何だけを測り、指や影は別に見る。"""
    model=Optics(card,1280)
    axis=unit(np.asarray(card['barrel']['axis']))
    mouth=np.asarray(card['barrel']['mouth'])
    check(-axis@model.axis>.9999 and abs(np.linalg.norm(mouth-model.centre)-.032)<.0001,
          '玉が管口に載った時刻のみ指定')
    toward=unit(model.eye-model.centre)
    cosine=float(toward@axis)
    check(cosine>.0,'撮影機は対物の前にある')
    a,b=np.asarray(card['lens'])[:3,[0,2]].T
    tested,openings=0,0
    # レンズの前面にほぼ等面積で散らす。冷間研削された縁・全反射は集計しない。
    for ring in range(12):
        radius=model.b*math.sqrt((ring+.5)/12.)
        depth=math.sqrt(model.r**2-radius**2)-model.h
        for j in range(60):
            azimuth=math.tau*(j+.317*ring)/60.
            point=model.centre+depth*axis+radius*(math.cos(azimuth)*a+math.sin(azimuth)*b)
            ray=model.cross(model.project(point))
            if ray is None or ray[2]:
                continue
            base,out,_=ray
            tested+=1
            if out@axis>=-.00001:
                continue
            along=((mouth-base)@axis)/(out@axis)
            # 内径65 mmの内側を通るか。後方の穴や内壁での二次反射はここに含めない。
            if along>.0 and np.linalg.norm(base+out*along-mouth)<.0325:
                openings+=1
    check(tested,'球面を通る光線がない')
    return dict(incidence_deg=round(math.degrees(math.acos(np.clip(cosine,-1.,1.))),2),
                transmitted=tested,aperture=openings,ratio=round(openings/tested,4))


def test(folder):
    ids=sorted(int(p.stem) for p in (folder/'camera').glob('[0-9][0-9][0-9][0-9].json'))
    rows={g:reading(folder,g) for g in ids if 1721<=g<=1799}
    through=[g for g,r in rows.items() if 'through' in r]
    folded=[g for g,r in rows.items() if 'folded' in r]
    pairs=[g for g in folded if rows[g]['clearance_px']>0.]
    measured={g:(rows[g]['folded'].get('observed') or {}).get('folded_mm') for g in pairs}
    duo=[g for g in through if 'side' in rows[g]]
    trace={g:(rows[g]['through'].get('observed') or {}).get('direct_mm') for g in through}
    off={g:(rows[g]['side'].get('observed') or {}).get('miss_mm') for g in duo}
    seen=[g for g in duo if off[g] is not None and off[g]<6. and trace[g] is not None and trace[g]<6.]
    mouth={g:aperture(inspect(folder,g)[1]['camera']) for g in ids if 1985<=g<=1993}
    return dict(mouth=mouth,g=spans(rows),through=spans(through),side_and_through=spans(duo),
                seen_both=spans(seen),direct_mm=extremes(trace.items()),side_mm=extremes(off.items()),
                direct_scale=extremes((g,rows[g]['through'].get('scale')) for g in seen),
                folded=spans(folded),both=spans(pairs),
                within_flame=spans(g for g,v in measured.items() if v is not None and v<6.),
                offsets_mm=extremes(measured.items()),
                enlarged=extremes((g,rows[g]['folded'].get('scale')) for g in pairs),rows=rows)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('take',nargs='+')
    for name in cli.parse_args().take:
        check(bool(re.fullmatch('[a-zA-Z][a-zA-Z0-9_-]*',name)),'テイク名')
        folder=HOME/name
        data=test(folder)
        save(folder/'rays.json',data)
        print(name,json.dumps({k:v for k,v in data.items() if k!='rows'}))
