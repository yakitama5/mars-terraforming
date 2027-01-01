"""船首から剝がれる水膜。根元を圧力波で持ち上げ、流れる薄い縁を横風にほどく。"""
import numpy as np

import stage as s
import tide


def material():
    m,bs,p=s.pigment("Bow • aerated water",(.281,.419,.57),.033,.263)
    t=s.node(m,"Attribute",attribute_name="Flow").outputs["Vector"]
    density=s.node(m,"Attribute",attribute_name="Spume").outputs["Fac"]
    ribbons=s.noise(m,t,5.94,3.94,.61,.473)
    beads=s.noise(m,p,34.8,2.6,.58,.32)
    rim=s.mathnode(m,'MULTIPLY_ADD',ribbons,.812,
        s.mathnode(m,'MULTIPLY_ADD',beads,.32,-.595))
    fade=s.mathnode(m,'MULTIPLY_ADD',density,.923,rim)
    cover=s.ramp(m,fade,[(.041,(.0,)*3),(.27,(.209,)*3),(.416,(.624,)*3),
                        (.65,(.87,)*3),(.916,(.964,)*3)])
    colour=s.ramp(m,fade,[(.0,(.172,.277,.377)),(.288,(.246,.382,.461)),
                          (.632,(.627,.729,.801)),(.884,(.761,.811,.853))])
    s.feed(m,bs,"Base Color",colour)
    s.feed(m,bs,"Specular IOR Level",.342)
    s.feed(m,bs,"Emission Color",colour)
    s.feed(m,bs,"Emission Strength",.147)
    s.bump(m,bs,beads,.013,.365)
    mask=s.channel(m,"MixShader",cover,s.channel(m,'BsdfTransparent'),bs.outputs[0])
    s.feed(m,m.node_tree.nodes.get('Material Output'),'Surface',mask)
    return m


def cascade(level,t,sign,layer):
    """発射の時刻・方向を持つ水膜に沿って、板状の根元から薄い流れへ移る。"""
    count=163
    start=np.linspace(7.98,11.91,count)[None,:]
    age=np.linspace(0.,1.,23)[:,None]
    rain=layer==2
    phase=layer*3.93+sign*1.171
    y0=tide.half_beam(start)+.415+.073*(11.83-start)+.112*np.sin(3.61*start)
    crest=tide.track(start,y0)[0]
    nose=np.exp(-np.square((start-10.82)/1.471))
    packet=(.63*np.sin(11.41*start+phase)+.37*np.cos(26.4*start-.41*phase)
            +.18*np.sin(57.21*start+2.1+phase))
    span=(.49+.111*packet)*(.58+.42*nose)+layer*.062
    flight=age*span
    fired=t-flight
    pulse=np.sin(fired*3.27+.48)
    force=.523+.377*pulse+.10*np.sin(fired*6.41)
    # 飛んでいる水が後から波の上昇で加速しないよう、発射時の海面高を参照する。
    water=level(start,sign*y0,fired)
    impact=np.clip(1.-np.square((start-9.95)/1.99),0.,1.)
    start_z=water+crest+(.189+.221*pulse)*np.sqrt(impact)
    # 推進方向の速度を失う水と、外へ巻き上がる水の速度を分ける。
    flutter=.57*np.sin(6.497*fired+2.23*start+phase)+.43*np.cos(13.7*fired+5.1*start)
    rear=tide.SPEED*(.664+.159*layer)+(.696+.236*layer)*(11.92-start)/3.94+.628*flutter
    lateral=1.924+.714*force+.441*packet+.487*layer+.408*flutter
    up=2.597+.714*nose+force*1.066+.24*layer+.853*packet+.557*flutter
    up*=.68+.32*np.sqrt(impact)
    x=start-rear*flight+.083*age*np.sin(phase*1.27+start*8.13-7.31*fired)
    y=sign*(y0+lateral*flight+.087*age*np.sin(12.73*start+3.63*fired+phase))
    z=start_z+flight*(up-4.905*flight)-.21
    # 足元の泡膜、弾ける筋、風に飛ばされる霧の順に光の透ける量を増す。
    density=(.709,.484,.195)[layer]*np.sqrt(impact)
    density=density*(1.-age**(1.66 if not rain else 1.12))
    density=density*(.842+.118*flutter+.289*packet)*(.729+.379*force)
    flow=np.stack((start+fired*.243,phase+fired*.528,y*.22+z*.238),axis=-1)
    return np.stack((x,y,z),-1),density,flow


def sheets(level):
    mat=material()
    parts=[]
    for side in (-1.,1.):
        for layer in range(3):
            initial,_,_=cascade(level,0.,side,layer)
            obj=s.grid("Bow • splash curtain",initial,mat)
            obj.visible_shadow=False
            obj.visible_glossy=False
            mesh=obj.data
            mesh.attributes.new('Flow','FLOAT_VECTOR','POINT')
            mesh.attributes.new('Spume','FLOAT','POINT')
            parts.append((side,layer,mesh))
    def update(t):
        for side,layer,mesh in parts:
            xyz,froth,uv=cascade(level,t,side,layer)
            mesh.vertices.foreach_set("co",np.ascontiguousarray(xyz,'f').ravel())
            mesh.attributes['Spume'].data.foreach_set("value",np.ascontiguousarray(froth,'f').ravel())
            mesh.attributes['Flow'].data.foreach_set("vector",np.ascontiguousarray(uv,'f').ravel())
            mesh.update()
    return update
