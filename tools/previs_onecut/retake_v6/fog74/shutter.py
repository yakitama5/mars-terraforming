"""F381 の手前側だけを通過した時点で、奥の水束がどれだけ誤って混じるかを測る。"""
from probe import l,src,np,cv2,layers,out

row=l.read(src/'frames/0381.json')
pose=l.shutter.exposure(row,381-l.cut.SHIFT)
def cover(u):
    return u*(.422+.578*np.minimum(1.,u*2.53))

def near(t):
    r=pose(t)
    mask,z=layers(r,1280,720,offset=t)
    old=cover(cv2.GaussianBlur(mask,(5,5),.78))
    z=np.where(mask>0,z,cv2.erode(z,np.ones((5,5),'u1')))
    a=(old*(z<24.))[425:458,865:925]
    mask,z=layers(r,2560,1440,offset=t)
    kernel=cv2.getGaussianKernel(14,2*1.13,cv2.CV_32F)
    def aperture(arr):
        crop=arr[844:922,1724:1856]
        return cv2.sepFilter2D(crop,-1,kernel,kernel)[7::2,7::2][:33,:60]
    total=aperture(mask)
    b=aperture(mask*(z<24.))*(.422+.578*np.minimum(1.,total*2.53))
    return np.stack((a,b))

series=np.stack([near(t) for t in np.linspace(-.25,.25,13)])
for index in (0,1):
    a=series[:,index]
    d=abs(np.diff(a,axis=0))
    print(index,'center 878,437',a[:,12,13].round(4).tolist())
    print('abs increment mean, p99, peak',float(d.mean()),float(np.quantile(d,.99)),float(d.max()))
np.save(out/'time.npy',series)
