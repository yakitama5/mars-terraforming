// 水平線の雲。広角の水際用に低い雲堤を足し、光の方向にも密度を積分する。
#include "../retake_v7/skies/troposphere.cpp"

namespace {
float square(float x) { return x*x; }

float density(P q,int detail) {
    if(q.z<.67f || q.z>3.68f || q.y<1.71f || q.y>10.22f) return 0.f;
    float swell=fbm({q.x*.74f+21.34f,q.y*.58f+14.213f,q.z*.93f+1.68f},3);
    float top=1.09f+.45f*swell;
    float x=q.x+.78f*swell;
    top+=1.63f*std::exp(-square((x+1.18f)*.88f)-square((q.y-3.72f)*.70f));
    top+=.97f*std::exp(-square((x-3.86f)*.66f)-square((q.y-5.7f)*.68f));
    top+=.67f*std::exp(-square((x+.38f)*.61f)-square((q.y-7.2f)*.68f));
    float profile=ease((q.z-.68f-.33f*swell)*4.4f)*
        ease((top-q.z+.83f*(swell-.42f))*3.4f)*
        ease((q.y-1.7f)*1.1f)*ease((10.22f-q.y)*.76f);
    if(profile<.008f) return 0.f;
    P p={q.x*2.45f-3.22f,q.y*2.25f-17.97f,q.z*2.62f+swell*.64f};
    float detailField=fbm(p,detail);
    return profile*ease((detailField+.54f*(swell-.5f)-.407f-.23f*(1.-profile))*5.76f);
}

void raymarch(P o,P d,float t,float* px) {
    if(d.z<.072f || d.y<.33f) return;
    float a=std::max(1.72f/d.y,.665f/d.z);
    float b=std::min(10.22f/d.y,3.70f/d.z);
    if(a>=b) return;
    int n=std::max(16,int(13.f*(b-a)));
    float step=(b-a)/n;
    // 風と地球からの低い散乱光。段ごとの乱数を固定し、時間方向を不連続にしない。
    o.x-=t*.013f;
    o.y+=t*.0064f;
    constexpr P sun={.42f,.50f,.757f};
    float light=0.f,pass=1.f;
    for (int j=0; j<n && pass>.009f; ++j){
        P p=o+d*(a+(j+.5f)*step);
        float rho=density(p,7);
        if(rho<.0004f) continue;
        float shadow=.12f*density(p+sun*.081f,4)+.24f*density(p+sun*.239f,4)
          +.43f*density(p+sun*.614f,3)+.66f*density(p+sun*1.24f,3);
        float scatter=(.09f+.12f*ease((p.z-.94f)*.9f)+.94f*std::exp(-6.6f*shadow))*
                      ease((p.z-.67f)*1.51f);
        float absorption=1.f-std::exp(-step*rho*6.3f);
        light+=pass*absorption*scatter;
        pass*=1.f-absorption;
    }
    px[0]=1.f-pass;
    px[1]=light;
}
}

extern "C" void banks(int width,int height,const float* camera,float time,int jobs,float* layer) {
    P eye=vec(camera)*.001f;
    P start=vec(camera+3),right=vec(camera+6),down=vec(camera+9);
    std::vector<std::thread> tasks;
    for(int i=0;i<jobs;++i) tasks.emplace_back([&,i] {
        for(int y=i;y<height;y+=jobs) {
            P origin=start+down*float(y);
            for(int x=0;x<width;++x) {
                P r=(origin+right*float(x)).unit();
                raymarch(eye,r,time,layer+2*(y*width+x));
            }
        }
    });
    for(auto& task:tasks) task.join();
}
