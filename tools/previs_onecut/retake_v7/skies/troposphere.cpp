// 視線と地表に沿う雲殻の積分。座標の単位は km。乱数は位置で決まり、時刻は風だけに使う。
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <thread>
#include <vector>

namespace {
struct P {
    float x,y,z;
    P operator+(P b) const {return {x+b.x,y+b.y,z+b.z};}
    P operator*(float a) const {return {x*a,y*a,z*a};}
    float dot(P b) const {return x*b.x+y*b.y+z*b.z;}
    P unit() const {return *this*(1/std::sqrt(dot(*this)));}
};
P vec(const float* data) {return {data[0],data[1],data[2]};}

float sat(float v) {return std::min(1.f,std::max(0.f,v));}
float ease(float v) {v=sat(v); return v*v*(3-2*v);}
float mix(float a,float b,float f) {return a+(b-a)*f;}
float hash(uint32_t i) {
    i^=i>>16; i*=0x7feb352dU;
    i^=i>>15; i*=0x846ca68bU;
    i^=i>>16;
    return (i>>8)*(1.f/16777216.f);
}
float value(P p) {
    int x=int(std::floor(p.x)), y=int(std::floor(p.y)), z=int(std::floor(p.z));
    float i=ease(p.x-x),j=ease(p.y-y),k=ease(p.z-z);
    constexpr uint32_t a=10937U, b=1812433253U, c=19441U;
    uint32_t h=x*a+y*b+z*c;
    return mix(mix(mix(hash(h),hash(h+a),i),mix(hash(h+b),hash(h+a+b),i),j),
               mix(mix(hash(h+c),hash(h+a+c),i),mix(hash(h+c+b),hash(h+c+a+b),i),j),k);
}
float fbm(P p,int depth) {
    float x=0,scale=1,area=0;
    for(int n=0;n<depth;++n) {
        x+=scale*value(p); area+=scale;
        p={1.728f*p.x+1.152f*p.y-15.3f,-1.152f*p.x+1.728f*p.y+8.2f,2.067f*p.z+5.91f};
        scale*=.546f;
    }
    return x/area;
}
constexpr float r=6360.f;
float distance(float alt,float h) {
    float a=alt*r;
    return (2*r+h)*h/(std::sqrt(a*a+(2*r+h)*h)+a);
}
float level(P p) {return p.z+(.5f/r)*(p.x*p.x+p.y*p.y);}
P alongWind(P p,float t) {
    return { .3022f*p.x+.95325f*p.y-.013f*t,
            -.95325f*p.x+.3022f*p.y-.0043f*t,p.z};
}
float mass(P p,float t,int depth) {
    float a=level(p);
    float v=ease((a-1.212f)*15.f)*ease((1.69f-a)*4.8f);
    if(v<=0) return 0;
    P q=alongWind(p,t);
    float disturbance=value({q.x*.507f,q.y*.73f,a*2.18f});
    float u=fbm({q.x*.47f+1.45f,q.y*1.36f+.93f*disturbance,a*4.7f},depth);
    float erosion=ease((u-.484f)*4.7f);
    return v*erosion;
}

void path(P eye,P dir,float t,float* result) {
    float dz=dir.z;
    if(dz<.004f) return;
    // 遠景の薄い刷毛雲。異なる高度の3層を上空の強い風でずらす。
    float cirrus=0;
    for(int j=0;j<3;++j) {
        float h=4.52f+.114f*j;
        P p=eye+dir*distance(dz,h-eye.z);
        P q=alongWind(p,t*2.7f);
        float d=fbm({q.x*.139f,q.y*.184f,9.73f},3);
        float b=fbm({q.x*.22f+.26f*j,q.y*.87f+2.25f*d,.067f*q.x+6.94f},5);
        cirrus+=ease((b-.43f-.12f*d)*4.76f);
    }
    result[2]=cirrus/3.f*ease(dz*18.f);
    float start=distance(dz,1.21f-eye.z), stop=distance(dz,1.69f-eye.z);
    if(start>67) return;
    // 同じボリュームを低い太陽の方向にも積分。上縁の透過光と雲の下の冷たい影を分ける。
    int samples=std::max(8,std::min(34,int((stop-start)*5.f+7)));
    float step=(stop-start)/samples;
    float radiance=0,pass=1.f,firstMoment=0,absorption=0;
    constexpr P sun={-.872f,-.48f,.089f};
    for(int j=0;j<samples;++j) {
        P p=eye+dir*(start+(j+.5f)*step);
        float rho=mass(p,t,5);
        if(rho<=.0001f) continue;
        float shadow=.12f*mass(p+sun*.068f,t,3)+.34f*mass(p+sun*.303f,t,3)
                    +.52f*mass(p+sun*.732f,t,3)+.87f*mass(p+sun*1.36f,t,3);
        float visible=std::exp(-3.42f*shadow);
        float local=1.f-std::exp(-2.45f*rho*step);
        float energy=pass*local;
        absorption+=energy;
        radiance+=energy*visible;
        firstMoment+=energy*ease((level(p)-1.215f)/.44f);
        pass*=1.f-local;
        if(pass<.005f) break;
    }
    float range=std::exp(-.0208f*std::max(0.f,start-6.f));
    result[0]=range*absorption;
    result[1]=radiance/std::max(1.e-6f,absorption);
    result[3]=firstMoment/std::max(1.e-6f,absorption);
}
}

