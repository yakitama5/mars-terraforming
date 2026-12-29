"""支給計算尺の寸法と位置を使い、溝、滑尺、枠、透明窓と刻線を分けて再組立。"""
from pathlib import Path
from math import cos,sin,pi
from itertools import combinations
import bpy,numpy as np
from mathutils import Matrix
import craft
from basis04 import dump
from materials import material
from touch04 import Surface
from desk_check import coords,faces
ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene04'

def surface(title,tint,metal=0.,engraving=None):
    m,s,out=material(title)
    p=s.node('BsdfPrincipled')
    uv=s.node('TexCoord').outputs['Generated']
    wear=s.noise(s.vec('MULTIPLY',uv,(7.,1.,1.)),12,4,.59)
    color=s.vec('MULTIPLY',tint,s.range(wear,.25,.75,.81,1.04))
    if engraving:
        img=bpy.data.images.load(str(ROOT/f'rule_{engraving}.png'))
        img.colorspace_settings.name='Non-Color'
        marks=s.node('TexImage',uv,image=img,extension='CLIP',interpolation='Linear').outputs[0]
        color=s.mix(marks,color,(.018,.011,.005))
    s.set(p,Base_Color=color,Roughness=s.range(wear,.24,.74,.294,.486),
          Metallic=metal,Coat_Weight=.103,Coat_Roughness=.22)
    s.out(out,'Surface',p.outputs[0])
    return m

def runner():
    glass,s,out=material('Runner • polished glass')
    g=s.node('BsdfPrincipled')
    s.set(g,Base_Color=(.782,.976,.956),IOR=1.514,Roughness=.089,
          Transmission_Weight=1.,Coat_Weight=.122,Coat_Roughness=.127)
    clear=s.node('BsdfTransparent',(.951,.983,.981))
    s.out(out,'Surface',s.node('MixShader',.38,clear.outputs[0],g.outputs[0]).outputs[0])
    return glass

def rebuild(shot,slide,folder):
    original=next(o for o in slide.children_recursive if o.type=='MESH')
    pieces={}
    metal=surface('Runner • aged brass',(.362,.187,.059),.77)
    tab=surface('Screw • gunmetal',(.069,.056,.043),.79)
    frame=surface('Runner • walnut',(.143,.061,.026))
    ivory=(.628,.508,.332)
    edge=surface('Celluloid • edge',(.448,.306,.159))
    ink=surface('Vermilion index',(.59,.009,.004))
    def block(name,left,right,lower,upper,base,high,mat,rounding,face=None,screw=False):
        # 部材寸法の単位は支給モデル空間のmm。上面以外に目盛りは割り当てない。
        if getattr(shot,'fasten',False):
            # 世界座標約94mでの量子化幅を残しながら、全接合の余裕を10µm以下へ。
            if name.startswith('lip '):lower,upper=(6.53,8.744)if lower>0 else(-8.744,-6.53)
            if name.startswith('stop '):
                shift=-.044 if left>0 else .044
                left+=shift
                right+=shift
            if name.startswith('bridge '):lower,upper=-8.764,8.764
            if name.startswith('pin '):base=7.266
            if name.startswith('cheek '):base=7.006
            if name.startswith('shoe '):high=7.
            if name.startswith('rivet '):base=11.476
            if name=='window' or name.startswith('bezel '):lower,upper=-19.054,19.054
            if name=='moving':base=1.576
            if name=='hairline':high=8.204
        if screw:
            outline=[((left+right)*.5+(right-left)*.5*cos(i*pi/12),
                      (lower+upper)*.5+(upper-lower)*.5*sin(i*pi/12))for i in range(24)]
        else:
            outline=[(left,lower),(right,lower),(right,upper),(left,upper)]
        count=len(outline)
        mesh=bpy.data.meshes.new(name)
        verts=[(x*.001,y*.001,z*.001)for z in [base,high]for x,y in outline]
        loops=[tuple(reversed(range(count))),tuple(range(count,2*count))]
        for i in range(count):
            j=(i+1)%count
            loops.append((i,j,j+count,i+count))
        mesh.from_pydata(verts,[],loops)
        mesh.materials.append(mat)
        if face is not None:
            mesh.materials.append(face)
            mesh.polygons[1].material_index=1
        if not pieces:
            obj=original
            obj.data=mesh
            obj.matrix_parent_inverse=Matrix.Identity(4)
            obj.matrix_basis=Matrix.Identity(4)
        else:
            obj=bpy.data.objects.new(name,mesh)
            shot.study.props.objects.link(obj)
            obj.parent=slide
        pieces[name]=obj
        if rounding:
            craft.bevel(obj,width=rounding*.001,segments=3)
            obj.modifiers['craft_bevel'].material=0
        return obj
    for side,letter in [(1,'A'),(-1,'D')]:
        def limits(lo,hi):return (lo,hi)if side>0 else(-hi,-lo)
        label='fixed'+letter
        block(label,-140,140,*limits(8.75,21),0.,7.,edge,.27,surface(letter,ivory,0.,label))
        block('lip '+letter,-139.93,139.93,*limits(6.53,8.72),.12,1.57,frame,.126)
        for k in (-1,1):
            x=144.05*k
            block('stop '+letter+str(k),x-4.,x+4.,*limits(8.77,21),0.,7.26,metal,.43)
            block('pin '+letter+str(k),x-1.48,x+1.48,*limits(13.39,16.35),7.29,7.85,tab,.115,screw=True)
        block('cheek '+letter,-37.,-3.,*limits(19.06,24.51),7.04,11.47,metal,.462)
        block('shoe '+letter,-36.84,-3.16,*limits(21.26,24.34),.68,7.01,metal,.314)
        for k in (-1,1):
            x=-20.+12.8*k
            block('rivet '+letter+str(k),x-1.37,x+1.37,*limits(20.29,23.03),11.51,12.03,tab,.164,screw=True)
    block('moving',-131.,159.,-7.92,7.92,1.60,6.92,edge,.214,
          surface('B and C',(.659,.514,.352),0.,'moving'))
    for k in (-1,1):
        x=144.05*k
        block('bridge '+str(k),x-3.88,x+3.88,-8.74,8.74,.07,1.53,metal,.221)
        u=-20.+16.04*k
        block('bezel '+str(k),u-.9,u+.9,-19.02,19.02,7.94,10.52,metal,.245)
    block('window',-35.1,-4.9,-19.02,19.02,8.21,9.92,runner(),.163)
    block('hairline',-20.225,-19.775,-18.86,18.86,8.137,8.18,ink,0.)
    shot.office.update()
    dg=shot.office.depsgraph
    data={}
    geometry={}
    for key,obj in pieces.items():
        o=obj.evaluated_get(dg)
        p=np.ascontiguousarray(coords(o.data,o.matrix_world),'d')
        t=faces(o.data)
        zone=Surface(key,np.arange(len(t)))
        zone.refresh(p,t)
        data[key]=zone
        geometry[key]=coords(o.data,slide.matrix_world.inverted()@o.matrix_world)
        geometry[key+'_tri']=t
    clearance={}
    for i,j in combinations(data,2):
        hits,d=data[i].pair(data[j],.5)
        clearance[i+'/'+j]={'mm':float(d[0]*1000),'hits':int(hits)}
    np.savez(folder/'parts.npz',**geometry)
    dump(folder/'parts.json',dict(pieces=list(pieces),pairs=clearance,scale=list(slide.scale)))
    print('VERIFIED rule',len(pieces),len(clearance),min(v['mm']for v in clearance.values()),[k for k,v in clearance.items()if v['hits']],flush=True)
    assert not any(v['hits'] for v in clearance.values())
