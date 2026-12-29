"""原寸板を上書きせずv5の自動検出点と代表コマを見渡す。"""
from timeline import *
import numpy as np
import cv2

def contact(target,frames,cols,width=368):
    images=[]
    for label,path in frames:
        frame=cv2.resize(get(path),(width,round(width*9/16)),interpolation=cv2.INTER_AREA)
        banner=np.full((25,width,3),19,'uint8')
        cv2.putText(banner,label,(6,17),cv2.FONT_HERSHEY_SIMPLEX,.48,(174,205,229),1,cv2.LINE_AA)
        images.append(np.vstack([banner,frame]))
    while len(images)%cols:images.append(np.zeros_like(images[0]))
    result=np.vstack([np.hstack(images[k:k+cols]) for k in range(0,len(images),cols)])
    target.parent.mkdir(exist_ok=True,parents=True)
    cv2.imwrite(str(target),result,[cv2.IMWRITE_JPEG_QUALITY,93])

if __name__=='__main__':
    target=OUT/'baseline'
    contact(target/'flags.jpg',[(f'G{f} / S02 F{f-360}',plate(2,f-360))
         for f in [571,572,573,574,575,576,692,699,700,707,708,709,715,716,717,718]],4,339)
    cells=[(1,83),(1,153),(1,211),(1,341),(2,125),(2,228),(2,451),(2,643),
           (3,36),(3,80),(3,190),(3,295),(4,120),(4,231),(4,326),(4,500),
           (5,66),(5,134),(5,178),(5,225),(6,75),(6,132),(6,190),(6,294),
           (7,59),(7,214),(7,345),(7,467)]
    contact(target/'arc.jpg',[(f'S{s:02} F{f}',plate(s,f)) for s,f in cells],4,320)
