from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02/inside23qa'
d=sys.argv[1]
result=Image.new('RGB',(1260,550),(16,22,33))
draw=ImageDraw.Draw(result)
for a,k in enumerate((655,675,685,687)):
    for j,item in enumerate(('old',d)):
        g=np.load(base/item/f'view{k}.npz')
        hit=g['hits']
        rgb=np.full((*hit.shape,3),[16,22,33],np.uint8)
        x,y,z=g['xyz'][hit].transpose(2,0,1)
        use=hit>=0
        rgb[use]=[162,181,204]
        rgb[use&(z<42)&(y<0)]=[44,174,160]
        rgb[use&g['terminal'][hit]]=[246,132,64]
        rgb[use&g['thumb'][hit]]=[224,204,102]
        rgb[use&g['nail'][hit]]=[220,40,30]
        pic=Image.fromarray(rgb)
        pos=(5+315*a,22+267*j)
        draw.text((pos[0],pos[1]-19),f'{item}   F{k}',fill='white')
        result.paste(pic.resize((pic.width*2,pic.height*2),0),pos)
result.save(base/d/'visibility.png')
