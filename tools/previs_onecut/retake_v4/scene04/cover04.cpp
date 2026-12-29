// 見えている頂点かを、評価メッシュ全体への線分照会から判定する。画像の生成はしない。
#include "surfaces04.cpp"
static double cast(const Mesh&m,V p,V d,int n,double low,double high){
    auto&x=m.nodes[n];double a=low,b=high;
    for(int k=0;k<3;k++){
        if(fabs(d[k])<1.e-25){if(p[k]<x.box.a[k]||p[k]>x.box.b[k])return high;continue;}
        double u=(x.box.a[k]-p[k])/d[k],v=(x.box.b[k]-p[k])/d[k];
        if(u>v)swap(u,v);
        a=max(a,u);b=min(b,v);
        if(a>b)return high;
    }
    if(x.l>=0){
        double t=cast(m,p,d,x.l,low,high);
        return cast(m,p,d,x.r,low,t);
    }
    for(int i=x.start;i<x.end;i++){
        double t=m.faces[m.order[i]].ray(p,d);
        if(t>=low&&t<high)high=t;
    }
    return high;
}
extern "C" {
void visible(Mesh*m,int n,const V*p,const V*target,double*out){
    for(int i=0;i<n;i++){
        auto d=target[i]-*p;
        double len=sqrt(sq(d));
        out[i]=len-cast(*m,*p,unit(d),0,0.,len);
    }
}
void containment(Mesh*m,int n,const V*target,int*out){
    for(int i=0;i<n;i++)out[i]=inside(m,target+i);
}
}
