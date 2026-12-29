"""支給された、長さ455.6mmの定規に実寸440mmの目盛りとインチ目盛りを刻む。"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene04'

def etch():
    from graduation import FONT,Image,ImageDraw,ImageFont
    w,h=9112,1018
    im=Image.new('L',(w,h),0)
    for metric in (True,False):
        line=Image.new('L',(w,h),0)
        d=ImageDraw.Draw(line)
        unit=1. if metric else 25.4/16
        n=440 if metric else 272
        major=10 if metric else 16
        medium=major//2
        origin=(455.6-unit*n)*.5
        for i in range(n+1):
            x=(origin+unit*i)*20.
            size,width=(12.4,.42) if i%major==0 else (8.3,.33) if i%medium==0 else (6.1,.28) if not metric and i%4==0 else (4.7,.235)
            d.line((round(x),7,round(x),round(size*20)),width=round(width*20),fill=255)
            if i%major==0:
                d.text((round(x),round(16.2*20)),str(i//major),font=ImageFont.truetype(FONT,111),anchor='mm',fill=255)
        if not metric:line=line.transpose(Image.Transpose.ROTATE_180)
        from PIL import ImageChops
        im=ImageChops.lighter(im,line)
    im.save(ROOT/'ruler_stamp.png')

def install(shot):
    import bpy
    from materials import Shader
    from workshop import drive
    ob=next(o for o in shot.sc.objects['WS_Forma_BrassRuler'].children_recursive if o.type=='MESH')
    s=Shader(ob.active_material.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    u=s.node('TexCoord').outputs['Generated']
    x,y,z=s.node('SeparateXYZ',u).outputs
    r=s.node('CombineXYZ',y,s.calc('SUBTRACT',1.,x),0.).outputs[0]
    top=s.range(z,.994,.999)
    img=bpy.data.images.load(str(ROOT/'ruler_stamp.png'))
    img.colorspace_settings.name='Non-Color'
    imprint=s.node('TexImage',r,image=img,extension='CLIP',interpolation='Linear').outputs[0]
    wear=s.noise(s.vec('MULTIPLY',u,(2.,11.,.24)),6.,5,.63)
    grain=s.noise(s.vec('MULTIPLY',u,(13.,8.,1.)),48.,3,.47)
    mask=s.mul(s.mul(top,imprint),s.range(grain,.24,.86,1.,.83))
    dist=s.calc('MINIMUM',s.mul(.05092,s.calc('MINIMUM',x,s.calc('SUBTRACT',1.,x))),s.mul(.4556,s.calc('MINIMUM',y,s.calc('SUBTRACT',1.,y))))
    worn=s.mul(s.range(dist,.0002,.004,1.,.0),s.range(wear,.252,.712,.15,1.))
    mid=s.mix(worn,drive(p,'Base Color'),(.64,.384,.113))
    tint=s.mix(mask,mid,(.009,.005,.002))
    rough=s.add(s.range(wear,.26,.71,.263,.461),s.add(s.mul(.195,mask),s.mul(-.128,worn)))
    bump=s.node('Bump',invert=True)
    s.set(bump,Height=s.add(mask,s.mul(.093,grain)),Strength=.416,Distance=.000119)
    if p.inputs['Normal'].is_linked:s.set(bump,Normal=drive(p,'Normal'))
    s.set(p,Base_Color=tint,Roughness=rough,Metallic=s.range(mask,.02,.95,.778,.136),Normal=bump.outputs[0])
if __name__=='__main__':etch()
