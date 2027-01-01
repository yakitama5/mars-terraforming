"""雲の切れ目の反射、月側の輪郭と波の照り返し。"""
import bpy
import stage as s


def receiver(name,items):
    collection = bpy.data.collections.new(name)
    for part in items:
        if part.type in ('MESH','FONT','CURVE'):
            collection.objects.link(part)
    return collection


def bounce(root,watch):
    dial = receiver("Sky • astrolabe",[k for k in watch.grip.root.children_recursive
                         if k not in (watch.grip.lower,watch.grip.upper)
                         and k.parent not in (watch.grip.upper,watch.grip.lower)])
    coat = receiver("Watch • moon",[watch.actor.body, *watch.grip.upper.children_recursive,
                                  *watch.grip.lower.children_recursive])
    wet = receiver("Wake • timber",[k for k in root.children if k.name.startswith(
             ("Quarterdeck","Stern stair","Lantern rail","Baluster","Mooring","Hatch","Pinrail"))])
    # 暗部は階段や支柱を追える明るさに留める。左手を返すときに空が指先に映る。
    aft=receiver("Wake • aftercastle",[k for k in root.children_recursive if k.name.startswith(
            ("Screen •","Spar","Nau • shell","Stern stair","Quarterdeck","Mooring • seize"))])
    hand=receiver("Watch • nearer hand",watch.grip.lower.children_recursive)
    for group,name,color,power,pos,target,span in (
            (aft,"Moonlight • aft",(.594,.767,1.),34.5,(-8.96,-2.317,6.426),(-10.323,-.26,4.936),(1.09,2.432)),
            (aft,"Lantern • aft",(1.,.527,.284),5.98,(-8.328,-.632,4.867),(-10.187,-.337,4.751),(.37,.53)),
            (hand,"Moonlight • scale",(.814,.91,1.),6.1,(-6.744,-1.391,5.393),(-5.876,-.948,4.799),(.81,1.33))):
        fill=s.light(name,'AREA',color,power,pos,target,span)
        fill.parent=root
        fill.light_linking.receiver_collection=group
        fill.visible_transmission=False
    # 眼球は肌から独立した曲面。角膜の薄い水膜に波と船尾灯が返る。
    eyes = [obj for obj in watch.actor.face.root.children if obj.name.startswith("Sclera")]
    cornea = receiver("Watch • cornea",eyes)
    for eye in eyes:
        bs=next(n for n in eye.data.materials[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        bs.inputs['Coat Weight'].default_value=.148
        bs.inputs['Coat Roughness'].default_value=.12
        bs.inputs['Specular IOR Level'].default_value=.183
    for name,xyz,color,power,span in [
            ("Moonlight • eye",(-4.81,-2.04,5.29),(.662,.789,1.),18.7,(.587,.184)),
            ("Lantern • eye",(-7.992,-.622,4.868),(1.,.617,.247),9.6,(.117,.173)),
            ("Lantern • return",(-6.37,-.058,4.943),(1.,.547,.286),1.31,(.367,.135))]:
        glint=s.light(name,"AREA",color,power,xyz,(-5.938,-.94,4.849),span)
        glint.parent=root
        glint.light_linking.receiver_collection=cornea
        glint.visible_transmission=False
    for group,name,power,pos,span,color in [
        (dial,"Brass • reflected horizon",76.,(-4.41,-.11,5.14),(2.84,1.48),(.857,.91,1.)),
        (dial,"Brass • silver line",62.,(-6.019,.69,5.02),(.41,1.8),(.693,.834,1.)),
        (dial,"Brass • sky",118.,(-5.25,1.33,6.252),(1.83,2.33),(.635,.77,1.)),
        (dial,"Brass • glancing",23.,(-4.749,-.902,5.432),(.95,1.24),(.883,.94,1.)),
        (dial,"Brass • crest",94.,(-4.36,-3.,6.64),(2.94,1.62),(.775,.907,1.)),
        (coat,"Moonlight • rim",112.,(-6.966,-2.04,5.89),(.48,1.17),(.621,.812,1.)),
        (coat,"Moonlight • key",43.,(-4.712,-2.563,5.856),(.93,1.23),(.773,.884,1.)),
        (coat,"Moonlight • far sleeve",16.,(-5.82,-2.39,4.85),(.17,1.82),(.63,.772,1.)),
        (coat,"Moonlight • sea",17.,(-4.976,.671,5.168),(1.47,2.71),(.491,.64,1.)),
        (wet,"Planks • sea",379.,(-7.58,-2.99,5.74),(1.36,3.448),(.547,.748,1.)),
        (wet,"Planks • rivulets",417.,(-8.328,.548,5.612),(2.852,.799),(.615,.784,1.))]:
        at = (-5.94,-1.214,4.83) if group!=wet else (-6.21,-.428,3.67)
        power *= .242 if group==dial else .123 if group==wet else .737
        lamp = s.light(name,"AREA",color,power,pos,at,span)
        lamp.parent = root
        lamp.light_linking.receiver_collection = group
        if group!=coat:
            lamp.data.diffuse_factor = .17
    # 同じ低い船尾灯が照らす狭い領域。頬、濡れた板と真鍮に返る方向を分ける。
    for group,name,power,pos,span,col in [
        (coat,"Lantern • skin",46.,(-7.94,-.694,4.871),(.46,.64),(1.,.441,.179)),
        (coat,"Lantern • rail bounce",5.53,(-6.59,.14,4.916),(.57,.78),(1.,.517,.276)),
        (dial,"Lantern • brass",10.19,(-5.81,.413,5.09),(.294,.917),(1.,.577,.209)),
        (dial,"Lantern • brass on turn",5.21,(-6.81,-.847,4.93),(.42,.393),(1.,.454,.12)),
        (wet,"Lantern • planks",64.,(-7.903,-.64,4.907),(.18,.34),(1.,.492,.184))]:
        at=(-5.977,-1.14,4.799) if group!=wet else (-6.04,-.411,3.49)
        lamp=s.light(name,"AREA",col,power,pos,at,span)
        lamp.parent=root
        lamp.light_linking.receiver_collection=group
        lamp.visible_transmission=False
