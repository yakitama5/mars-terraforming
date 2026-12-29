from motion12Check import *
def change(k):
 for f in [315,318,320,325,330]:
    meshes=[np.load(ROOT/s/f'{32*f:07}.npz')['xyz'] for s in ('motion11',k)]
    print(f)
    for n in ('L_Index3','L_Mid3','L_Thumb3','L_Pinky3'):
        a,b=[v[tags==n]for v in meshes]
        d=b[b[:,2].argmin()]-a[a[:,2].argmin()]
        print(n,np.round(d*1000,2),end=' ')
    print()
if __name__=='__main__':change(sys.argv[1])
