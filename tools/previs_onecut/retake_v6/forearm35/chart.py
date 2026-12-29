"""同一投影で三角面を重ね、走査線に沿う両側の輪郭を比較する。"""
from PIL import Image, ImageDraw, ImageFont
from curves import path, base, faces, ids, project, matrix, sys, np


def mesh(xy, origin, scale):
    img = Image.new("L", (400, 450))
    pen = ImageDraw.Draw(img)
    p = np.rint((xy-origin)*scale).astype(int)
    for tri in p[faces].reshape(-1,6).tolist():
        pen.polygon(tri, fill=255)
    return img


def chart(label):
    dest = base/'forearm35'/label
    result = Image.new('RGB', (1200, 1940), '#111b2c')
    pen = ImageDraw.Draw(result)
    font = ImageFont.truetype('/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc', 16)
    for i,(k,origin,scale) in enumerate([(655,(290,45),2.1),(685,(258,305),3.3),
                                        (675,(0,0),2.),(687,(0,0),3.4)]):
        masks=[]
        for j,src in enumerate([path/'final',dest]):
            q = np.load(src/f'{k}.npz')['q']
            xy = project(q,matrix(k))
            if i>1 and j==0:
                origin=xy[ids].min(0)-5
                scale=min(np.array([380,430])/np.ptp(xy[ids],axis=0))
            mask = mesh(xy,origin,scale)
            masks.append(mask)
            result.paste('#cadae9',(400*j,485*i+35,400*j+400,485*i+485),mask)
        change = np.asarray(masks[1]).astype(int)-np.asarray(masks[0])
        picture = np.full((*change.shape,3),[17,27,44],np.uint8)
        picture[np.asarray(masks[0])>0] = [71,84,110]
        picture[change>0] = [97,230,202]
        picture[change<0] = [248,152,90]
        result.paste(Image.fromarray(picture),(800,i*485+35))
        for j,text in enumerate(['inside23g', 'forearm35 / '+label, '橙が補正前のみ、緑が補正後のみ']):
            pen.text((400*j+12,485*i+8),f'F{k}   {text}',font=font)
    result.save(dest/'contours.png')




def sides(label):
    # 手関節から肘への方向を縦にそろえる。左は柄に沿う横軸、右は直交方向。
    dest = base/'forearm35'/label
    result = Image.new('RGB',(1600,970),'#111b2c')
    pen = ImageDraw.Draw(result)
    font = ImageFont.truetype('/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc',16)
    for i,k in enumerate((655,685)):
        shoulder, elbow, wrist = np.load(path/f'{k}.npz')['joints']
        axis = elbow-wrist
        axis /= np.linalg.norm(axis)
        transverse = np.cross(axis,[1,0,0])
        transverse /= np.linalg.norm(transverse)
        for j,h in enumerate((np.cross(transverse,axis),transverse)):
            transform = np.stack([h,axis],axis=1)
            for n,src in enumerate((path/'final',dest)):
                xy=(np.load(src/f'{k}.npz')['q']-wrist)@transform
                mask=mesh(xy,(-200,-192),1.)
                x,y=j*800+n*400,i*485
                result.paste('#cadae9',(x,y+35,x+400,y+485),mask)
                title=['柄の方向','直交方向'][j]
                name=['inside23g','forearm35'][n]
                pen.text((x+10,y+8),f'F{k}　{title}　{name}',font=font)
                pen.line((x+200,y+227,x+200,y+227+np.linalg.norm(elbow-wrist)),fill='#74a3ba')
                pen.line((x+15,y+445,x+65,y+445),fill='white',width=2)
                pen.text((x+15,y+451),'50mm',font=font)
    result.save(dest/'sides.png')


if __name__ == "__main__":
    chart(sys.argv[1])
    sides(sys.argv[1])
