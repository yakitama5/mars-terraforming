"""船を見分ける船尾楼の大灯籠。船員が近くで使う手摺の小さな灯とは分ける。"""
import math
from mathutils import Vector
import craft as c
import stage as s
from sea.moonlight import receiver

BASE = Vector((-15.339,.0,8.787))
GOLD = (1.,.412,.101)
SCALE = .6
BURNER = Vector((-.007,.0,.738))


def panes():
    glass,bs,p = s.pigment("Beacon • smoke glass",(.183,.061,.013),.257,.31)
    wriggle = s.noise(glass,p,7.1,4.6,.557,.347)
    s.bump(glass,bs,wriggle,.017,.29)
    z = s.channel(glass,"SeparateXYZ",s.node(glass,"TexCoord").outputs["Generated"],port=2)
    field = s.mathnode(glass,"ADD",z,s.mathnode(glass,"MULTIPLY_ADD",wriggle,.265,-.124))
    heat = s.ramp(glass,field,[(0.,(.257,.021,.003)),(.211,(.822,.234,.043)),
                 (.46,(1.,.526,.183)),(.68,(.959,.343,.085)),(1.,(.327,.076,.008))])
    s.feed(glass,bs,"Emission Color",heat)
    s.feed(glass,bs,"Emission Strength",6.52)
    glass.cycles.emission_sampling="NONE"
    return glass


def build(root,water):
    bronze = c.aging("Beacon • ancient gilt",dark=.871,rough=.36)
    frame = c.aging("Beacon • iron",dark=.133,rough=.49)
    housing = s.obj("Beacon • stern rail",parent=root)
    housing.location = BASE
    # 甲板から見上げる標識灯。座を船尾楼の彫り物に残して高さ1 m、最大径65 cmにする。
    housing.scale = (SCALE,)*3
    glass = panes()
    # 八角形のケースに細い縦桟を立てる。船尾飾りの中央の紋章に臍を通す。
    def flange(z,h,r,t,mat=frame,n=8):
        lip = min(.014,.18*(h-z),r*.15,t*.15)
        inner = .296 if .41<z<1. else .003
        profile = [(z,inner),(z,r-lip),(z+lip,r),(h-lip,t),(h,t-lip),(h,inner)]
        return c.lathe("Beacon • flange",profile,mat,housing,n)
    flange(-.137,.184,.124,.107)
    flange(.081,.164,.146,.162,bronze)
    flange(.162,.242,.162,.383)
    flange(.241,.304,.395,.36,bronze)
    light=flange(.294,1.138,.324,.461,glass)
    light.name = "Beacon • light"
    light.visible_shadow=False
    for j in range(8):
        theta = j*math.pi/4.
        a,b=math.cos(theta),math.sin(theta)
        c.rod("Beacon • post",(.334*a,.334*b,.29),(.474*a,.474*b,1.157),.028,frame,housing,.038,8)
    flange(.473,.512,.372,.384)
    flange(.924,.964,.456,.463)
    flange(1.117,1.193,.49,.517,bronze)
    flange(1.182,1.232,.539,.539)
    flange(1.231,1.312,.542,.318)
    flange(1.312,1.453,.318,.124)
    flange(1.45,1.493,.142,.148,bronze)
    flange(1.48,1.676,.132,.009)
    for side in (-1.,1.):
        top=BASE+Vector((.0,side*1.73,-.572))
        high=BASE+Vector((.0,side*1.73,-.168))
        c.rod("Beacon • finial",top,high,.123,bronze,root,.031)
    # 船尾の彫り物と航跡に光を分けて返す。水は変位した水面の法線で反射する。
    lantern = s.light("Beacon • case",'POINT',GOLD,43.2,BURNER,(.0,.0,.0))
    lantern.parent = housing
    lantern.data.shadow_soft_size = .148
    lamp = s.light("Beacon • sea",'POINT',GOLD,31.62,(-.08,.0,.729),(.0,.0,.0))
    lamp.parent = housing
    lamp.data.shadow_soft_size = .246
    lamp.data.diffuse_factor = .0
    lamp.light_linking.receiver_collection = receiver("Beacon • sea reflection",[water])
    # 船尾楼の窓の反射は標識灯の下、舵の後ろから始まる。
    window = s.light("Beacon • windows",'AREA',(1.,.436,.213),13.4,
                     (-15.615,.63,5.912),(-17.29,5.738,.0),(.427,1.28))
    window.parent = root
    window.light_linking.receiver_collection = lamp.light_linking.receiver_collection
    transom = s.light("Beacon • amber on transom",'AREA',(1.,.461,.192),12.7,
                      (-15.68,1.18,2.94),(-16.6,4.84,.0),(.387,1.32))
    transom.parent=root
    transom.light_linking.receiver_collection=lamp.light_linking.receiver_collection
    # 俯角が増して水面の鏡像が画面を出ても、高い波頭と舵の泡には窓からの光が届く。
    edge=s.light("Beacon • foam",'SPOT',(1.,.358,.158),174.,
                 (-16.22,1.19,3.891),(-16.33,1.59,.412))
    edge.parent=root
    edge.data.shadow_soft_size=.384
    edge.data.spot_size=math.radians(63.)
    edge.data.spot_blend=.942
    edge.data.specular_factor=.0
    edge.visible_glossy=False
    edge.light_linking.receiver_collection=lamp.light_linking.receiver_collection
    # 船尾の低い窓から泡と舵の後流だけに当たる光。鏡像が画角から抜けた後も
    # 洗われた峰が短く色づく。波の向きや画面上の位置で光を移動させない。
    wash=s.light("Cabin • return on swell","SPOT",(1.,.472,.214),192.,
                 (-15.71,1.52,3.436),(-16.672,3.18,.272))
    wash.parent=root
    wash.data.shadow_soft_size=.419
    wash.data.spot_size=math.radians(84.)
    wash.data.spot_blend=.943
    wash.data.specular_factor=.036
    wash.light_linking.receiver_collection=lamp.light_linking.receiver_collection
    return lantern


