from audit import *
def torrent(fan):
    code=(facet.V3/'spray.py').read_text()
    scope=dict(fan.mesh.__globals__)
    exec(code[code.index('def travel('):code.index('class Firemain')],scope)
    part=code[code.index('class Torrent:'):code.index('class Flood:')]
    part=part[:part.index('        me=bpy')]+'        self.quads=faces\n'+part[part.index('    def mesh('):part.index('    def update(')]
    exec(part,scope)
    return scope['Torrent'](None,None,None)

def compile_lib():
    src=steel_native.ENGINE.split('struct Result{')[0]+steel_check.VALIDATE+(HERE/'test.cpp').read_text()
    src+='double armMargin;\n'+(R/'spray21/facet.cpp').read_text().split('                sweepFace(stationary')[0]
    src+='''                for (auto& t:mounts)sweepFace(t,film,0,a,b,-.25,.25);
            }
        }
    };
    thread x(worker),y(worker);worker();x.join();y.join();
}'''
    path=OUT/'surfaces.dylib'
    subprocess.run(['clang++','-O3','-std=c++17','-dynamiclib','-x','c++','-','-o',str(path)],input=src,text=True,check=True)
    lib=ct.CDLL(str(path))
    lib.init.argtypes=[ct.c_int,ct.c_void_p]
    lib.examine.argtypes=[ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_void_p]
    lib.init.restype=lib.examine.restype=None
    t=np.load(MODEL)
    lib.init(len(t)//4,t.ctypes.data)
    return lib,t

def surface():
    lib,t=compile_lib()
    fan=facet.make_fan()
    for name,model in [('fan',fan),('torrent',torrent(fan))]:
        scan(name,model,lib,t)

def scan(name,fan,lib,t):
    low=abs(t).min((0,1))
    high=abs(t).max((0,1))
    ids=np.ascontiguousarray(fan.quads[:,[[0,1,2],[0,2,3],[0,1,3],[1,2,3]]].reshape(-1,3),dtype='i')
    hits=[]
    for f in range(195,462):
        if fan.mesh.__globals__['wet'](f+97)<.004:break
        if name=='fan': p,v,c=facet.sample(f,fan)
        else:
            raw=fan.mesh(f+97)
            dv=30.*(fan.mesh(f+97.5)-fan.mesh(f+96.5))
            if name=='trimmed':
                import filter26
                raw,dv=filter26.trim(f,raw,dv)
            p=raw.astype('f').astype('d')
            v=(raw+dv/30.).astype('f').astype('d')-p
            c=np.ones(len(v))
        # 新しい配管の各軸の範囲を含む箱で枝刈り。
        # 四角形全体の掃引箱。各軸に絶対値を用い、4脚すべてを含める。
        left=abs(p)-.25*abs(v)
        right=abs(p)+.25*abs(v)
        mask=np.ones(len(fan.quads),bool)
        for j in range(3):
            mask&=(right[:,j][fan.quads].max(1)>=low[j])&(left[:,j][fan.quads].min(1)<=high[j])
        choice=np.flatnonzero(np.repeat(mask,4))
        tmp=ids[choice]
        out=facet.check(lib,f,tmp,p,v,c)[:,0]
        for i in np.flatnonzero(out[:,0]):
            a=tmp[i]
            flat=all(not np.any(np.cross(x[1]-x[0],x[2]-x[0])) for x in [(p+v*s)[a] for s in (-.25,0.,.25)])
            hits.append([f,int(a[0]//(len(p)//10)),int(choice[i]),int(out[i,0]),float(c[a].max()),flat])
    print('last',f,'hits',len(hits),facet.Counter((j,s,a>0,b) for f,j,i,s,a,b in hits))
    (OUT/(name+'.json')).write_text(json.dumps(hits))
if __name__=='__main__':surface()
