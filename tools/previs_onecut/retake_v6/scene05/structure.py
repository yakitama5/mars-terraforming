"""鉄骨の平面を直接測ってフランジ、継ぎ板、六角ナットを打つ。原板の矩形断面だけが対象。"""
from math import pi,cos,sin
from mathutils import Vector
from materials import material
import bpy
import numpy as np
import craft


def rivet(name,col,rough,metal,idx):
    m,s,out=material(name)
    b=s.node('BsdfPrincipled')
    s.set(b,Base_Color=col,Roughness=rough,Metallic=metal)
    s.out(out,'Surface',b.outputs[0])
    m.cycles.emission_sampling='NONE'
    craft.vary(m,hue=.005,value=.305,rough=.29,scale=41.,seed=idx)
    return m


def fittings(shot):
    tower=shot.sc.objects['S04_Red_LUT_Tower']
    p=tower.data.vertices
    pts=[]
    polygons=[]
    categories=[]
    depths=[]
    count=[0,0,0,0]
    # 片側だけ出すと鏡映時に頂点の向きが崩れるため、貼り付け面側も閉じる。
    def extrude(outline,origin,normal,thick,idx,back=.006):
        n=len(outline)
        base=len(pts)
        count[idx]+=1
        for delta in [-back,thick]:
            for q in outline:
                pts.append(origin+q+normal*delta)
                depths.append(normal*(delta+back))
        polygons.append(tuple(base+i for i in reversed(range(n))))
        polygons.append(tuple(base+n+i for i in range(n)))
        for i in range(n):
            j=(i+1)%n
            polygons.append((base+i,base+j,base+n+j,base+n+i))
        categories.extend([idx]*(n+2))
    def rect(u,v,a,b):
        return [u*(s*a*.5)+v*(t*b*.5)for s,t in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    shot.sc.frame_set(134)
    shot.dawn.update()
    scale=abs(tower.matrix_world.to_scale()[0])/abs(shot.cape.root.matrix_world.to_scale()[0])
    faces=0
    for poly in tower.data.polygons:
        if len(poly.vertices)!=4:continue
        pos=[p[i].co.copy()for i in poly.vertices]
        u,v=pos[1]-pos[0],pos[3]-pos[0]
        if u.length<v.length:u,v=v,-u
        length,width=u.length,v.length
        if not (.117<width*scale<1.48 and length*scale>3.19):continue
        if abs((pos[2]-pos[1]).length-(pos[3]-pos[0]).length)>.001:continue
        u.normalize()
        v.normalize()
        normal=u.cross(v)
        if normal.dot(poly.normal)<.99:continue
        centroid=poly.center.copy()
        faces+=1
        # 長辺に沿った小口を鋼材の反射線にする。
        for side in [-1,1]:
            centre=centroid+v*(side*.459*width)
            lip=.128 if width*scale<.52 else .088
            extrude(rect(u,v,length*.994,lip*width),centre,normal,width*.094,0)
        for sign in [-1,1]:
            origin=centroid+u*(sign*(length*.5-.93*width))
            diagonal=.08<abs(u.z)<.975
            extrude(rect(u,v,1.218*width,.92*width),origin,normal,.082*width,3 if diagonal and sign==1 else 1)
            if diagonal:
                row=origin-u*(sign*.628*width)
                extrude(rect(u,v,.057*width,.896*width),row,normal,.051*width,3)
                # 斜材の両端に台形の補強と溶接跡。鏡映した面でも頂点の順を保つ。
                gusset=origin+u*(sign*.514*width)
                outline=[(u*x+v*y)*(sign*width) for x,y in ((-.457,-.58),(.398,-.84),
                        (.398,.84),(-.457,.58))]
                extrude(outline,gusset,normal,.118*width,1)
                for side in (-1,1):
                    seam=gusset+v*(side*.562*width)
                    extrude(rect(u,v,.843*width,.058*width),seam,normal,.13*width,2)
                # 亜鉛処理した肩板を両端で共締めし、斜材ごとに違う摩耗面を露出。
                lead=centroid+u*(sign*(length*.5-2.17*width))
                tone=3 if (faces+sign)%5 in (1,2) else 0
                extrude(rect(u,v,1.13*width,.54*width),lead,normal,.052*width,tone)
                for side in (-1,1):
                    stud=lead+u*(side*.315*width)
                    head=[(u*cos(a*pi/3)+v*sin(a*pi/3))*(.089*width) for a in range(6)]
                    extrude(head,stud,normal,.112*width,2)
            for line in (-.255,.255):
                for col in (-.23,.23):
                    axis=origin+u*(line*width)+v*(col*width)
                    outline=[(u*cos(a*pi/3)+v*sin(a*pi/3))*(.081*width) for a in range(6)]
                    extrude(outline,axis,normal,.137*width,2 if (faces+col)%7>1.5 and not diagonal else 3)
    assert faces>32,(len(p),len(tower.data.polygons),scale)
    me=bpy.data.meshes.new('Flanges, bolted plates and zinc heads')
    me.from_pydata(pts,[],polygons)
    me.update()
    obj=bpy.data.objects.new('Gantry joints | surveyed steel faces',me)
    tower.users_collection[0].objects.link(obj)
    obj.parent=tower
    for idx,(title,col,r,m)in enumerate([('Broken edges',(.206,.139,.097),.347,.718),
           ('Splice plates',(.191,.047,.020),.493,.414),('Fasteners',(.31,.249,.187),.374,.728),
           ('Zinc',(.356,.342,.308),.432,.595)]):
        me.materials.append(rivet(title,col,r,m,76+idx))
    me.polygons.foreach_set('material_index',np.array(categories,'i'))
    # 入口は既存と同じ幾何。遠景の段階で母材面に埋まっていた細部を導入。
    obj.shape_key_add(name='Exposed flanges')
    morph=obj.shape_key_add(name='Within steel')
    morph.data.foreach_set('co',(np.array(pts)-np.array(depths)).astype('f').ravel())
    shot.structural=(obj,morph)
    craft.bevel(tower,width=.037/scale,segments=3,angle_deg=34.)
    shot.tower_bevel=tower.modifiers.get('craft_bevel')
    shot.tower_width=.037/scale
    return dict(faces=faces,parts=count,vertices=len(pts),scale=scale)
