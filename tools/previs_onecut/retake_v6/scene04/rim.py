"""支持ループ、細分のみ外した対照、初回の三面比較。"""
from compare import ROOT,Image,ImageDraw,np,json
out=ROOT/'walnut04'
takes=['walnut02','walnut03','walnut04']
sheet=Image.new('RGB',(1224,1020),(25,25,25))
doc={}
for i,take in enumerate(takes):
    pic=Image.open(ROOT/take/'frames/0120.png').convert('RGB')
    crop=pic.crop((113,496,215,521))
    sheet.paste(crop.resize((1224,300),Image.Resampling.LANCZOS),(0,i*312+12))
    ImageDraw.Draw(sheet).text((5,i*312),take,font_size=11)
    column=np.asarray(pic,dtype='f')[509:522,145:178,0]
    # 口縁の手前側、底に一番近い輝度勾配の山の位置と、列毎の二次差分。
    lum=column[5:,:]
    grad=lum[:-2]-lum[2:]
    dark=np.argmin(lum,axis=0)+514
    doc[take]=dict(inner_edge_y=dark.tolist(),edge_mean_column_curvature=float(np.abs(np.diff(lum,2,axis=1)).mean()),
                   largest_horizontal_jump=float(np.max(np.abs(np.diff(lum,axis=1)))))
    sheet.paste(pic.crop((93,498,229,526)).resize((408,84)),(408*i,936))
sheet.save(out/'lip.png')
(out/'lip.json').write_text(json.dumps(doc,indent=2))
print(doc)
