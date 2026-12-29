"""既存の土煙の抽選を動かさず、新しい踏み込みと刺し口だけを追加。"""
from source03 import *
from runners import *
from v4.s02_skies import place_volume,render_window

def strikes(sc,tip,direction):
    original=read(PAST.parent/'motion01/dust.json')
    logs=[]
    more=[]
    hide=[o for o in sc.objects if o.type in ('VOLUME','MESH')and not o.hide_viewport]
    for o in hide:o.hide_viewport=True
    for j,(a,*_) in enumerate(grip.actors(sc),1):
        for f in a['plant_contacts']:
            if not 780<f<892:continue
            sc.frame_set(int(f),subframe=f%1)
            pt=min((stride.marker(a,s)for s in stride.SIDES),key=lambda p:p.z)
            pt.z-=ground(pt)
            root=a.matrix_world@a.pose.bones['Pelvis'].head
            sc.frame_set(int(f)+2,subframe=f%1)
            forward=a.matrix_world@a.pose.bones['Pelvis'].head-root
            forward.z=0
            more.append((j,f,pt,forward.normalized()))
    tracks=read(BANK/'target.json')
    for i in range(4):
        for k in range(10,19):
            f=STRIKE+(k+(STARTS[i]-20)/26)*PERIOD
            if not 780<f<892:continue
            p=Vector(tracks[math.ceil((f-FIRST)*8)]['limbs'][i]['position'])
            p.z-=ground(p)
            more.append((0,f,p,D))
    for o in hide:o.hide_viewport=False
    receivers=bpy.data.collections['Footfalls • raking light receivers']
    data=next(v for v in bpy.data.volumes if v.name.startswith('Dust • dense'))
    ref=bpy.data.objects.new('Dust volume bounds',data)
    sc.collection.objects.link(ref)
    bpy.context.view_layer.update()
    box=np.asarray(ref.bound_box)
    center=Vector((box.min(axis=0)+box.max(axis=0))*.5)
    extent=Vector(np.ptp(box,axis=0))
    bpy.data.objects.remove(ref,do_unlink=True)
    assert min(extent)>0
    rng=np.random.default_rng(51634)
    clod=sc.objects['Earth clast 0.452.0']
    impact=read(BANK/'impact.json')['time']
    more.append((4,impact,tip,-Vector((direction.x,direction.y,0)).normalized()))
    def make(label,data,f,last):
        obj=bpy.data.objects.new(label,data)
        sc.collection.objects.link(obj)
        receivers.objects.link(obj)
        render_window(obj,math.floor(f),math.ceil(f+last))
        return obj
    for j,f,p,d in more:
        name=f'Footstep {j} {f:.2f}'
        normal=Vector((-d.y,d.x,0))
        logs.append([j,f,list(p),list(d)])
        if j!=4:
            obj=make(name,data,f,17)
            obj.visible_shadow=False
            obj.rotation_euler.z=math.atan2(d.y,d.x)+rng.uniform(-.4,.4)
            drift=rng.uniform(-.4,.4)
            strength=rng.uniform(.79,1.15)
            for t in (0,1,2,4,6,9,12,15,17):
                age=t/30
                g=1-math.exp(-age*5.8)
                pos=p-d*(.067+age*.57)+normal*(age*drift)
                pos.z+=.045+(.25+.095*strength+(.147 if not j else 0))*g
                dims=np.array([.32+1.29*g,.26+.53*g,.18+.68*g])*(1 if j else 1.43)
                place_volume(obj,center,extent,pos,dims)
                a=strength*(.55 if j else .76)*curve(t,0,2)*(1-curve(t,3,14))
                key(obj,f+t,location=obj.location.copy(),scale=obj.scale.copy(),color=(1.,1.,1.,a))
        for i in range(7 if j==4 else 11 if j else 24):
            v=-d*rng.uniform(.45,2.6)+normal*rng.uniform(-.7,.7)
            v.z=rng.uniform(1.55,3.08)
            if j==4:v*=.62
            size=rng.uniform(.003,.013)
            spin=Vector(rng.uniform(-12,12,3))
            origin=p+normal*rng.uniform(-.04,.04)-d*(.12 if j!=4 else .012)
            last=math.ceil(60*v.z/9.81)
            pebble=make(name+f' grit {i}',clod.data,f,last)
            for t in range(last+1):
                a=t/30
                r=size*min(1.,(last-t)*.61,t)
                key(pebble,f+t,location=origin+v*a-U*(4.905*a*a),rotation_euler=spin*a,scale=(r,.78*r,.71*r))
    save(BANK/'dust.json',dict(previous=original,extra=logs,additional_seed=51634))
    print('VERIFIED dust',len(original),len(logs),flush=True)
