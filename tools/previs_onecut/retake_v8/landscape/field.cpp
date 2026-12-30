// 草原の光。太陽に向いた雲の下面を、稜線の各点からもう一度見る。
// 原画の地物と同じ単位 (m)。稜線の出現時は山だけを持ち上げる既存アニメを除く。
#include "day.cpp"

namespace {
float headShadow(P q,float t) {
    P km=orient(q)*.001f;
    float lo=(2.32f+.011f*t-km.y)/solar.y;
    float hi=(3.64f+.011f*t-km.y)/solar.y;
    if(lo<=0.f || km.z+lo*solar.z>1.18f || km.z+hi*solar.z<.24f) return 0.f;
    constexpr int count=12;
    float step=(hi-lo)/count;
    float shadow=0.f;
    for(int i=0;i<count;i++) shadow+=head(km+solar*(lo+(i+.5f)*step),t,3);
    return 1.f-std::exp(-6.1f*shadow*step);
}

float sunBreak(P q,P dir,float t,int n) {
    // 低い散雲の光。風上に遡り、斜めの影を地形と草面の高さに沿わせる。
    float along=q.x*dir.x+q.y*dir.y-q.z*dir.z;
    float cross=q.y*dir.x-q.x*dir.y;
    float u=cross*.053f-.071f*t;
    float v=along*.016f+.013f*t;
    float shear=value({u*.71f+3.2f,v*.71f-.37f,8.91f});
    float patch=fbm({u+shear*1.37f,v+shear*.73f,11.4f},n);
    return ease((patch-.31f)*2.87f);
}

float mist(P q,float t) {
    // 盆地に残る薄霧。高い尾根や強く風を受ける山腹には溜まらない。
    if(q.z>60.f) return 0.f;
    float u=q.x*.015f-.037f*t;
    float v=q.y*.014f-.019f*t;
    float variation=fbm({u,v,.11f*q.z+.78f},3);
    return ease((variation-.247f)*1.93f)*ease((55.f-q.z)*.0194f);
}

void landRay(P eye,P ray,float d,int material,float t,P dir,float* out) {
    if(!material || (material>=4 && material!=5)) return;
    P q=eye+ray*d;
    out[0]=sunBreak(q,dir,t,4);
    if(material==2) {
        out[1]=headShadow(q,t);
        // 風化が進んだ水平の弱層。灰茶の斜面を、切り立った岩肌から分ける。
        float cut=fbm({q.x*.021f,q.y*.024f,q.z*.061f},3);
        float bed=fbm({q.x*.057f,q.y*.065f,.227f*q.z+cut*.83f},3);
        out[3]=ease((bed-.36f)*3.07f);
    }
    if(d>18.f) {
        constexpr int count=6;
        float mass=0.f;
        // 標高が芝生に近い斜面にだけ、手前から奥までを複数点で積分。
        for(int i=0;i<count;++i){
            P h=eye+ray*(d*(i+.5f)/count);
            float fog=mist(h,t);
            if(fog>.001f) mass+=fog*(.46f+.54f*sunBreak(h,dir,t,2));
        }
        out[2]=mass/count*ease((d-18.f)*.0052f);
    }
}
}

extern "C" void terrain(int w,int h,const float* camera,float lift,float time,
                       const float* light,const float* depth,const uint8_t* tag,float* out) {
    P eye=vec(camera)+P{0.f,0.f,24.f-lift};
    P start=vec(camera+3), right=vec(camera+6),down=vec(camera+9);
    P dir=vec(light);
    for(int j=0;j<h;++j) {
        P row=start+down*float(j);
        for(int i=0;i<w;++i) {
            int k=j*w+i;
            landRay(eye,row+right*float(i),depth[k],tag[k],time,dir,out+4*k);
        }
    }
}
