"""降下、打撃前後の三脚固定、手持ちでの追走、上空への引き。"""
from runners import *
from throw import action

# f、世界XY、高さ、Dから右への方位角、仰角、焦点距離、合焦、絞り。
PATH=np.array([
 (341,-1.21,-1.464,5.87,24,8,24.34,6.45,6.55),
 (360,-.696,-.89,2.48,11,-2,25.83,2.79,6.1),
 (374,-.43,-.77,1.33,4,-5.5,26.5,1.98,5.7),
 (393,-.285,-.696,.937,-1.8,-4.15,26.4,1.75,5.6),
 (421,-.199,-.649,.81,-3.2,-3,26,1.62,5.8),
 (457,-.108,-.61,.747,-1.2,-2.8,25,1.54,6.5),
 (489,-.077,-.593,.673,3.7,-3.7,23.7,1.44,8.4),
 (516,.004,-.562,.59,10.3,-4.8,21.4,1.26,10),
 (524,.008,-.556,.558,11.1,-5,20.9,1.19,10.9),
 (535.75,-.155,-.545,.524,16.5,-5.2,20.1,1.14,11.8),
 (545.25,-.155,-.545,.524,16.5,-5.2,20.1,1.14,11.8),
 (549,-.142,-.527,.538,12.9,12,18.2,1.23,11.4),
 (554,-.096,-.483,.586,1,43,16.7,1.36,10.9),
 (558,-.053,-.461,.613,-3,40,16.8,1.68,10.4),
 (564,.154,-.662,.646,-9,24,17.4,2.27,10),
 (570,.91,-1.2,.69,-21,13,18.4,2.97,9.6),
 (577,2.62,-2.14,.88,-52,7,19.2,3.22,8.3),
 (584,3.51,-3.23,1.14,-67,4,19.4,3.37,7.8),
 (593,3.76,-3.69,1.31,-56,2,20.2,3.63,7.9),
 (604,4.19,-2.59,1.42,-48,1,21.3,3.8,8.1),
 (622,4.62,-.26,1.52,-42,-1,22.8,3.95,8.2)])
# Bの走路から見た右・前・高さ・方位・仰角・レンズ・距離・絞り。
CHASE=np.array([
 (583,2.89,-1.32,1.18,-62,5,19,3.26,7.7),
 (600,3.06,-1.93,1.36,-51.3,-1.7,21.9,3.85,8.1),
 (626,3.34,-2.04,1.34,-49.6,-2.1,23.2,4.05,8.4),
 (661,3.39,-1.99,1.26,-49.2,-1.6,24.2,3.92,8.1),
 (679,3.34,-1.96,1.22,-49.8,-.9,24.8,3.81,8.2),
 (698,3.32,-1.94,1.19,-50.6,-.95,24.9,3.71,8.4),
 (711,3.37,-1.92,1.21,-50.9,-.74,24.8,3.69,8.5),
 (718,3.43,-1.94,1.23,-50.98,-.45,24.7,3.83,8.6),
 (723,3.61,-1.92,1.32,-51.2,.45,24.15,4.22,8.8),
 (729,5.87,-1.02,2.19,-61.1,-4.8,22.6,7.15,9.8),
 (737,11.3,2.19,4.96,-79,-15.4,22.1,12.3,10),
 (747,16.84,4.65,8.01,-88,-21.1,22.6,18.2,10.4),
 (756,20.66,6.71,9.94,-91,-22.3,23.7,22.3,11.2),
 (780,29.38,11.28,14.6,-93,-23.9,25.8,31.5,12)])


class PathCurve:
    def __init__(self,data):
        x,y=data[:,0],data[:,1:]
        h=np.diff(x)[:,None]
        d=np.diff(y,axis=0)/h
        m=np.empty_like(y)
        m[0],m[-1]=d[0],d[-1]
        same=d[1:]*d[:-1]>0
        w=2*h[1:]+h[:-1]
        v=h[1:]+2*h[:-1]
        m[1:-1]=np.divide((w+v)*d[1:]*d[:-1],w*d[1:]+v*d[:-1],out=np.zeros_like(d[1:]),where=same)
        self.x,self.y,self.m=x,y,m
    def __call__(self,f):
        x,y,m=self.x,self.y,self.m
        i=max(0,min(len(x)-2,np.searchsorted(x,f)-1))
        h=x[i+1]-x[i]
        t=(f-x[i])/h
        return y[i]*(1-ease(t))+y[i+1]*ease(t)+h*t*(1-t)*((1-t)*m[i]-t*m[i+1])


def point(x,y,z):
    p=Vector((x,y,-24))
    p.z+=z-ground(p)
    return p


def chase(f):
    base=Vector((-.247,-1.037,-24))+D*(PACE[1]*(f-STRIKE)/30-LAG[1])+R*SIDES[1]
    return base


