"""CPUの三角形BVHと弾道照合。作業用の実行ファイルは検査データの下だけに生成する。"""
from pathlib import Path
import subprocess
ENGINE=r"""
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>
#include <cstdio>
#include <thread>
#include <atomic>
#include <cassert>
using namespace std;
struct V{
 double x,y,z;
 double operator[](int i) const{return i==0?x:(i==1?y:z);}
 V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
 V operator*(double k)const{return {x*k,y*k,z*k};}
 double dot(V a)const{return x*a.x+y*a.y+z*a.z;}
 V cross(V a)const{return {y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
 double sq()const{return dot(*this);}
};
inline double edge(V p,V e){double t=e.sq();return (p-e*(t>0?clamp(p.dot(e)/t,0.,1.):0)).sq();}
struct Tri{
 float data[9]; int part,face,port;
 V a(int k)const{return {data[k*3],data[k*3+1],data[k*3+2]};}
 float center(int k)const{return data[k]+data[3+k]+data[6+k];}
 double dist(V p)const{
   V x=a(0),y=a(1),z=a(2),u=y-x,v=z-y,w=x-z,n=u.cross(v);
   V A=p-x,B=p-y,C=p-z;
   if(n.sq()>1.e-25 && u.cross(A).dot(n)>=0 && v.cross(B).dot(n)>=0 && w.cross(C).dot(n)>=0)
       return pow(n.dot(A),2)/n.sq();
   return min(edge(A,u),min(edge(B,v),edge(C,w)));
 }
 bool upward(V p)const{
   V x=a(0),s=a(1)-x,t=a(2)-x,w=p-x;
   double d=s.x*t.y-s.y*t.x;
   if(abs(d)<1e-14)return false;
   double u=(w.x*t.y-w.y*t.x)/d,v=(s.x*w.y-s.y*w.x)/d;
   return u>=0&&v>=0&&u+v<=1&&u*s.z+v*t.z>w.z;
 }
};
struct Node{
 double lo[3]={1e9,1e9,1e9},hi[3]={-1e9,-1e9,-1e9};
 int l=0,r=0,i=0,j=0;
 double gap(V p)const{
   double d=0;
   for(int k=0;k<3;k++){double t=max(0.,max(lo[k]-p[k],p[k]-hi[k]));d+=t*t;}
   return d;
 }
};
bool delivery(int i){return i==77||i==94||i==95||i==125;}
struct Hit{double d;const Tri *t=nullptr;int group=4;};
struct Tree{
 vector<Tri> a;vector<Node>b;
 int build(int i,int j){
   int id=b.size(); b.emplace_back();Node n;
   for(int t=i;t<j;t++)for(int h=0;h<9;h++){
      int k=h%3;double f=a[t].data[h];
      n.lo[k]=min(n.lo[k],f);n.hi[k]=max(n.hi[k],f);
   }
   if(j-i<=6){n.i=i;n.j=j;}
   else{
     int k=0;
     for(int h=1;h<3;h++)if(n.hi[h]-n.lo[h]>n.hi[k]-n.lo[k])k=h;
     int m=(i+j)/2;
     nth_element(a.begin()+i,a.begin()+m,a.begin()+j,[k](const Tri&u,const Tri&v){return u.center(k)<v.center(k);});
     n.l=build(i,m);n.r=build(m,j);
   }
   b[id]=n;return id;
 }
 void nearest(V p,int id,Hit&h,int group=4,int skip=-2)const{
   const Node &n=b[id];if(n.gap(p)>h.d)return;
   if(n.l){
     int i=n.l,j=n.r;
     if(b[i].gap(p)>b[j].gap(p))swap(i,j);
     nearest(p,i,h,group,skip);nearest(p,j,h,group,skip);return;
   }
   for(int k=n.i;k<n.j;k++){
     const Tri&t=a[k];if(t.port==skip||(skip==-3&&delivery(t.part))||(skip==-4&&!delivery(t.part)))continue;
     double d=t.dist(p);
     if(d<h.d){h={d,&t,group};}
   }
 }
 void parity(V p,int id,array<const Tri*,256>&hits)const{
    const Node &n=b[id];
    if(p.x<n.lo[0]||p.x>n.hi[0]||p.y<n.lo[1]||p.y>n.hi[1]||p.z>n.hi[2])return;
    if(n.l){parity(p,n.l,hits);parity(p,n.r,hits);return;}
    for(int i=n.i;i<n.j;i++)if(a[i].upward(p)){
      const Tri&t=a[i];hits[t.part]=hits[t.part]?nullptr:&t;
    }
 }
};
Tree stationary,ship,feed,deck;
float lift[4800];
double height(double f){
  double q=f*8.;int k=(int)q;
  return lift[k]+(q-k)*(lift[k+1]-lift[k]);
}
struct Track{
 double id,born,kind,start,life;V origin,velocity;double width,port;
 double k()const{return kind==1?1.61:(kind==2?1.23:.62);}
 double size(double f)const{
   double t=max(0.,(f-start-.25)/30.);
   return .002+width*(kind==0?1.7+5.*exp(-3.2*t):(kind==1?1.81:(kind==2?1.36+2.74*exp(-7.8*t):1.)));
 }
 static double I(double x){return x*x*x*x*(2.5+x*(-3.+x));}
 static double J(double x){return x*x*x*x*x*(.5+x*(-.5+x/7));}
 double drift(double f)const{
   if(kind!=0||f<=144)return 0;
   double dt=(f-start)/30.;
   if(start>=162)return .5*dt*dt;
   double x=max(0.,(start-144)/18.),y=min(1.,(f-144)/18.);
   double tail=max(0.,(f-162)/30.);
   return .36*(J(y)-J(x)-(y-x)*I(x))+.6*tail*(I(y)-I(x))+.5*tail*tail;
 }
 V pos(double f)const{
   double t=(f-start)/30., arc=-expm1(-k()*t)/k();
   V p=origin+velocity*arc;
   p.z-=9.81*(t-arc)/k();
   double d=1.302*drift(f);p.x+=origin.x*d;p.y+=origin.y*d;
   return p;
 }
};
struct Result{double hit=-1,group=-1,part=-1,face=-1,bound=-1,delta=-1,opening=-1;};
struct Solver{
 const Track &q;Result &r;
 double opening=-1;
 // 地表は跳ねの出発点。一次粒は各吐出口の端面を抜けてから当該口金との衝突を有効化。
 bool sourceClear(double f){
   V p=q.pos(f);double b=q.size(f)+.0005;
   if(q.kind==1||q.kind==2)return p.z>b;
   Hit h{b*b};feed.nearest(p,0,h);
   stationary.nearest(p,0,h,4,-4);
   if(h.t || (p-q.origin).sq()<=.035*.035)return false;
   array<const Tri*,256> parity{};
   stationary.parity(p,0,parity);
   feed.parity(p,0,parity);
   for(int i:{77,94,95,125,83,101,131})if(parity[i])return false;
   return true;
 }
 bool interval(double a,double b,double speed,int depth){
    double mid=(a+b)*.5;
    V p=q.pos(mid);
    double bound=q.size(a);
    double R=bound+speed*(b-a)*.5;
    Hit h{R*R};
    stationary.nearest(p,0,h,4,(a<opening && q.port>=0)?-3:-2);
    if(p.z+R>=0&&p.z-R<=0&&a>=opening&&q.kind!=3)deck.nearest(p,0,h);
    if(p.z-R<3.1)feed.nearest(p,0,h,4,a<opening?(int)q.port:-2);
    if(p.x*p.x+p.y*p.y<(10.+R)*(10.+R)){
        V local=p;local.z-=height(mid);
        if(local.z>=-R-.05)ship.nearest(local,0,h,5);
    }
    if(!h.t)return false;
    if(depth>=12){
       r.hit=a;r.group=h.group;r.part=h.t->part;r.face=h.t->face;
       r.bound=bound;r.delta=sqrt(h.d)-bound;return true;
    }
    return interval(a,mid,speed,depth+1)||interval(mid,b,speed,depth+1);
 }
 void run(){
    double end=q.start+q.life*30+(q.kind==3?0.:.25);
    array<const Tri*,256> parity{};
    stationary.parity(q.origin,0,parity);
    for(int i=0;i<256;i++)if(parity[i]){
       // 開いた板を実体とみなさない。閉じた設備・閉じた曲線に限る。
       if(i==0||i==124||(delivery(i)&&q.port<0)||(i>=133&&i<=144)){
          r.hit=q.start;r.group=4;r.part=i;r.face=parity[i]->face;r.delta=-1;return;
       }
    }
    opening=r.opening=q.start;
    if(!sourceClear(opening)){
       while(opening<end&&!sourceClear(opening))opening+=.125;
       r.opening=opening;
    }
    double initial=sqrt(q.velocity.sq()),wind=q.kind==0?1.302*sqrt(q.origin.sq()):0.;
    double a=q.start;
    while(a<end){
       double b=min(end,a+1.);
       if(a<opening)b=min(b,opening);
       double t=(a-q.start)/30.;
       double speed=(initial*exp(-q.k()*t)+9.81*min(t+.034,1./q.k())+wind*(t+.034)+(b>=345&&a<463?10.:0.))/30.;
       if(interval(a,b,speed,0))break;
       a=b;
    }
 }
};
int main(){
 for(auto t:{&stationary,&ship,&feed,&deck}){
   char path[60];snprintf(path,sizeof(path),"tree%ld.bin",long(t==&stationary?0:t==&ship?1:t==&feed?2:3));
   FILE*f=fopen(path,"rb");assert(f);fseek(f,0,SEEK_END);t->a.resize(ftell(f)/sizeof(Tri));rewind(f);
   fread(t->a.data(),sizeof(Tri),t->a.size(),f);fclose(f);t->build(0,t->a.size());
   printf("BVH %zu triangles\n",t->a.size());fflush(stdout);
 }
 FILE*f=fopen("lift.bin","rb");fread(lift,sizeof(float),4800,f);fclose(f);
 f=fopen("tracks.bin","rb");fseek(f,0,SEEK_END);vector<Track>q(ftell(f)/sizeof(Track));rewind(f);
 fread(q.data(),sizeof(Track),q.size(),f);fclose(f);vector<Result>r(q.size());
 atomic<int> next(0);
 auto worker=[&](){for(;;){int i=next.fetch_add(64);if(i>=q.size())break;
    for(int k=i;k<min(int(q.size()),i+64);k++)Solver{q[k],r[k]}.run();
    if(i%65536==0){printf("TRACE %d/%zu\n",i,q.size());fflush(stdout);}
 }};
 thread a(worker),b(worker),c(worker);worker();a.join();b.join();c.join();
 f=fopen("result.bin","wb");fwrite(r.data(),sizeof(Result),r.size(),f);fclose(f);
}
"""
def build(out):
    subprocess.run(['clang++','-std=c++17','-O3','-x','c++','-','-o',str(out/'sweep')],input=ENGINE,text=True,check=True)
