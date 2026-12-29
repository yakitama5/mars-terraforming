"""実三角形の上面図を机に重ね、交差対を赤で表示。"""
from compare import ROOT, Image, ImageDraw, np, json,sys

def top(name):
    folder=ROOT/name
    img=Image.new('RGB',(1580,872),'#101a23')
    draw=ImageDraw.Draw(img)
    tags=['layout_old','layout']
    for i,tag in enumerate(tags):
        x=20+790*i
        z=60
        data=np.load(folder/(tag+'.npz'))
        report=json.loads((folder/(tag+'.json')).read_text())
        draw.text((x,18),('Before','After')[i]+'   /   Table 1900 x 1240 mm     z = 780 mm',font_size=22)
        draw.rectangle((x,z,x+750,z+490),fill='#402f27')
        for k in range(1,19):
            u=x+k*750/19
            draw.line((u,z,u,z+490),fill='#504038')
        for k in range(1,13):
            v=z+490-k*750/19
            draw.line((x,v,x+750,v),fill='#504038')
        names=report['objects']
        colors=['#f9eace','#faab46','#518576','#a9a6ff','#6b99ae','#b27553','#c9b586','#887c69']
        masks={}
        for k,(title,c) in enumerate(zip(names,colors)):
            verts=np.rint((data[title][:,:2]-[-1.38,1.24])*[750/1.90,-750/1.90]).astype(int)
            mask=Image.new('L',(751,491),0)
            painter=ImageDraw.Draw(mask)
            triangles=verts[data[title+'_tri']].reshape((-1,6))
            for points in triangles.tolist():painter.polygon(points,fill=255)
            img.paste(c,(x,z,x+751,z+491),mask)
            masks[title]=mask
            v=z+524+(k%4)*29
            u=x+(k//4)*350
            draw.rectangle((u,v,u+14,v+14),fill=c)
            draw.text((u+25,v-3),f"{title}    z + {abs(names[title]['floor_mm']):.3f} mm",font_size=17)
        for key,value in report['pairs'].items():
            if value['hits']:
                a,b=key.split('/')
                common=np.minimum(np.asarray(masks[a]),np.asarray(masks[b]))
                img.paste('#ff2634',(x,z,x+751,z+491),Image.fromarray(common))
        for k,key in enumerate(['mug/slide','slide/lamp','mug/lamp','mug/dividers','slide/dividers']):
            v=report['pairs'][key]
            draw.text((x,z+655+k*26),f"{key}    {v['mm']:.2f} mm    {v['hits']} triangle intersections",fill='#ff7064' if v['hits'] else '#afdbda',font_size=18)
        print(tag,{k:v['hits'] for k,v in report['pairs'].items() if v['hits']})
    img.save(folder/'top.png')
if __name__=='__main__':top(sys.argv[1])
