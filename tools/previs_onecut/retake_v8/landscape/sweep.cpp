// 曲がった葉の短い区間ごとに、シャッター開放中の通過時刻を解く。
// 横切る方向に三角形のぼけを使うと、細い穂の残像を積分できる。
#include <algorithm>
#include <cmath>

namespace {
float triangle(float x) {
    if(x<-1.f) return 0.f;
    if(x> 1.f) return 1.f;
    return x<0.f?.5f*(x+1.f)*(x+1.f):1.f-.5f*(1.f-x)*(1.f-x);
}
void blade(int w,int h,const float* p,const float* depth,float* out){
    float x0=p[0]-.5f,y0=p[1]-.5f,x1=p[2]-.5f,y1=p[3]-.5f;
    float vx=p[4],vy=p[5],near=p[6],far=p[7],sigma=p[8],energy=p[9];
    float dx=x1-x0,dy=y1-y0,len=std::hypot(dx,dy);
    if(len<.02f || energy<.001f) return;
    float ux=dx/len,uy=dy/len;
    float step=ux*vx+uy*vy;
    float cross=ux*vy-uy*vx;
    float sx=sigma+.5f*std::abs(vx),sy=sigma+.5f*std::abs(vy);
    int left=std::max(0,int(std::min(x0,x1)-sx));
    int right=std::min(w,int(std::max(x0,x1)+sx)+1);
    int top=std::max(0,int(std::min(y0,y1)-sy));
    int bottom=std::min(h,int(std::max(y0,y1)+sy)+1);
    for(int y=top;y<bottom;++y){for(int x=left;x<right;++x){
        float u=ux*(x-x0)+uy*(y-y0),v=ux*(y-y0)-uy*(x-x0);
        float lo=-.5f,hi=.5f;
        if(std::abs(step)<.001f) {
            if(u<0.f || u>len) continue;
        } else {
            float a=u/step,b=(u-len)/step;
            lo=std::max(lo,std::min(a,b));
            hi=std::min(hi,std::max(a,b));
            if(lo>=hi) continue;
        }
        float tau=0.f;
        if(std::abs(cross)<.001f) tau=(hi-lo)*std::max(0.f,1.f-std::abs(v)/sigma);
        else {
            float a=triangle((v-cross*lo)/sigma),b=triangle((v-cross*hi)/sigma);
            tau=std::max(0.f,sigma*(a-b)/cross);
        }
        if(tau<.0001f) continue;
        float mid=.5f*(lo+hi);
        float q=(u-step*mid)/len;
        float d=near+(far-near)*q;
        int index=y*w+x;
        float limit=depth[index];
        if(limit>0.f && d>limit) continue;
        float power=tau*energy;
        out[4*index]+=power*p[10];
        out[4*index+1]+=power*p[11];
        out[4*index+2]+=power*p[12];
        out[4*index+3]+=power;
    }}
}
}

extern "C" void stalks(int w,int h,int count,const float* vertices,const float* depth,float* out) {
    for(int j=0;j<count;j++) blade(w,h,vertices+13*j,depth,out);
}
