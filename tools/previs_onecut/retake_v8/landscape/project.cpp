// Blender の評価済み頂点と矩形センサーから、被写体・距離・受光方向を求める。
// 透明な埃と毛の微細な隙間を不透明扱いしないよう、主面だけを渡す。
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
namespace {
struct P {float x,y,z;};
struct T {int a,b,c;};
struct Screen {float x,y,inv;};
struct Film {
    int w,h;
    float* inv;
    uint8_t* matte;
    uint8_t* key;
};
inline P sub(P a,P b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
inline P cross(P a,P b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float dot(P a,P b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float channel(const P& p,const float *t){return p.x*t[0]+p.y*t[1]+p.z*t[2]+t[3];}
inline float cosine(P a,P b){return dot(a,b)/std::sqrt(std::max(dot(a,a)*dot(b,b),1.e-22f));}
}

extern "C" void raster(const P* xyz, int n, const T* tri, int count, const float* matrix,
                       int tag,int w,int h,float* z,uint8_t* matte,uint8_t* key) {
    std::vector<Screen> v(n);
    const P sunlight{matrix[15],matrix[16],matrix[17]};
    const float f=matrix[12], near=matrix[13], far=matrix[14];
    for(int i=0;i<n;i++) {
        const P& p=xyz[i];
        float d=channel(p,matrix+8);
        if(d<near || d>far) continue;
        float q=1.f/d;
        v[i]={.5f*(w-1)+f*channel(p,matrix)*q, .5f*(h-1)-f*channel(p,matrix+4)*q,q};
    }
    for(int k=0;k<count;k++){
        T t=tri[k];
        const Screen& a=v[t.a];const Screen& b=v[t.b];const Screen& c=v[t.c];
        if(!a.inv || !b.inv || !c.inv) continue;
        int lo=std::max(0,int(std::ceil(std::min({a.x,b.x,c.x}))));
        int hi=std::min(w-1,int(std::floor(std::max({a.x,b.x,c.x}))));
        if(lo>hi) continue;
        int top=std::max(0,int(std::ceil(std::min({a.y,b.y,c.y}))));
        int end=std::min(h-1,int(std::floor(std::max({a.y,b.y,c.y}))));
        if(top>end) continue;
        float bx=b.x-a.x,by=b.y-a.y,cx=c.x-a.x,cy=c.y-a.y, area=bx*cy-by*cx;
        if(std::abs(area)<1.e-8f) continue;
        float scale=1.f/area;
        int response=-1;
        for(int y=top;y<=end;y++){for(int x=lo;x<=hi;x++){
            float u=((x-a.x)*cy-(y-a.y)*cx)*scale, v=((y-a.y)*bx-(x-a.x)*by)*scale;
            if(u<-.00001f || v<-.00001f || u+v>1.00001f) continue;
            float depth=a.inv+(b.inv-a.inv)*u+(c.inv-a.inv)*v;
            int j=x+w*y;
            if(depth<=z[j]) continue;
            if(response<0) {
                P normal=cross(sub(xyz[t.b],xyz[t.a]),sub(xyz[t.c],xyz[t.a]));
                float lit=cosine(normal,sunlight);
                response=std::clamp(int(127.5f+127.5f*lit+.5f),0,255);
            }
            z[j]=depth;
            matte[j]=uint8_t(tag);
            key[j]=uint8_t(response);
        }}
    }
}
