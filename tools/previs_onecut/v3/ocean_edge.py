"""ケープ沿岸格子を共有し、カメラの視線が海に接する距離を越えて広がる沖合。"""
import math
import numpy as np

RADIUS=6371000.
WATER_LEVEL=-20.
LIMIT=130000.
RINGS=104
NX,NY=221,201
INNER=NX*NY


def smooth(a,b,x):
    u=np.clip((x-a)/(b-a),0.,1.)
    return u**3*(10.-15.*u+6.*u*u)


def border():
    grid=np.arange(INNER,dtype='i').reshape(NY,NX)
    return np.concatenate([grid[0,:-1],grid[:-1,-1],grid[-1,:0:-1],grid[:0:-1,0]])


def deep_water(core):
    """元の波の位相、海岸の測深値、原点を固定したまま縁から外を追加。"""
    if core.shape!=(INNER,3) or not np.isfinite(core).all():
        raise ValueError('ケープの格子が変化')
    rim=border()
    boundary=core[rim,:2].astype(float)
    # 交差せず、水平線まで全方位を一周すること。
    angle=np.arctan2(boundary[:,1],boundary[:,0])
    stride=np.mod(np.roll(angle,-1)-angle,2*math.pi)
    if stride.min()<=0 or stride.max()>.06 or abs(stride.sum()-2*math.pi)>1e-8:
        raise ValueError('沖の放射方向に隙間または重複')
    r0=np.linalg.norm(boundary,axis=1)
    t=(np.arange(1,RINGS+1)/RINGS)[:,None]
    r=r0+(LIMIT-r0)*(.004*t+.996*t**2.78)
    xy=(boundary[None,:,:]*(r/r0)[:,:,None]).reshape(-1,2)
    x,y=xy.T
    # 台形の縁から先も支給元の5波と同じ位相。格子の粗くなる沖で変位を終える。
    extra=(r-r0).ravel()
    depth=1.-smooth(0.,1170.,extra)
    profile=(1.95*np.sin(.052*y+.019*x+np.sin(.008*x)*1.4)
             +1.05*np.sin(.112*y-.044*x+1.3)+.55*np.cos(.195*y+.078*x+np.cos(.025*y)*1.2)
             +.28*np.sin(.310*y-.135*x))
    profile*=np.maximum(.45,1.-np.maximum(0.,y-1400.)/4800.)
    distance=r.ravel()
    sag=-distance**2/(RADIUS+np.sqrt(RADIUS**2-distance**2))*smooth(8000.,18000.,distance)
    surface=np.vstack([core,np.column_stack([x,y,profile*depth])]).astype('f')
    factor=np.concatenate([np.ones(INNER),depth]).astype('f')
    drop=np.concatenate([np.zeros(INNER),sag]).astype('f')
    shore=(1.-smooth(0.,146.,extra)).reshape(r.shape).astype('f')
    ring=np.arange(INNER,len(surface),dtype='i').reshape(r.shape)
    prev=np.vstack([rim,ring[:-1]])
    quads=np.stack([prev,ring,np.roll(ring,-1,1),np.roll(prev,-1,1)],axis=2).reshape(-1,4)
    return surface,quads,factor,drop,shore


def extend(obj):
    import bpy
    original=obj.data
    near=np.empty((len(original.vertices),3),'f')
    original.vertices.foreach_get('co',near.ravel())
    coordinates,strip,weight,sag,blend=deep_water(near)
    local=np.empty((len(original.polygons),4),'i')
    original.loops.foreach_get('vertex_index',local.ravel())
    polygons=np.vstack([local,strip])
    # 辺の複製や重なりは作らない。内側の面と外側の1周目の頂点番号が同じ。
    colors=np.ones((len(coordinates),4),'f')
    label='S04_ShoreDepth'
    original.color_attributes[label].data.foreach_get('color',colors[:INNER].ravel())
    colors[INNER:,:3]=(colors[border(),:3]*blend[:,:,None]).reshape(-1,3)
    data=bpy.data.meshes.new('Cape • Atlantic shelf and limb')
    data.vertices.add(len(coordinates))
    data.vertices.foreach_set('co',coordinates.ravel())
    data.loops.add(polygons.size)
    data.loops.foreach_set('vertex_index',polygons.ravel())
    data.polygons.add(len(polygons))
    data.polygons.foreach_set('loop_start',np.arange(0,polygons.size,4,dtype='i'))
    data.polygons.foreach_set('use_smooth',np.ones(len(polygons),dtype=bool))
    attr=data.color_attributes.new(name=label,type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',colors.ravel())
    for mat in original.materials:
        data.materials.append(mat)
    data.update()
    obj.data=data
    return coordinates,weight,sag


def audit(view,lens,vertices,far,scale):
    """720p横33列で円弧ポリゴンの上縁を直接投影し、球面への解析接線と比較。"""
    p=view[:3,3].astype(float)
    center=np.array([0.,0.,WATER_LEVEL-RADIUS])
    local=p-center
    length=np.linalg.norm(local)
    distance=math.sqrt(length**2-RADIUS**2)
    if distance>=LIMIT*.81 or distance*scale>=far*.95:
        raise ValueError(('水平線でクリップ',distance,far,scale))
    up=local/length
    q=view[:3,:3]
    f=1280.*lens/36.
    sx=np.linspace(0.,1280.,33)
    xx=(sx-640.)/f
    lower,upper=np.full_like(xx,-5.),np.full_like(xx,5.)
    for i in range(39):
        y=(lower+upper)*.5
        ray=np.column_stack([xx,y,-np.ones_like(y)])@q.T
        toward=ray@up/np.linalg.norm(ray,axis=1)
        above=toward>-distance/length
        lower=np.where(above,lower,y)
        upper=np.where(above,y,upper)
    desired=360.-f*y
    rim=vertices[INNER:].reshape(RINGS,-1,3)
    reach=np.linalg.norm(rim[:,0,:2],axis=1)
    domain=rim[(reach>distance*.66)&(reach<distance*1.48)]
    # 頂点は海オブジェクトのローカル値。発射台を基準にした海抜を加算する。
    clip=(domain+np.array([0.,0.,WATER_LEVEL])-p)@q
    z=-clip[:,:,2]
    x=640.+f*clip[:,:,0]/np.maximum(z,.001)
    y=360.-f*clip[:,:,1]/np.maximum(z,.001)
    dx=np.roll(x,-1,axis=1)-x
    dy=np.roll(y,-1,axis=1)-y
    valid=(z>0.)&(np.roll(z,-1,axis=1)>0.)&(np.abs(dx)>1e-9)
    measured=[]
    for u in sx:
        span=valid&((u-x)*(u-x-dx)<=0.)
        if not np.any(span):
            raise ValueError('水平線の欠損')
        measured.append(float(np.min(y[span]+dy[span]*(u-x[span])/dx[span])))
    residual=np.asarray(measured)-desired
    maximum=float(np.max(abs(residual)))
    if not math.isfinite(maximum) or maximum>.3:
        raise ValueError(('海の端が水平線と一致しない',maximum))
    return dict(distance_m=round(distance,3),columns=len(sx),error_px=round(maximum,6),
                measured_y_px=np.round(measured,4).tolist(),theory_y_px=desired.round(4).tolist())