def make(sc):
    prev=OUT.parent/'scene01/final01'
    state=json.loads((prev/'handoff.json').read_text())
    assert hashlib.sha256((prev/'frames/0360.png').read_bytes()).hexdigest()==state['end_png_sha256']
    entry=state['terminal']
    c=sc.camera
    data=c.data
    rail,follow=PathCurve(PATH),PathCurve(CHASE)
    mute=[o for o in sc.objects if o.type in ('MESH','VOLUME') and not o.hide_viewport]
    for o in mute:o.hide_viewport=True
    table=defaultdict(list)
    for k in range(-8,GUARD*8+1):
        f=k/8
        if f<341 and k%4:continue
        if f<=372:
            sc.frame_set(math.floor(f),subframe=f%1)
            # translation は所有行列を参照する。次の時刻へ進める前に独立した座標を取得する。
            m=c.matrix_world.copy()
            p,q=m.to_translation(),m.to_quaternion()
            lens,focus,stop,near=data.lens,data.dof.focus_distance,data.dof.aperture_fstop,data.clip_start
            if f<36:
                w=curve(f,0,35)
                p=Vector(entry['position_m']).lerp(p,w)
                q=Quaternion(entry['rotation_quaternion_wxyz']).slerp(q,w)
                near=w*near+(1-w)*entry['clip_m'][0]
                stop=w*stop+(1-w)*entry['fstop']
            if f<186:
                focus=1/((1-curve(f,132,54))/entry['focus_m']+curve(f,132,54)/focus)
        if f>=341:
            a=rail(535.75 if 535.75<=f<=545.25 else min(f,622))
            if f>=585:
                b=follow(f)
                xy=chase(f)+R*b[0]+D*b[1]
                b[:2]=xy[:2]
                a+=(b-a)*curve(f,585,23)
            x,y,z,az,el,mm,distance,ap=a
            roll=0.
            if 566<f<739:
                gain=curve(f,566,36)*(1-.76*curve(f,685,26))*(1-curve(f,714,25))
                t=(f-600)*tau/21.31
                x+=gain*(.035*sin(t)+.009*sin(2.35*t))
                y+=gain*.022*sin(t+.33)
                z+=gain*(.039*sin(2*t+.3)+.014*cos(t*.76))
                el+=gain*(.38*sin(2*t-.63)+.15*sin(2.41*t))
                az+=gain*(.48*sin(t-.34)+.21*sin(t*1.6))
                roll=gain*(.83*sin(t-.82)+.35*sin(t*.41))
            gaze=Quaternion(U,-radians(az))@D
            aim=(gaze*cos(radians(el))+U*sin(radians(el))).to_track_quat('-Z','Y')@Quaternion(U,radians(roll))
            p2=point(x,y,z)
            if f<=372:
                w=curve(f,341,31)
                p=p.lerp(p2,w)
                q=q.slerp(aim,w)
                lens,focus,stop,near=[g+w*(h-g)for g,h in zip([lens,focus,stop,near],[mm,distance,ap,.035])]
            else:
                p,q,lens,focus,stop,near=p2,aim,mm,distance,ap,.035
        if table['rotation_quaternion'] and q.dot(table['rotation_quaternion'][-1][1])<0:q.negate()
        for path,value in [('location',p),('rotation_quaternion',q),('lens',lens),('focus_distance',focus),('aperture_fstop',stop),('clip_start',near)]:
            table[path].append((f,value))
    c.animation_data_clear()
    data.animation_data_clear()
    data.sensor_fit='HORIZONTAL'
    data.sensor_width=36
    data.dof.use_dof=True
    data.dof.focus_object=None
    c.rotation_mode='QUATERNION'
    c.delta_location=(0,0,0)
    for path,values in table.items():
        if path in ('location','rotation_quaternion'):
            action(c,path,values)
        else:
            owner=data.dof if path in ('focus_distance','aperture_fstop') else data
            owner.keyframe_insert(path,frame=0)
            ad=data.animation_data
            bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
            fc=bag.fcurves.find(owner.path_from_id(path))
            fc.keyframe_points.clear()
            fc.keyframe_points.add(len(values))
            fc.keyframe_points.foreach_set('co',np.array(values,'f').ravel())
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.update()
    for f,v in [(0,entry['exposure_ev']),(46,entry['exposure_ev']),(115,0)]:
        key(sc.view_settings,f,exposure=v)
    sc.view_settings.look=entry['look']
    for o in mute:o.hide_viewport=False
    sc.frame_set(1)


def rims(sc):
    # 旧カメラの背面用のライトが、追走で投げ手の正面に回る。
    # 斜光を維持しながら毛の縁と服の陰影を分け、空と草の露出は保つ。
    sc.frame_set(590)
    lights=[
        ('Actors • sunlight along the coat and shoulder',8.3,D*.79+L*.63+U*.52),
        ('Hunters • thin amber fringe across shoulder and hair',4.9,D*.65+L*.72+U*.29),
        ('Hunters • warm reflected light on exposed arms',1.14,None),
        ('Actors • warmer ground and shoulder bounce',.88,None),
        ('Pursuit • amber bounced off the meadow',.71,None),
        ('Pursuit • meadow bounce under the belly',184.,None),
        ('Mammoth • reflected light across the cheek and tusks',230.,None)]
    def finish(owner,path,value,end):
        # パックされた元の補助光はF718まで向きと出力が変わる。残った中間キーも取り除く。
        key(owner,590,**{path:value})
        for fc in curves(owner.animation_data.action):
            if fc.data_path!=path:continue
            for i in reversed(range(len(fc.keyframe_points))):
                k=fc.keyframe_points[i]
                if k.co.x>590:fc.keyframe_points.remove(k,fast=True)
            fc.update()
        key(owner,648,**{path:end})
    for name,power,v in lights:
        lamp=sc.objects[name]
        finish(lamp.data,'energy',lamp.data.energy,power)
        if v is not None:
            q=lamp.matrix_world.to_quaternion()
            desired=v.to_track_quat('Z','Y')
            if lamp.rotation_mode=='QUATERNION':
                desired.make_compatible(q)
                finish(lamp,'rotation_quaternion',q,desired)
            else:
                finish(lamp,'rotation_euler',lamp.rotation_euler.copy(),desired.to_euler(lamp.rotation_mode,lamp.rotation_euler))
    tree=sc.objects['Acacia 1.01']
    pt=tree.matrix_world.translation.copy()
    at=pt+D*31+R*14
    at.z+=ground(pt)-ground(at)
    tree.delta_location+=at-pt
    sc.frame_set(1)
