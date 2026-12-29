// 水面の交点ごとに透過率を乗算する。裏面も通る水滴は入射・出射を別々に数える。
#include "../ignition26/raster.cpp"
#include <vector>

namespace {
using namespace zbuf_detail;
struct Hit { float z, alpha; };

void triangle(Hit* film, int w, int h, Scr a, Scr b, Scr c, float opacity, double split) {
    const double area = (b.u-a.u)*(c.v-a.v)-(c.u-a.u)*(b.v-a.v);
    if (std::abs(area)<1e-10) return;
    const int l=int(std::ceil(std::clamp(std::min({a.u,b.u,c.u}),0.,double(w))));
    const int r=int(std::floor(std::clamp(std::max({a.u,b.u,c.u}),-1.,double(w-1))));
    const int t=int(std::ceil(std::clamp(std::min({a.v,b.v,c.v}),0.,double(h))));
    const int d=int(std::floor(std::clamp(std::max({a.v,b.v,c.v}),-1.,double(h-1))));
    if (l>r || t>d) return;
    const double inv=1./area;
    for (int y=t;y<=d;y++) for (int x=l;x<=r;x++) {
        const double s=((x-a.u)*(c.v-a.v)-(y-a.v)*(c.u-a.u))*inv;
        const double u=((y-a.v)*(b.u-a.u)-(x-a.u)*(b.v-a.v))*inv;
        if(s<0 || u<0 || s+u>1.) continue;
        const float z=float(1./(a.q+s*(b.q-a.q)+u*(c.q-a.q)));
        auto& out=film[y*w+x];
        // 手前の水滴の奥に見える、反対側の水束を前景の濃さに含めない。
        if (out.z<split && z>=split) continue;
        if (out.z>=split && z<split) out.alpha=0;
        out.z=std::min(out.z,z);
        out.alpha+=(1-out.alpha)*opacity;
    }
}
}

extern "C" void paint(Hit* film, int w, int h, const float* points, int count,
    const int* ids, const float* opacity, int faces, const double* camera, double time) {
    using namespace zbuf_detail;
    const double* m=camera;
    double fx=m[12],fy=m[13],cx=m[14],cy=m[15],nearz=m[16],farz=m[17];
    std::vector<Cam> vertices(count);
    for(int i=0;i<count;i++){
        const float* p=points+6*i;
        double x=p[0]+time*p[3],y=p[1]+time*p[4],z=p[2]+time*p[5];
        vertices[i]={m[0]*x+m[1]*y+m[2]*z+m[3],m[4]*x+m[5]*y+m[6]*z+m[7],m[8]*x+m[9]*y+m[10]*z+m[11]};
    }
    for(int i=0;i<faces;i++){
        Cam c[3]={vertices[ids[3*i]],vertices[ids[3*i+1]],vertices[ids[3*i+2]]};
        if((c[0].z<nearz && c[1].z<nearz && c[2].z<nearz) ||
           (c[0].z>farz && c[1].z>farz && c[2].z>farz) || degenerate(c)) continue;
        Cam p[4];
        const int n=clip_near(c,nearz,p);
        Scr v[4];
        for(int j=0;j<n;j++) v[j]={cx+fx*p[j].x/p[j].z,cy+fy*p[j].y/p[j].z,1./p[j].z};
        for(int j=2;j<n;j++) triangle(film,w,h,v[0],v[j-1],v[j],opacity[i],m[11]);
    }
}