def cabin():
    glass,bs,p = s.pigment("Cabin • smoke glass",(.116,.071,.033),.22,.18)
    fog = s.noise(glass,p,5.6,4.,.581)
    s.bump(glass,bs,fog,.012,.27)
    s.feed(glass,bs,"Coat Weight",.51)
    s.feed(glass,bs,"Emission Color",(1.,.357,.077,1.))
    s.feed(glass,bs,"Emission Strength",s.mathnode(glass,"MULTIPLY_ADD",fog,.525,-.047))
    glass.cycles.emission_sampling="NONE"
    return glass


def screen(root,board,post,bronze):
    """船尾楼の上甲板の高欄。手摺越しに上の信号灯を直接見せない。"""
    rail=s.obj("Poop • weather screen",parent=root)
    rail.location=(-10.722,.0,6.743)
    for i in (-1.,1.):
        c.box("Screen • corner",(.0,i*1.416,-.681),(.232,.213,4.218),post,rail,.021)
        c.box("Screen • cap",(.0,i*1.416,1.369),(.298,.286,.145),board,rail,.019)
        c.rod("Screen • finial",(.0,i*1.416,1.437),(.0,i*1.416,1.624),.092,bronze,rail,.044)
        c.rod("Screen • knee",(.0,i*1.416,.792),(.782,i*1.416,-1.05),.074,post,rail,.064)
        c.rod("Screen • top return",(.0,i*1.416,1.318),(-2.314,i*1.91,1.322),.063,post,rail)
    for j in range(6):
        c.box("Screen • board",(.0,.0,.132+.214*j),(.102,2.73,.217),board,rail,.006)
    c.box("Screen • bottom",(.011,.0,.094),(.171,3.131,.164),post,rail,.011)
    c.box("Screen • strake",(.014,.0,-.146),(.246,3.123,.34),board,rail,.017)
    c.box("Screen • beading",(.114,.0,.073),(.041,3.161,.034),bronze,rail,.009)
    for j in range(-3,4):
        c.box("Screen • batten",(.052,.395*j,.689),(.082,.083,1.153),post,rail,.006)
    for offset,symmetry in ((-.032,-1.),(.036,1.)):
        cap=[]
        for j in range(51):
            v=2.*j/50.-1.
            h=1.269+.13*(1.-v*v)+.042*math.cos(7.7*v)
            cap.append((.0,v*1.431,h+offset))
        c.thread("Screen • curved rail",cap,.102 if symmetry<0. else .047,
                 post if symmetry<0. else bronze,rail,2)
