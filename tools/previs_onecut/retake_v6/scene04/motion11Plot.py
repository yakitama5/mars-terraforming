"""プロット専用。原画のピクセルには触れない。"""
from PIL import Image,ImageDraw
from motion11Delta import *
key=sys.argv[1]
old=read('motion10')
new=read(key)
iris=json.loads((ROOT/key/'iris.json').read_text())
def draw():
    img=Image.new('RGB',(1520,1200),'#101924')
    d=ImageDraw.Draw(img)
    colors=['#6edecd','#ffb366','#e17ead']
    def panel(j,title,ts,series,lo,hi):
        x=90+752*(j%2)
        y=70+396*(j//2)
        def xy(t,v):
            return x+610*(t-ts[0])/(ts[-1]-ts[0]),y+245*(hi-v)/(hi-lo)
        d.text((x-8,y-43),title,font_size=21)
        for t in np.linspace(ts[0],ts[-1],6):
            u,v=xy(t,lo)
            d.line((u,v,u,y),fill='#354356')
            d.text((u-12,v+10),f'{t:g}',font_size=15)
        for v in np.linspace(lo,hi,6):
            u,w=xy(ts[0],v)
            d.line((u,w,u+610,w),fill='#354356')
            d.text((u-60,w-9),f'{v:.2f}',font_size=15)
        for z,(label,fn)in enumerate(series):
            d.text((x+207*z,y+294),label,fill=colors[z],font_size=16)
            points=[xy(t,fn(t))for t in ts]
            d.line(points,fill=colors[z],width=3)
    face=[f for f in new if 130<=f<=140]
    grip=[f for f in new if 269<=f<=338]
    release=[f for f in new if 307<=f<=333]
    eyes=sorted(int(x)for x in iris[key])
    def up(rows,k,f):
        def z(t):return rows[t]['arms'][k][0][2]
        return 100*(z(f)-z(130))/(z(140)-z(130))
    panel(0,'Rise from F130 to F140   /   %',face,[('Head',lambda f:up(new,'Head',f)),('Shoulder R',lambda f:up(new,'R_Upperarm',f)),('Previous head',lambda f:up(old,'Head',f))],0.,115.)
    panel(1,'Near iris relative to aperture   /   px',eyes,[('Rightward',lambda f:iris[key][str(f)]['L']['offset_px'][0]),('Downward',lambda f:iris[key][str(f)]['L']['offset_px'][1]),('Prior rightward',lambda f:iris['motion10'][str(f)]['L']['offset_px'][0])],-15,10)
    for i,k in enumerate(['Index','Mid','Thumb']):
        panel(2+i,'Left '+k.lower()+'   /   change since F269 in degrees',grip,[(title,lambda f,j=j:new[f]['angles']['L_'+k+str(j)][0]-new[269]['angles']['L_'+k+str(j)][0]) for j,title in enumerate(['Proximal','Second','Distal'],1)],-6.,6.)
    panel(5,'Ruler gap   /   thumb rise since F307.5 in mm',release,[(k,lambda f,k=k:new[f]['d']['L'+k+'/ruler'])for k in ['Index','Mid']]+[('Thumb',lambda f:new[f]['pads']['Thumb3']-new.get(307.5,new[307])['pads']['Thumb3'])],-.2,5.8)
    img.save(ROOT/key/'response.png')
draw()
