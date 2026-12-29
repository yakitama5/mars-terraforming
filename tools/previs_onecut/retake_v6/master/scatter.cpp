// 既存VDBを局所Yのセル中心で積分する。入力行は雲空間の出発点、画像の原点、列と行の微分。
// 視線の飛程は世界単位へ戻し、散乱光は手前の透過率を掛けながら足す。
#include <cmath>
#include <algorithm>

static inline float ease(float t) {
    t=std::clamp(t,0.f,1.f);
    return t*t*t*(10.f+t*(-15.f+6.f*t));
}

extern "C" void integrate(int w,int h,const float* g,const float* p,float* out){
    constexpr int SX=152, SZ=152*1024;
    const float ox=p[0],oy=p[1],oz=p[2],base=p[12],scale=p[13],coefficient=p[14];
    for(int i=0;i<h;++i){
        for(int k=0;k<w;++k){
            const int id=4*(i*w+k);
            const float dx=p[3]+p[6]*k+p[9]*i;
            const float dy=p[4]+p[7]*k+p[10]*i;
            const float dz=p[5]+p[8]*k+p[11]*i;
            if(dy<=0.f)continue;
            const float a=dx/dy,b=dz/dy;
            const float t=-38.f-oy;
            float s=ox+t*a+512.f;
            float v=oz+t*b+48.f;
            if(std::max(v,v+75*b)<1.f||std::min(v,v+75*b)>94.f||
               std::max(s,s+75*a)<1.f||std::min(s,s+75*a)>1022.f)continue;
            float wx=p[15]+p[18]*k+p[21]*i,wy=p[16]+p[19]*k+p[22]*i,wz=p[17]+p[20]*k+p[23]*i;
            const float length=std::sqrt(wx*wx+wy*wy+wz*wz);
            float z=(p[24]+wz/dy*t-base)*scale;
            const float dzStep=wz/dy*scale;
            const float ds=length/dy*coefficient;
            if(std::max(z,z+75*dzStep)<=0.f)continue;
            float tau=0.f,light=0.f,weight=0.f,front=0.f;
            for(int j=0;j<76;++j,s+=a,v+=b,z+=dzStep){
                if(!(s>=0.f&&s<1023.f&&v>=0.f&&v<95.f&&z>0.f))continue;
                int x=int(s),q=int(v);
                float r=s-x,f=v-q;
                const float* u=g+(SZ*q+SX*x+2*j);
                auto blend=[&](int n){
                    return (1.f-f)*((1.f-r)*u[n]+r*u[n+SX])+
                            f*((1.f-r)*u[n+SZ]+r*u[n+SZ+SX]);
                };
                float depth=blend(0);
                if(depth<1.e-7f)continue;
                float l=ds*ease(z);
                float dist=l*depth;
                // 以降の項は材質中の多重散乱を増やさず、元の銀色の反射を透過させる。
                float tr=std::exp(-tau-.5f*dist);
                float added=l*blend(1)*tr;
                light+=added;
                weight+=tr*dist;
                front+=tr*dist*(s-512.f);
                tau+=dist;
            }
            out[id]=tau;
            out[id+1]=light;
            out[id+2]=weight>1.e-5f?front/weight:0.f;
            out[id+3]=wz/length;
        }
    }
}
