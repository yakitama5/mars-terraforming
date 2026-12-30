// 太陽に向かって昇る積雲と高い絹雲。座標はkm、時刻は秒。
// 水平軸を草原の主光の向きに揃え、被写体が同じ光を受けるようにする。
#include "../../retake_v7/skies/troposphere.cpp"

namespace {
constexpr P toward={.95371f,.30069f,0.f};
constexpr P side={.30069f,-.95371f,0.f};
constexpr P solar={0.f,.9205f,.39073116f};
P orient(P p) {return {p.dot(side),p.dot(toward),p.z};}

float head(P p, float t, int n) {
    float h=p.z;
    float x=p.x-t*(.031f-.027f*h);
    float y=p.y-t*.011f;
    // 海から来る湿った風が、山の裏で細切れに持ち上がる。低く平らな雲底。
    float top=.808f+.075f*x-.084f*(y-2.8f);
    float base=.639f+.049f*x-.065f*(y-2.8f);
    if(h<base-.05f || h>top+.27f || y<2.32f || y>3.64f) return 0.f;
    float arc=ease((y-2.32f)*5.f)*ease((3.64f-y)*2.3f);
    float noise=fbm({x*1.44f+8.1f,y*1.58f-4.77f,h*3.1f+1.06f},3);
    float line=h-base+.059f*(noise-.5f);
    float veil=ease((line+.043f)*16.f)*ease((top-h+.48f*(noise-.43f))*9.f);
    if(veil<.002f) return 0.f;
    float swirl=fbm({x*5.8f+.43f*noise,y*6.51f-.31f*noise,line*9.27f+noise*.4f},n);
    float cell=.46f*noise+.54f*swirl;
    return arc*veil*ease((cell-.573f)*14.6f);
}

float brush(P eye,P d,float t) {
    if(d.z<.1f) return 0.f;
    float w=0.f;
    for(int j=0;j<4;j++){
        float z=5.2f+j*.075f;
        P p=eye+d*distance(d.z,z-eye.z);
        float u=p.x-t*.05f;
        float v=p.y+.77f*u+.18f*j-t*.02f;
        if(v>20.f || v<8.f) continue;
        float bend=fbm({.139f*u,.17f*v,9.876f},3);
        float fibril=fbm({.25f*u+5.31f,v*.82f+2.5f*bend+1.14f,.073f*u+11.49f},5);
        float window=ease((v-8.f)*.35f)*ease((20.f-v)*.35f);
        w+=ease((fibril-.436f-.14f*bend)*5.1f)*window;
    }
    return .25f*w;
}

// 風上に張り出した雲底は乾いた空気を巻き込む。地表の大きな投影には
// headの光学厚を残し、カメラに近い小さな粒の密度と陰だけをここで解く。
float lowWind(P p,float t,float &lit) {
    float h=p.z;
    float x=p.x-t*(.031f-.027f*h);
    float y=p.y-t*.011f;
    float base=.639f+.049f*x-.065f*(y-2.8f);
    float level=h-base;
    if(level>.16f || y>3.02f) return 1.f;
    float front=ease((3.02f-y)*2.37f)*ease((.16f-level)*21.f);
    float drift=fbm({x*10.2f-3.5f, y*6.95f+9.44f, h*16.48f-8.7f},4);
    float lobe=.27f*(drift-.50f);
    float broken=ease((level+lobe+.023f)*9.4f);
    float shade=ease((.116f-level-.41f*lobe)*7.3f)*front;
    lit*=1.f-.75f*shade;
    return mix(1.f,.05f+.95f*broken,front);
}

void dayRay(P eye,P d,float t,float* out) {
    if(d.z<.043f || d.y<.38f) return;
    out[2]=brush(eye,d,t)*ease((d.y-.38f)*3.46f);
    float lo=(2.32f+.011f*t-eye.y)/d.y;
    float hi=(3.64f+.011f*t-eye.y)/d.y;
    if((eye.z+lo*d.z)>1.26f || (eye.z+hi*d.z)<.24f) return;
    float transmission=1.f,light=0.f,shadow=0.f;
    constexpr int count=23;
    float step=(hi-lo)/count;
    float shine=0.f, dark=0.f;
    for(int i=0;i<count;i++){
        P p=eye+d*(lo+(i+.5f)*step);
        float rho=head(p,t,5);
        if(rho<.0001f) continue;
        float shade=.079f*head(p+solar*.037f,t,3)+.126f*head(p+solar*.132f,t,3)
                   +.176f*head(p+solar*.266f,t,3)+.28f*head(p+solar*.515f,t,3);
        float direct=std::exp(-11.f*shade);
        float hit=(1.f-std::exp(-6.1f*rho*step))*transmission;
        light+=direct*hit;
        shadow+=(1.f-direct)*hit;
        transmission-=hit;
        float beam=direct;
        float clump=hit*lowWind(p,t,beam);
        shine+=beam*clump;
        dark+=(1.f-beam)*clump;
    }
    float edge=ease((d.y-.38f)*5.85f)*ease((d.z-.043f)*31.f);
    out[0]=light*edge;
    out[1]=shadow*edge;
    out[3]=shine*edge;
    out[4]=dark*edge;
}
}

extern "C" void sunshine(int w,int h,const float* camera,float t,float* out) {
    P eye=orient((vec(camera)+P{0.f,0.f,24.f})*.001f);
    P start=orient(vec(camera+3)),right=orient(vec(camera+6)),down=orient(vec(camera+9));
    for(int y=0;y<h;++y) {
        P row=start+down*float(y);
        for(int x=0;x<w;++x) dayRay(eye,(row+right*float(x)).unit(),t,out+5*(x+w*y));
    }
}
