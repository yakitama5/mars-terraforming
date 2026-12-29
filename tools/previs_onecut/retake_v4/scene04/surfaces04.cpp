// 机の局所で、変形と細分の後の三角形を毎時刻読み直す。
// 接触距離は各辺と両面、双方の頂点と面、9通りの辺対から得る。
// 三角形番号は診断画像で再現できるように入力順を保持する。
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>
#include <numeric>
using namespace std;
using V=array<double,3>;
using I=array<int,3>;
static V operator+(V a,V b){return {a[0]+b[0],a[1]+b[1],a[2]+b[2]};}
static V operator-(V a,V b){return {a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
static V operator*(V a,double r){return {a[0]*r,a[1]*r,a[2]*r};}
static double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static V cross(V a,V b){return{a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
static double sq(V v){return dot(v,v);}
static V unit(V v){return v*(1./max(1.e-20,sqrt(sq(v))));}
struct Box{
    V a={1.e9,1.e9,1.e9},b={-1.e9,-1.e9,-1.e9};
    void add(V p){for(int i=0;i<3;i++){a[i]=min(a[i],p[i]);b[i]=max(b[i],p[i]);}}
    void add(const Box&x){add(x.a);add(x.b);}
    double dist(const Box&x)const{
        double d=0;
        for(int i=0;i<3;i++){double r=max({0.,x.a[i]-b[i],a[i]-x.b[i]});d+=r*r;}
        return d;
    }
    bool intersects(const Box&x)const{
        return a[0]<=x.b[0]&&b[0]>=x.a[0]&&a[1]<=x.b[1]&&b[1]>=x.a[1]&&a[2]<=x.b[2]&&b[2]>=x.a[2];
    }
};
struct Face{
    I ix;V p[3];Box box;
    void update(const V*v,I ids){
        ix=ids;box={};
        for(int k=0;k<3;k++){p[k]=v[ix[k]];box.add(p[k]);}
    }
    V normal()const{return unit(cross(p[1]-p[0],p[2]-p[0]));}
    bool adjacent(const Face&x)const{
        for(int i:ix)if(i==x.ix[0]||i==x.ix[1]||i==x.ix[2])return true;
        return false;
    }
    double ray(V a,V d)const{
        const V e=p[1]-p[0],f=p[2]-p[0],c=cross(d,f),t=a-p[0];
        const double det=dot(e,c);
        if(abs(det)<1.e-22)return -1;
        const double u=dot(t,c)/det;
        if(u<0||u>1)return -1;
        const V s=cross(t,e);
        const double v=dot(d,s)/det;
        if(v<0||v+u>1)return -1;
        return dot(f,s)/det;
    }
    V point(V v)const{
        V a=p[0],b=p[1],c=p[2],ab=b-a,ac=c-a;
        double d1=dot(ab,v-a),d2=dot(ac,v-a);
        if(d1<=0&&d2<=0)return a;
        double d3=dot(ab,v-b),d4=dot(ac,v-b);
        if(d3>=0&&d4<=d3)return b;
        double vc=d1*d4-d3*d2;
        if(vc<=0&&d1>=0&&d3<=0)return a+ab*(d1/max(d1-d3,1.e-25));
        double d5=dot(ab,v-c),d6=dot(ac,v-c);
        if(d6>=0&&d5<=d6)return c;
        double vb=d5*d2-d1*d6;
        if(vb<=0&&d2>=0&&d6<=0)return a+ac*(d2/max(d2-d6,1.e-25));
        double va=d3*d6-d5*d4;
        if(va<=0&&d4>=d3&&d5>=d6)return b+(c-b)*((d4-d3)/max((d4-d3)+(d5-d6),1.e-25));
        return a+(ab*vb+ac*vc)*(1./max(va+vb+vc,1.e-30));
    }
};
struct Node{
    Box box;int start,end,l=-1,r=-1;
    int size()const{return end-start;}
};
struct Mesh{
    vector<Face> faces;
    vector<int> order;
    vector<Node> nodes;
    Mesh(int count):faces(count),order(count){iota(order.begin(),order.end(),0);}
    int branch(int start,int end){
        int index=(int)nodes.size();
        Box box;
        for(int j=start;j<end;j++)box.add(faces[order[j]].box);
        nodes.push_back(Node{box,start,end});
        if(end-start<=5)return index;
        V size=box.b-box.a;
        int axis=(int)(max_element(size.begin(),size.end())-size.begin());
        int pivot=(start+end)/2;
        nth_element(order.begin()+start,order.begin()+pivot,order.begin()+end,[&](int x,int y){
            auto&a=faces[x].box;auto&b=faces[y].box;
            return a.a[axis]+a.b[axis]<b.a[axis]+b.b[axis];});
        int l=branch(start,pivot),r=branch(pivot,end);
        nodes[index].l=l;nodes[index].r=r;
        return index;
    }
    void update(const V*v,const I*ids){
        for(size_t i=0;i<faces.size();i++)faces[i].update(v,ids[i]);
        if(nodes.empty()){branch(0,(int)order.size());return;}
        for(auto it=nodes.rbegin();it!=nodes.rend();it++){
            Node&x=*it;x.box={};
            if(x.l<0){for(int j=x.start;j<x.end;j++)x.box.add(faces[order[j]].box);}
            else{x.box.add(nodes[x.l].box);x.box.add(nodes[x.r].box);}
        }
    }
    int crossings(V p,V d,int n)const{
        auto&x=nodes[n];
        double low=0.,high=1.e8;
        for(int k=0;k<3;k++){
            double a=(x.box.a[k]-p[k])/d[k],b=(x.box.b[k]-p[k])/d[k];
            if(a>b)swap(a,b);
            low=max(low,a);high=min(high,b);
            if(low>high)return 0;
        }
        if(x.l>=0)return crossings(p,d,x.l)+crossings(p,d,x.r);
        int z=0;for(int i=x.start;i<x.end;i++)if(faces[order[i]].ray(p,d)>1.e-10)z++;
        return z;
    }
};
struct Scan{
    const Mesh&A;const Mesh&B;
    bool linked;double best;int ia=-1,ib=-1;V a={},b={};int hits=0;
    void test(int i,int j,V x,V y){
        double d=sq(x-y);
        if(d<best){best=d;ia=i;ib=j;a=x;b=y;}
    }
    void triangles(int i,int j){
        auto&x=A.faces[i];auto&y=B.faces[j];
        if(linked&&x.adjacent(y))return;
        if(x.box.intersects(y.box)){
            for(int k=0;k<3;k++){
                for(int side=0;side<2;side++){
                    auto&p=side?x:y;auto&q=side?y:x;
                    V v=q.p[k],e=q.p[(k+1)%3]-v;
                    double t=p.ray(v,e);
                    if(t>=0&&t<=1){
                        V c=v+e*t;
                        if(!hits){ia=i;ib=j;a=b=c;best=0.;}
                        hits++;return;
                    }
                }
            }
        }
        if(best==0)return;
        for(int k=0;k<3;k++){
            test(i,j,x.p[k],y.point(x.p[k]));
            test(i,j,x.point(y.p[k]),y.p[k]);
            V u=x.p[(k+1)%3]-x.p[k];
            for(int h=0;h<3;h++){
                V v=y.p[(h+1)%3]-y.p[h],w=x.p[k]-y.p[h];
                double s=dot(u,u),f=dot(v,v),c=dot(u,v),d=dot(u,w),g=dot(v,w);
                double det=s*f-c*c;
                if(det<=1.e-32)continue;
                double t=(c*g-d*f)/det,tt=(s*g-c*d)/det;
                if(t>0&&t<1&&tt>0&&tt<1)test(i,j,x.p[k]+u*t,y.p[h]+v*tt);
            }
        }
    }
    void visit(int i,int j){
        const auto&x=A.nodes[i];const auto&y=B.nodes[j];
        bool same=&A==&B&&i==j;
        if(!same&&x.box.dist(y.box)>best)return;
        if(x.l<0&&y.l<0){
            for(int a=x.start;a<x.end;a++){
                int k=A.order[a];
                auto&u=A.faces[k];
                for(int b=same?a+1:y.start;b<y.end;b++){
                    int h=B.order[b];
                    auto&v=B.faces[h];
                    if(best==0?!u.box.intersects(v.box):u.box.dist(v.box)>best)continue;
                    triangles(k,h);
                }
            }
        }else if(same){visit(x.l,x.l);visit(x.l,x.r);visit(x.r,x.r);}
        else if(x.size()>=y.size()){visit(x.l,j);visit(x.r,j);}
        else{visit(i,y.l);visit(i,y.r);}
    }
};
extern "C" {
Mesh* init(int n){return new Mesh(n);}
void release(Mesh*m){delete m;}
void refit(Mesh*m,const V*v,const I*t){m->update(v,t);}
int pair_distance(Mesh*a,Mesh*b,int linked,double limit,double*out){
    Scan q{*a,*b,linked!=0,limit*limit};
    q.visit(0,0);
    out[0]=sqrt(q.best);
    out[1]=q.ia;out[2]=q.ib;
    if(q.ia>=0){
        V x=a->faces[q.ia].normal(),y=b->faces[q.ib].normal();
        for(int k=0;k<3;k++){
            out[3+k]=q.a[k];out[6+k]=q.b[k];out[9+k]=x[k];out[12+k]=y[k];
        }
    }
    return q.hits;
}
int inside(Mesh*m,const V*p){
    auto&b=m->nodes[0].box;
    for(int i=0;i<3;i++)if((*p)[i]<b.a[i]||(*p)[i]>b.b[i])return 0;
    int count=0;
    for(V d:array<V,3>{{{1.,.009713,-.2298},{-.242,1.,.28874},{.1731,.12941,1.}}})
        count+=m->crossings(*p,d,0)&1;
    return count;
}
double floor_gap(Mesh*m,const double*rect,double*out){
    double z=rect[4];double minimum=1.e8;
    V vertex={};
    int fi=-1;
    for(int i=0;i<(int)m->faces.size();i++){
        const Face&t=m->faces[i];
        if(t.box.a[2]-z>=minimum||t.box.a[0]>rect[1]||t.box.b[0]<rect[0]||t.box.a[1]>rect[3]||t.box.b[1]<rect[2])continue;
        V src[12],newp[12];copy(t.p,t.p+3,src);
        int n=3;
        for(int k=0;k<4&&n;k++){
            int j=k/2,c=0;
            for(int h=0;h<n;h++){
                V a=src[h],b=src[(h+1)%n];
                bool x=(k%2)?a[j]<=rect[k]:a[j]>=rect[k],y=(k%2)?b[j]<=rect[k]:b[j]>=rect[k];
                if(x)newp[c++]=a;
                if(x!=y)newp[c++]=a+(b-a)*((rect[k]-a[j])/(b[j]-a[j]));
            }
            n=c;copy(newp,newp+n,src);
        }
        for(int h=0;h<n;h++)if(src[h][2]-z<minimum){minimum=src[h][2]-z;vertex=src[h];fi=i;}
    }
    out[0]=fi;copy(vertex.begin(),vertex.end(),out+1);
    return minimum;
}
}
