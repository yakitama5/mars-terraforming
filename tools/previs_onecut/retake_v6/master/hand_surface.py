"""I07i指摘の固定ROI。手の甲と爪の境界、指関節と文字のエッジを避けて測る。"""
from timeline import *
import numpy as np

# 先に旧カットで測定位置を固定し、新旧の露光を並べる。
AREAS=[
 ('anchor',270,'index',(631,504,23,31),(644,388,22,30)),
 ('anchor',270,'middle',(879,557,24,31),(875,445,24,31)),
 ('anchor',270,'ring',(1047,496,19,25),(1057,403,20,24)),
 ('lift',307,'writing',(604,414,28,21),(523,296,26,26)),
 ('anchor',290,'index_side',(715,430,27,29),(771,506,24,24)),
 ('anchor',290,'middle_side',(942,352,20,21),(984,483,17,19)),
 ('anchor',307,'index_side',(715,430,27,29),(771,506,24,24)),
 ('anchor',307,'middle_side',(942,352,20,21),(984,483,17,19))]

def swatch(path,first,second):
    assert read(path.with_suffix('.json'))['sha256']==sha(path)
    img=cv2.imread(str(path));assert img.shape==(720,1280,3)
    y=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)
    lab=cv2.cvtColor(img.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
    fine=y-cv2.GaussianBlur(y,(0,0),1.38)
    medium=cv2.GaussianBlur(y,(0,0),1.38)-cv2.GaussianBlur(y,(0,0),4.7)
    def sample(rect):
        x,j,a,b=rect
        v,u=np.ogrid[:720,:1280]
        mask=((u-x)/a)**2+((v-j)/b)**2<1
        l,r,yellow=lab[mask].mean(0).tolist()
        stats=dict(ellipse=rect,pixels=int(mask.sum()),L=l,a=r,b=yellow,
            fine=float(fine[mask].std()),medium=float(medium[mask].std()),
            rgb=img[mask].mean(0)[::-1].tolist())
        cv2.ellipse(img,(x,j),(a,b),0.,0.,360.,(177,246,45),1,cv2.LINE_AA)
        return stats
    result=[sample(k)for k in (first,second)]
    x,y0=(np.array([first,second])[:,:2].mean(0)).astype(int)
    return dict(file=str(path.relative_to(BASE)),sha=sha(path),regions=result,
        Ldiff=result[0]['L']-result[1]['L']),img[y0-147:y0+147,x-123:x+123]

def report(names):
    dest=OUT/'master_tests'/('hands_'+names[-1]);dest.mkdir(exist_ok=True)
    marks=[];data=[]
    for view,k,finger,a,b in AREAS:
        row=[]; proof={}
        for n in names:
            path=OUT/f'scene04/{n}/{view}/{k:04d}.png'
            record,img=swatch(path,a,b)
            proof[n]=record
            row.append(img)
            print(n,k,finger,*[round(x,2)for x in (record['Ldiff'],record['regions'][0]['fine'],record['regions'][1]['fine'])])
        marks.append(np.hstack(row))
        data.append(dict(view=view,frame=k,area=finger,stats=proof))
    assert cv2.imwrite(str(dest/'locations.png'),np.vstack(marks))
    dump(dest/'color.json',data)

if __name__=='__main__':report(sys.argv[1:])
