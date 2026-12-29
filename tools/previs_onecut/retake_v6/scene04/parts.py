"""組立後の通り溝とカーソルの断面・マクロ・本編の同条件比較。"""
from compare import ROOT,Image,ImageDraw,np,json,sys,compare
from tailoring_review import slice_mesh
def section(take):
    folder=ROOT/take
    parts=np.load(folder/'parts.npz')
    info=json.loads((folder/'parts.json').read_text())
    factor=info['scale'][0]
    keys=info['pieces']
    clear=info['pairs']
    board=Image.new('RGB',(1430,1060),'#121c26')
    draw=ImageDraw.Draw(board)
    draw.text((44,24),f"Slide rule    /    {len(keys)} parts,   {len(clear)} pair tests,   {sum(e['hits'] for e in clear.values())} intersections",font_size=23)
    for i,(name,hue) in enumerate([('Scale','#efce9e'),('Slider','#dfa373'),('Stop and frame','#c89142'),('Tongue','#90634d'),('Glass','#67d2da'),('Index','#e34234')]):
        draw.text((42+220*i,70),name,fill=hue,font_size=18)
    for i,(axis,level)in enumerate([(0,-20.01),(0,145.39),(1,-.14)]):
        x0,y0=710,388+293*i
        scale=17.
        draw.line([45,y0,1380,y0],fill='#4f6172')
        plane='x'if not axis else'y'
        draw.text((41,y0-265),f'{plane} = {level*factor:.2f} mm   /   grid 5 mm',font_size=18)
        for t in range(-7,8):
            x=round(x0+t*5*scale)
            draw.line((x,y0-226,x,y0),fill='#243442')
        for t in range(1,3):
            y=y0-t*5*scale
            draw.line((45,y,1380,y),fill='#243442')
        for name in keys:
            p=parts[name]*1000.
            t=parts[name+'_tri']
            lines=slice_mesh(p,t,axis,level)
            color=('#efce9e'if name.startswith('fixed') else '#dfa373'if name=='moving'else
                   '#90634d'if name.startswith('lip')else'#67d2da'if name=='window'else
                   '#e34234'if name=='hairline'else'#c89142')
            center=x0+(20.01*factor*scale if axis else 0)
            for a,b in lines*[factor*scale,-factor*scale]+[center,y0]:
                draw.line([tuple(a),tuple(b)],fill=color,width=2)
        draw.text((41,y0+8),['Cursor and rails','End fittings and channel','Cross bars, glass and red hairline'][i],font_size=16)
    board.save(folder/'parts.png')
    a=Image.open(ROOT/'walnut05/frames/0120.png').convert('RGB')
    b=Image.open(folder/'frames/0120.png').convert('RGB')
    detail=Image.new('RGB',(1500,556),'#1b2025')
    for i,img in enumerate([a,b]):
        detail.paste(img.crop((57,620,432,688)).resize((1500,272),Image.Resampling.NEAREST),(0,284*i))
    detail.save(folder/'slide.png')

if __name__=='__main__':
    take=sys.argv[1]
    compare('rulercontrol',take,'bench:120','bench-')
    compare('walnut05',take,'frames:120,230,325')
    section(take)
