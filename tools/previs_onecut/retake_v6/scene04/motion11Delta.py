from motion10Review import *
import sys
def read(k):
 return {r['f']:r for r in json.loads((ROOT/k/'report.json').read_text())}
def compare(k):
 rows=read(k)
 out={}
 for name in ('Head','L_Upperarm','R_Upperarm'):
    x=np.array([t for t in rows if 130<=t<=140])
    y=np.array([rows[t]['arms'][name][0][2] for t in x])*1000
    out[name]=dict(half=float(np.interp((y[0]+y[-1])*.5,y,x)),delta=y[-1]-y[0],offsets=[round(v-y[0],3)for t,v in zip(x,y)if t%1==0])
 print(k,out)
 print('issues',[(t,r['issues'])for t,r in rows.items() if r['issues']][:4])
 for t in (270,282,290,307,310,312,315,316,318,320,325,328,330,333,340):
    r=rows[t]
    print(t,*[round(r['d']['L'+n+'/ruler'],3) for n in ['Index','Mid']],round(r['pads']['Thumb3'],3))
 for f in (130,134,138,144,150):
    mesh=np.load(ROOT/'motion11/face.npz')
    uv={'uv':mesh['uv'].reshape(-1,2),'ids':mesh['tri'].ravel()}
    p=np.load(ROOT/k/f'{32*f:07}.npz')['xyz']
    eye=[]
    for u in (.564,.6091):
        q=uv['uv']-[u,.837]
        M=np.column_stack([q,np.ones(len(q))])
        use=np.linalg.norm(q,axis=1)<.004
        uvw=np.linalg.lstsq(M[use],p[uv['ids'][use]],rcond=None)[0]
        eye.append(uvw)
    e=np.mean(eye,axis=0)
    n=np.cross(e[0],e[1])
    n/=np.linalg.norm(n)
    if n[0]>0:n*=-1.
    print(f,'eye',e[2].round(4),'normal',n.round(3))
 return out
if __name__=='__main__':
 for k in sys.argv[1:]:compare(k)
