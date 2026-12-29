// 月光の下の雲の小さな層。地球の曲率、V7の夕景と同じ単位とノイズを使う。
#include "troposphere.cpp"

namespace {
constexpr P moon={-.8828f,.4498f,.1328f};

P crosswind(P p,float t) {
    const float a=level(p)-2.34f;
    return P{.454f*p.x+.891f*p.y-(.0152f+.018f*a)*t,
             -.891f*p.x+.454f*p.y-16.f-.004f*t,a};
}

float density(P p,float t,int depth) {
    P q=crosswind(p,t);
    if(q.z<-.21f||q.z>.214f) return 0.f;
    float stripe=fbm({q.x*.294f+4.18f,q.y*.46f-6.3f,q.z*.38f+3.65f},3);
    q.z+=.053f*(stripe-.481f);
    const float profile=ease((q.z+.18f)*13.f)*ease((.177f-q.z)*8.1f);
    if(profile==0.f) return 0.f;
    float u=.762f*q.x-.647f*q.y, v=.647f*q.x+.762f*q.y;
    float wave=fbm({.89f*u-6.8f+stripe,1.67f*v+.27f,1.48f*q.z-4.2f},3);
    P cells={.89f*u+4.5f*wave+.532f*q.z,3.17f*v+wave-5.5f*q.z,6.1f*q.z+88.22f};
    float structure=fbm(cells,depth);
    return profile*ease(5.9f*(.59f*structure+.213f*wave+.197f*stripe-.483f));
}

float anvil(P view,float t) {
    float result=0;
    for(int i=0;i<4;++i) {
        const float h=4.105f+.035f*i;
        P p=view*distance(view.z,h);
        P q=crosswind(p,t*.92f);
        float warp=fbm({.085f*q.x,.146f*q.y,38.2f},4);
        float bulk=fbm({.133f*q.x+.104f*q.y,.724f*q.y+.156f*q.x+2.642f*warp,15.31f},4);
        float trail=fbm({-.447f*q.x+.2f*i,2.041f*q.y+.727f*q.x+8.1f*warp,.17f*q.x+.117f*i},5);
        result+=ease(4.1f*(.52f*bulk+.48f*trail-.461f));
    }
    return .25f*result;
}

void integrate_lane(P dir,float t,float dusk,float *value) {
    if(dir.z<.013f) return;
    const float start=distance(dir.z,2.128f);
    const float end=distance(dir.z,2.56f);
    if(start>68.f) return;
    const int count=std::min(51,11+int((end-start)*6.8f));
    const float dx=(end-start)/count;
    const P sun={-.872f,-.48f,.089f};
    const P light=(moon*(1.f-dusk)+sun*dusk).unit();
    float trans=1.f,visible=0.f;
    for(int j=0;j<count;++j) {
        P p=dir*(start+(float(j)+.5f)*dx);
        float rho=density(p,t,5);
        if(rho<.0001f) continue;
        const float shadow=.043f*density(p+light*.025f,t,3)+.117f*density(p+light*.113f,t,3)+
                     .268f*density(p+light*.317f,t,3)+.545f*density(p+light*.69f,t,3);
        float illuminated=std::exp(-8.5f*shadow);
        float hit=1.f-std::exp(-rho*2.76f*dx);
        visible+=trans*hit*illuminated;
        trans*=1.f-hit;
    }
    const float amount=ease((dir.z-.018f)*11.f)*ease((68.f-start)*.071f);
    value[0]=(1.f-trans)*amount;
    value[1]=visible*amount;
    value[2]=anvil(dir,t)*amount;
}
}

extern "C" void moonlit(int w,int h,const float* basis,float time,float sunset,int jobs,float* layers) {
    P start=vec(basis),right=vec(basis+3),down=vec(basis+6);
    std::vector<std::thread> tasks;
    for(int i=0;i<jobs;++i) tasks.emplace_back([&,i] {
        for(int y=i;y<h;y+=jobs) {
            P origin=start+down*float(y);
            for(int x=0;x<w;++x) {
                P ray=(origin+right*float(x)).unit();
                integrate_lane(ray,time,sunset,layers+3*(y*w+x));
            }
        }
    });
    for(auto &task:tasks) task.join();
}
