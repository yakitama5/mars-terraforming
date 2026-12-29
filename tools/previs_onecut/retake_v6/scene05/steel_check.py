"""全露光の実形状を含むカプセル対三角形の距離を、吸収表の前進計算とは別に検査する。"""
import subprocess,sys,json
from pathlib import Path
import steel_native
import numpy as np
OUT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene05/steel01'
VALIDATE=r"""
// 直線露光を、三角形と線分の距離で直接照合する。頂点・辺・面内部を全て含む。
double separation(V a,V b,const Tri&t){
    V v=b-a,u=t.a(1)-t.a(0),w=t.a(2)-t.a(0),n=u.cross(w),x=a-t.a(0);
    double det=v.dot(n);
    if(abs(det)>1e-22){
       double k=-x.dot(n)/det;
       if(k>=0&&k<=1){
         V foot=x+v*k;double l=foot.cross(w).dot(n),m=u.cross(foot).dot(n);
         if(l>=0&&m>=0&&l+m<=n.sq())return 0;
       }
    }
    double d=min(t.dist(a),t.dist(b));
    for(int i=0;i<3;i++){
       V s=t.a(i)-a,e=t.a((i+1)%3)-t.a(i),N=v.cross(e);
       d=min(d,edge(s,v));
       if(N.sq()>1.e-25){
          double L=s.cross(e).dot(N),M=s.cross(v).dot(N);
          if(L>=0&&M>=0&&L<=N.sq()&&M<=N.sq())d=min(d,pow(s.dot(N),2)/N.sq());
       }
    }
    return d;
}
const Tri*test(const Tree&tree,int k,V a,V b,double r){
    const Node&n=tree.b[k];
    for(int j=0;j<3;j++)if(max(a[j],b[j])+r<n.lo[j]||min(a[j],b[j])-r>n.hi[j])return nullptr;
    if(n.l){auto t=test(tree,n.l,a,b,r);return t?t:test(tree,n.r,a,b,r);}
    for(int i=n.i;i<n.j;i++)if(separation(a,b,tree.a[i])<=r*r)return &tree.a[i];
    return nullptr;
}
struct Exposure{float f,kind,id;float p[3],v[3],r;};
"""
TAIL=r"""
 f=fopen("exposures.bin","rb");fseek(f,0,SEEK_END);vector<Exposure>q(ftell(f)/sizeof(Exposure));rewind(f);
 fread(q.data(),sizeof(Exposure),q.size(),f);fclose(f);
 FILE*out=fopen("violations.csv","w");
 atomic<int> next(0),bad(0);
 auto worker=[&](){for(;;){
  int start=next.fetch_add(1024);if(start>=q.size())break;
  for(int i=start;i<min(start+1024,int(q.size()));i++){
     auto &e=q[i];V p{e.p[0],e.p[1],e.p[2]},v{e.v[0],e.v[1],e.v[2]};
     V a=p-v*(1./120.),b=p+v*(1./120.);
     const Tri*t=test(stationary,0,a,b,e.r);
     if(!t)t=test(feed,0,a,b,e.r);
     if(!t)t=test(deck,0,a,b,e.r);
     for(int j=-2;j<2&&!t;j++){
        V lo=p+v*(j/240.),hi=p+v*((j+1)/240.);
        lo.z-=height(e.f+j*.125);hi.z-=height(e.f+(j+1)*.125);
        t=test(ship,0,lo,hi,e.r);
     }
     if(t){bad++;fprintf(out,"%d,%d,%d,%d,%d,%.8f\n",int(e.kind),int(e.f),int(e.id),t->part,t->face,e.r);}
  }
 }};
 thread a(worker),b(worker),c(worker);worker();a.join();b.join();c.join();
 fclose(out);
 printf("CHECKED %zu EXPOSURES; VIOLATIONS %d\n",q.size(),bad.load());
}
"""
def check():
    head,main=steel_native.ENGINE.split('int main(){')
    setup=main.split(' f=fopen("tracks.bin"')[0]
    code=head+VALIDATE+'int main(){'+setup+TAIL
    subprocess.run(['clang++','-O3','-std=c++17','-x','c++','-','-o',str(OUT/'probe')],text=True,input=code,check=True)
    subprocess.run([str(OUT/'probe')],cwd=OUT,check=True)
    assert not (OUT/'violations.csv').stat().st_size
    report=json.loads((OUT/'exposures.json').read_text())
    report.update(violations=0,checked=sum(v[2] for v in report['totals'].values()))
    (OUT/'clearance.json').write_text(json.dumps(report))
if __name__=='__main__':check()
