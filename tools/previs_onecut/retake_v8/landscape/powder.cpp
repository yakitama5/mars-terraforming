// 進行方向の逆を +x、足の右を +y、足元の斜面から上を +z に採る。
// 先に草や毛・足に達した光線は、その先の砂を加算しない。
#include "../../retake_v7/skies/troposphere.cpp"

namespace {
struct Trace {
    P x, y, z, offset;
    float age, power, phase, front, back, width, height;
    P local(P v) const { return {x.dot(v),y.dot(v),z.dot(v)}; }
};

bool clip(float a,float v,float low,float high,float &lo,float &hi) {
    if(std::abs(v)<1.e-6f) return a>=low && a<=high;
    float enter=(low-a)/v,leave=(high-a)/v;
    lo=std::max(lo,std::min(enter,leave));
    hi=std::min(hi,std::max(enter,leave));
    return hi>lo;
}

float wake(const Trace &s,P p,float &scatter) {
    float f=(p.x+s.front)/(s.front+s.back);
    float h=p.z/s.height;
    // 幅と高さは踵の後ろへ広がる。高い部分から後方と風下へ流れ、薄く千切れる。
    float dt=s.age;
    float a=p.x-.92f*dt-.63f*dt*h;
    float b=p.y+.154f*dt;
    P u{a*2.5f+s.phase,b*3.9f+.38f*s.phase,p.z*5.7f-.74f*dt};
    float roll=value(u)-.5f;
    float v=(p.y+.123f*dt)/s.width+.325f*roll;
    float core=.14f+.32f*ease(.6f+dt)-.21f*ease(.27f+dt);
    float opening=ease((.6f+.39f*f-std::abs(v))*3.9f);
    float rim=ease((1.f-std::abs(p.y)/s.width)*5.f);
    float taper=ease(f*4.6f)*ease((1.f-f)*2.3f)*rim*opening;
    if(taper<=0.f) return 0.f;
    float ripple=fbm({a*5.33f+.72f*roll,b*9.3f+s.phase,p.z*12.26f-.71f*roll},4);
    float swirl=ease((.49f+roll*.73f+(ripple-.5f)*.88f-.23f)*2.09f);
    float edge=.22f+.51f*swirl+.25f*f;
    float crown=ease((edge-h)*2.8f)*ease(h*8.f);
    // 足裏の影を残し、外へ押し出された砂だけに逆光を回す。
    float hollow=ease((std::sqrt(p.x*p.x+p.y*p.y)*2.5f-.19f)*2.3f);
    float trail=ease(f*2.5f)*ease((1.f-f)*1.87f);
    float grain=.2f+.80f*ease((ripple-.32f)*2.68f+.28f*roll);
    scatter=.13f+.87f*ease(h+.23f*v+.43f*ripple-.05f);
    return taper*crown*(core+.92f*swirl)*grain*hollow*(.57f+.43f*trail);
}

void rayDust(const Trace &s,P ray,float distance,float *tau) {
    P start=s.offset, speed=s.local(ray);
    float enter=.075f,leave=distance>0.f?distance:120.f;
    if(!clip(start.z,speed.z,0.f,s.height,enter,leave) ||
       !clip(start.x,speed.x,-s.front,s.back,enter,leave) ||
       !clip(start.y,speed.y,-s.width,s.width,enter,leave)) return;
    int count=std::clamp(int(8.f+13.f*(leave-enter)),8,32);
    float step=(leave-enter)/count;
    float path=0.f, light=0.f;
    for(int i=0;i<count;i++) {
        P q=start+speed*(enter+(i+.5f)*step);
        float scattering=0.f;
        float mass=wake(s,q,scattering);
        path+=mass;
        light+=scattering*mass;
    }
    float optical=step*s.power*std::sqrt(ray.dot(ray));
    tau[0]+=path*optical;
    tau[1]+=light*optical;
}
}

extern "C" void lift(int w,int h,const float* camera,int count,const float* plumes,
                      const float* depth,float* out) {
    P eye=vec(camera),start=vec(camera+3),right=vec(camera+6),down=vec(camera+9);
    for(int j=0;j<count;j++) {
        const float* p=plumes+18*j;
        P x{-p[3],-p[4],0.f}, y{p[4],-p[3],0.f};
        P z=P{0.f,0.f,1.f}+x*(-p[5])+y*(-p[6]);
        float scale=1.f/p[7];
        Trace s{x*scale,y*scale,z*scale,{},p[8],p[9],p[10],.31f,p[11],p[12],p[13]};
        s.offset=s.local(eye+vec(p)*(-1.f));
        int left=std::max(0,int(p[14])),top=std::max(0,int(p[15]));
        int end=std::min(w,int(p[16])+1),bottom=std::min(h,int(p[17])+1);
        for(int y=top;y<bottom;++y) {
            P edge=start+down*float(y);
            for(int x=left;x<end;x++)
                rayDust(s,edge+right*float(x),depth[x+w*y],out+2*(x+w*y));
        }
    }
}

extern "C" void drift(int w,int h,int count,const float* points,const float* depth,float* out) {
    // 粒子の大きさ、錯乱円、露光中の線分を分離。散乱光の積分値は粒径で決まる。
    for(int j=0;j<count;j++){
        const float* p=points+j*7;
        float x=p[0]-.5f,y=p[1]-.5f,d=p[2],dx=p[3],dy=p[4],s=p[5];
        float coef=.5f/(s*s);
        float length=std::sqrt(dx*dx+dy*dy);
        int samples=std::max(1,std::min(48,int(std::ceil(length/s))));
        float amt=p[6]/samples;
        for(int i=0;i<samples;i++) {
            float a=(i+.5f)/samples-.5f;
            float u=x+dx*a,v=y+dy*a;
            int left=std::max(0,int(u-s*2.81f)),right=std::min(w,int(u+s*2.81f)+1);
            int top=std::max(0,int(v-s*2.81f)),bottom=std::min(h,int(v+s*2.81f)+1);
            for(int r=top;r<bottom;r++) {
                float sy=(r-v)*(r-v);
                for(int c=left;c<right;c++) {
                    int k=c+r*w;
                    float clip=depth[k];
                    if(clip>0.f && d>=clip) continue;
                    float s2=(sy+(c-u)*(c-u))*coef;
                    if(s2<4.f) out[k]+=amt*std::exp(-s2);
                }
            }
        }
    }
}
