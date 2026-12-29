// 室内の不透明な三角形の被覆率。レンズ中心での幾何学的な遮蔽だけを求める。
// 操作は分離平面の切断、透視除算、偶数サブ画素のスキャン変換、箱積分。
#include <cmath>
#include <algorithm>
#include <cstring>
#include <vector>
struct Point { double x, y, z; };
static constexpr double nearclip=.004;
static inline int span(double x,int limit){
    return int(std::ceil(std::clamp(x-.5,0.,double(limit))));
}
static inline Point cross(const Point&a,const Point&b){
    double u=(nearclip-a.z)/(b.z-a.z);
    return {a.x+(b.x-a.x)*u,a.y+(b.y-a.y)*u,nearclip};
}

extern "C" void coverage(int w,int h,int k,double lens,const double* mat,
                          int nv,const float* xyz,int nf,const int* tri,unsigned char* dst){
    std::vector<Point> q(nv);
    const int W=w*k,H=h*k;
    const double focal=W*lens;
    for(int j=0;j<nv;++j){
        const float* p=xyz+3*j;
        auto uv=[&](int a){return mat[a]*p[0]+mat[a+1]*p[1]+mat[a+2]*p[2]+mat[a+3];};
        q[j]={uv(0),-uv(4),-uv(8)};
    }
    std::vector<unsigned char> a(W*H,0);
    for(int f=0;f<nf;++f){
        const int* i=tri+3*f;
        const Point v[3]={q[i[0]],q[i[1]],q[i[2]]};
        if(v[0].z<nearclip && v[1].z<nearclip && v[2].z<nearclip)continue;
        Point poly[4];
        int n=0;
        for(int j=0;j<3;++j){
            Point u=v[j],b=v[(j+1)%3];
            if(u.z>=nearclip)poly[n++]=u;
            if((u.z<nearclip)!=(b.z<nearclip))poly[n++]=cross(u,b);
        }
        if(n<3)continue;
        double yl=H,yh=0,xl=W,xh=0;
        for(int j=0;j<n;++j){
            Point& u=poly[j];
            u.x=W*.5+focal*u.x/u.z;
            u.y=H*.5+focal*u.y/u.z;
            yl=std::min(yl,u.y);yh=std::max(yh,u.y);
            xl=std::min(xl,u.x);xh=std::max(xh,u.x);
        }
        if(xh<.5||xl>=W-.5||yl>=H-.5||yh<.5)continue;
        for(int y=span(yl,H);y<span(yh,H);++y){
            double lo=W,hi=0,t=y+.5;
            for(int j=0;j<n;++j){
                const Point& u=poly[j];const Point& b=poly[(j+1)%n];
                if((u.y>t)==(b.y>t))continue;
                double x=u.x+(b.x-u.x)*((t-u.y)/(b.y-u.y));
                lo=std::min(x,lo);hi=std::max(x,hi);
            }
            int l=span(lo,W),r=span(hi,W);
            if(l<r)std::memset(a.data()+y*W+l,1,r-l);
        }
    }
    for(int y=0;y<h;++y)for(int x=0;x<w;++x){
        int value=0;
        for(int i=0;i<k;++i){
            const unsigned char* line=a.data()+(y*k+i)*W+x*k;
            for(int j=0;j<k;++j)value+=line[j];
        }
        dst[y*w+x]=(value*255+k*k/2)/(k*k);
    }
}
