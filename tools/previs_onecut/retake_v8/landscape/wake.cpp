// 昇る月と海岸の間にある薄い風雲。V7 と同じ相関長の乱流を、低い2層に限って投影。
// 単位は km。高度 PSF や視線固定の模様にせず、レールと横風を別々に評価する。
#include "../../retake_v7/skies/troposphere.cpp"

namespace {
constexpr P east={.454f,.891f,0.f};
constexpr P north={-.891f,.454f,0.f};
constexpr P key={-.88318f,.45001f,.13223f};

float cloud(P p,float t,int layer,int depth) {
    // 重なりを分散する二つの雲列。先行する微細な筋ほど風が速い。
    float v=p.dot(north);
    float z=p.z;
    float u=p.dot(east)-t*(.011f+.019f*(z-.22f)+layer*.006f);
    float stripe=layer?.319f+.035f*(v-2.08f)+.046f*u : .299f-.024f*(v-3.56f)-.065f*u;
    float taper=layer?ease((v-1.68f)*6.f)*ease((2.49f-v)*5.f)
                     :ease((v-3.14f)*5.f)*ease((4.14f-v)*4.f);
    if(std::abs(z-stripe)>.070f || !taper) return 0.f;
    float base=fbm({u*3.24f+3.06f,v*3.18f-8.83f,z*11.f+17.48f},3);
    float offset=z-stripe+.062f*(base-.45f);
    float envelope=ease(1.1f-std::abs(offset)*21.5f);
    if(!envelope) return 0.f;
    float shear=u+offset*1.32f;
    float filament=fbm({shear*10.7f+.38f*base,v*12.6f+shear*2.7f,offset*59.f+.29f*base},depth);
    float profile=.65f*filament+.35f*base;
    float edge=layer?ease((.34f-u)*3.f):ease((u+.12f)*2.f);
    return taper*envelope*ease((profile-.438f)*4.85f)*(.22f+.78f*edge);
}

void expose(P eye,P dir,float t,float* out) {
    if(dir.z<.025f || dir.z>.305f || dir.dot(north)<.57f) return;
    float trans=1.f, direct=0.f;
    for(int j=1;j>=0;--j) {
        float d=dir.dot(north);
        float a=((j?1.68f:3.14f)-eye.dot(north))/d;
        float b=((j?2.49f:4.14f)-eye.dot(north))/d;
        float low=eye.z+a*dir.z,high=eye.z+b*dir.z;
        if(low>.45f || high<.16f) continue;
        constexpr int count=16;
        float step=(b-a)/count;
        for(int i=0;i<count;++i) {
            P p=eye+dir*(a+(i+.5f)*step);
            float rho=cloud(p,t,j,5);
            if(rho<1.e-5f) continue;
            float path=.042f*cloud(p+key*.019f,t,j,3)+.11f*cloud(p+key*.095f,t,j,3)
                       +.25f*cloud(p+key*.267f,t,j,3);
            float hit=1.f-std::exp(-rho*4.2f*step);
            direct+=trans*hit*std::exp(-path*15.f);
            trans*=1.f-hit;
        }
    }
    float horizon=ease((dir.z-.025f)*34.f)*ease((.305f-dir.z)*23.f)*ease((dir.dot(north)-.57f)*8.f);
    out[0]=(1.f-trans)*horizon;
    out[1]=direct*horizon;
}
}

extern "C" void scud(int w,int h,const float* camera,float t,float* out) {
    P eye=(vec(camera)+P{-58.5f,-45.f,8.f})*.001f;
    P start=vec(camera+3), right=vec(camera+6), down=vec(camera+9);
    for(int y=0;y<h;y++) {
        P edge=start+down*float(y);
        for(int x=0;x<w;x++)
            expose(eye,(edge+right*float(x)).unit(),t,out+2*(x+y*w));
    }
}
