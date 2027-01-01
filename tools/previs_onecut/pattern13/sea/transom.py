"""船尾回廊。窓を覆う欄間と曲げ木、船縁の下の持送り。"""
import math
import craft as c
import stage as s


def soaked(root,scale):
    """上端で乾きかけた明るい肋材に、上から流れた水と樹脂の色を残す。"""
    hull=next(o.instance_collection.objects[0] for o in root.children if o.instance_collection)
    for m in hull.data.materials:
        bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        level=next(n.outputs[0] for n in m.node_tree.nodes if n.bl_idname=='ShaderNodeRGBToBW')
        cast=s.ramp(m,level,[(.075,(1.,)*3),(.137,(.956,.963,.971)),
                             (.256,(.732,.745,.771)),(.531,(.551,.574,.601))])
        p=s.node(m,'TexCoord').outputs['Object']
        drops=s.vec(m,'MULTIPLY',p,(scale*7.4,scale*5.9,scale*.93))
        streak=s.noise(m,drops,.719,4.4,.67,.492)
        varnish=s.ramp(m,streak,[(.229,(.43,.485,.52)),(.425,(.768,.817,.856)),
                                 (.548,(1.017,1.019,1.037)),(.663,(1.202,1.197,1.201))])
        def source(k):
            return bs.inputs[k].links[0].from_socket
        oak=s.vec(m,'MULTIPLY',source('Base Color'),cast)
        s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',oak,varnish))
        slick=s.mathnode(m,'MULTIPLY_ADD',streak,-.487,.431)
        s.feed(m,bs,'Coat Weight',s.mathnode(m,'ADD',source('Coat Weight'),slick))
        s.feed(m,bs,'Coat Roughness',s.mathnode(m,'MULTIPLY',source('Coat Roughness'),.764))


def arch(parent,w,y,wood,bronze,dark):
    path = []
    cap = []
    for k in range(22):
        t = k*math.pi/21.
        a,b = -.417*w*math.cos(t),.354+.283*math.sin(t)
        path.append((-.264,y+a,b))
        cap.extend([(-.209,y+a,b),(-.207,y+a,.741)])
    faces = [(j,j+1,j+3,j+2) for j in range(0,len(cap)-2,2)]
    c.mesh("Quarter gallery • spandrel",cap,faces,dark,parent)
    c.thread("Quarter gallery • archivolt",path,.054,wood,parent)
    c.thread("Quarter gallery • line",[(x-.046,u,z) for x,u,z in path],.016,bronze,parent,1)
    for sign in (-1.,1.):
        c.rod("Quarter gallery • stave",(-.251,y+sign*w*.417,-.279),
              (-.251,y+sign*w*.417,.371),.052,wood,parent,.043)
        c.rod("Quarter gallery • brace",(-.283,y+sign*w*.429,-.42),
              (-.423,y+sign*w*.42,-.081),.043,wood,parent,.078,12)


def eaves(parent,span,count,wood,bronze):
    # 各窓の下の細い張り出しと、二本の持送り材。
    w = span/count
    positions=[]
    for k in range(41):
        t = 2.*k/40.-1.
        positions.append((-.45+.23*t*t,.52*span*t,-.087+.073*t*t))
    c.thread("Quarter gallery • visor",positions,.081,wood,parent)
    c.thread("Quarter gallery • visor trim",[(x-.084,y,z+.013) for x,y,z in positions],.018,bronze,parent)
    for i in range(count):
        y=(i+.5-.5*count)*w
        a = abs(y*2./span)
        x = -.421+.174*a*a
        c.box("Gallery • carved shutter",(x+.122,y,-.505),(.216,.914*w,.363),wood,parent,.025)
        c.rod("Gallery • flower",(x+.085,y,-.49),(x-.035,y,-.49),.134,bronze,parent,.102,10)
        c.rod("Gallery • roundel",(x-.011,y,-.49),(x-.067,y,-.49),.083,wood,parent,.068,10)
        for side in (-1.,1.):
            u = y+side*.367*w
            pts=[(.189,u,-1.288),(-.022,u,-1.18),(-.164,u,-1.026),
                 (x+.088,u,-.863),(x,u,-.717)]
            c.thread("Gallery • bracket",pts,.066,wood,parent)


def crown(stern,wood,gilt):
    line=[]
    for j in range(41):
        y=(j-20)*.125
        h = 2.555+.278*math.cos(y*1.82)+.112*math.cos(y*3.914)
        line.append((-.229,y,h))
    c.thread("Gallery • crown",line,.098,wood,stern)
    c.thread("Gallery • rim",[(x-.064,y,z+.063) for x,y,z in line],.038,gilt,stern)
    c.rod("Gallery • helm",(-.116,0.,2.723),(-.365,0.,2.723),.357,wood,stern,.291)
    c.rod("Gallery • meander",(-.32,0.,2.723),(-.374,0.,2.723),.225,gilt,stern,.167)
    c.rod("Gallery • boss",(-.34,0.,2.723),(-.407,0.,2.723),.14,wood,stern,.11)