extern "C" void strata(int width,int height,const float* camera,float time,int jobs,float* layer) {
    P eye=vec(camera)*.001f;
    P start=vec(camera+3),right=vec(camera+6),down=vec(camera+9);
    std::vector<std::thread> tasks;
    for(int i=0;i<jobs;++i) tasks.emplace_back([&,i] {
        for(int y=i;y<height;y+=jobs) {
            P origin=start+down*float(y);
            for(int x=0;x<width;++x) {
                P ray=(origin+right*float(x)).unit();
                path(eye,ray,time,layer+4*(y*width+x));
            }
        }
    });
    for(auto &task: tasks) task.join();
}

extern "C" void skyline(int count,int pairs,const float* xyz,const int* indices,
                        const float* view,int width,int height,float* border) {
    // 三角形を画面全体に塗りつぶす必要はない。辺集合の上端を水平方向4倍で取得する。
    constexpr int aa=4;
    struct Q{float x,y;};
    std::vector<Q> points(count);
    P right=vec(view+3),up=vec(view+6),forward=vec(view+9),neg=vec(view)*(-1.f);
    std::vector<float> profile(width*aa,1.e5f);
    for(int k=0;k<count;++k) {
        P v=vec(xyz+3*k)+neg;
        float z=forward.dot(v);
        if(z<12.f) {
            points[k]={0.f,1.e8f};
            continue;
        }
        float q=view[12]/z;
        points[k]={aa*(width*.5f+right.dot(v)*q)-.5f,height*.5f-up.dot(v)*q};
    }
    for(int k=0;k<pairs;++k) {
        Q a=points[indices[2*k]],b=points[indices[2*k+1]];
        if(a.y>1.e7f || b.y>1.e7f || (a.x<0 && b.x<0) ||
           (a.x>=width*aa && b.x>=width*aa)) continue;
        if(a.x>b.x) std::swap(a,b);
        int lo=std::max(0,int(std::ceil(a.x))),hi=std::min(width*aa-1,int(std::floor(b.x)));
        if(hi<lo) continue;
        float slope=(b.y-a.y)/std::max(1.e-5f,b.x-a.x);
        for(int x=lo;x<=hi;++x)
            profile[x]=std::min(profile[x],a.y+slope*(x-a.x));
    }
    for(int x=0;x<width;++x) {
        float v=0;
        for(int t=0;t<aa;++t) v+=profile[aa*x+t];
        border[x]=v/aa;
    }
}
