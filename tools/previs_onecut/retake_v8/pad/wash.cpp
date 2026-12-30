// カメラへ回り込む放水蒸気。X は塔と直交する横方向、Y は発射台からレンズへの距離、Z は床上高（m）。
// V6 の数学・連続ノイズ・並列積分を共有。炎や火花を発生させる処理はこの層に入れない。
#include "../../retake_v6/plume27/transport.cpp"

namespace wash {
inline V axes(V p) {
    return {-0.9367497f*p.x-0.35f*p.y,-0.35f*p.x+0.9367497f*p.y,p.z};
}
struct Sample { float density, key, rim; };
inline Sample blend(Sample a, Sample b, float t) {
    return {lerp(a.density,b.density,t),lerp(a.key,b.key,t),lerp(a.rim,b.rim,t)};
}
struct Bank {
    static constexpr float dx=.096f, dz=.071f;
    static constexpr int X=422,Y=310;
    static constexpr V origin{-20.16f,2.1f,-.132f};
    float f, seconds, reach, swell, lift, release;
    int Z;
    std::vector<Sample> field;
    Bank(float tick, int workers):f(tick),seconds((tick-385.f)/30.f),
        reach(6.65f + .418f*(tick-397.f)),
        swell(ramp(tick,421.f,452.f)),
        lift(max(0.f,tick-448.8f)*(.055f+.0106f*max(0.f,tick-450.4f))),
        release(ramp(tick,505.f,481.f)) {
        Z=min(212,int((5.5f+lift)/dz)+2);
        field.resize(X*Y*Z);
        parallel(Z,workers,[&](int k) {
            for(int j=0;j<Y;j++){
                auto line=field.data()+(k*Y+j)*X;
                V p=origin+V{0,j*dx,k*dz};
                for(int i=0;i<X;i++) {
                    p.x=origin.x+i*dx;
                    line[i].density=extinction(p);
                }
            }
        });
        // 斜め上から入る日射。上層で吸収された光はその下の渦には届かない。
        for(int k=Z-1;k>=0;k--) {
            for(int j=0;j<Y;j++) {
                Sample *line=field.data()+(k*Y+j)*X;
                for(int i=0;i<X;i++) {
                    float sun=1.f;
                    if(k<Z-1 && i<X-1 && j>0) {
                        const Sample *u=line+i+Y*X;
                        sun=lerp(lerp(u[0].key,u[1].key,.56f),lerp(u[-X].key,u[1-X].key,.56f),.38f);
                    }
                    line[i].key=sun*exp(-.0907f*line[i].density);
                    // 巻き返す面をかすめる左上からの天空光。上を向いた渦の縁だけに届く。
                    float sky=1.f;
                    if(k<Z-1 && i>0 && j<Y-1) {
                        const Sample *u=line+i+Y*X;
                        sky=lerp(lerp(u[0].rim,u[-1].rim,.77f),lerp(u[X].rim,u[X-1].rim,.77f),.33f);
                    }
                    line[i].rim=sky*exp(-.114f*line[i].density);
                }
            }
        }
    }
    float extinction(V p) const {
        if(p.z<-.04f || p.y>reach+5.f)return 0.f;
        // 排気溝を出た蒸気の先端。中央は左右の畝より遅く、囲いの内側から開く。
        const float t=seconds;
        float x=p.x+.28f*t-.13f*sin(p.y*.7f);
        float d=sqrt(x*x+p.y*p.y);
        float wing=ramp(std::abs(x),1.4f,8.f);
        float bend=.37f*sin(.91f*x-.77f*t)+.3f*cos(1.74f*x+.3f*t);
        float front=reach+2.15f*wing+bend*1.46f-d;
        if(front < -2.9f)return 0.f;
        float low=ramp(f,393.f,413.f);
        // 薄い底層、渦巻く先端、左右の肩。レンズ直前に達した流れは上へ折り返す。
        float head=1.04f+.93f*swell+.64f*wing;
        float up=ramp(p.y,17.4f,25.5f)*ramp(33.f-p.y,0.2f,4.5f);
        float roll=lift*up;
        float shoulder=.44f*sin(.84f*x-.79f*t)+.26f*cos(.57f*p.y+.82f*x-2.5f*t);
        float ripple=.26f*sin(.63f*p.y-4.3f*t+.49f*x)*cos(.31f*p.y+1.2f*x+.38f*t);
        float height=.34f+.24f*low+(.43f+.62f*wing)*low+.67f*swell+ripple+
                     (.31f+.24f*wing)*exp(-.32f*sq(front-1.35f))+shoulder*(.57f+.3f*swell)
                     + roll + .14f*wing*roll+.27f*up*exp(-.5f*sq(x+.53f));
        float forward=ramp(f,448.f,469.f)*up;
        float cap=height+2.f+forward*2.f-p.z;
        if(cap<0.f)return 0.f;
        // 小渦は別の速さで巻き込み、薄い部分を裂く。座標は前コマに依存しない。
        float r=front-head;
        float h=p.z-(.55f*head+roll*.83f);
        float swirl=(1.76f*t+.35f*sin(x))/(1.f+.3f*sq(h)+.23f*sq(r));
        float sn=sin(swirl),cs=cos(swirl);
        V v=V{x*.79f,(r*cs-h*sn)*.64f,(r*sn+h*cs)*.91f};
        V lazy=V{x*.94f,(p.y-3.16f*t)*.66f,(p.z-.79f*roll-.32f*t)*.85f};
        v=mix(v,lazy,lerp(ramp(front,2.f,7.f),1.f,ramp(f,435.f,454.f)));
        v=v+V{27.1f,11.93f,-4.59f};
        V u=v*.84f;
        V warp{noise(u),noise(u+V{4,-8,3}),noise(u+V{-7,2,6})};
        V q=v*.69f+warp*.98f;
        float large=noise.f(q);
        float detail=noise.f(q*2.27f+V{.33f*t,-.51f*t,.22f*t});
        float ragged=large+.38f*detail;
        float thickness=front + ragged*1.79f - .37f*sq(max(p.z-.5f*head,0.f))*(1.f-forward);
        // レンズ下を通過中は側方の波頭を床に沿わせ、巻き上がる直前の跳ね返りを抑える。
        float skid=up*ramp(f,433.f,446.f)*ramp(f,459.f,450.f);
        float crest=height-p.z+ragged*(1.68f+forward*1.14f-.49f*skid)-.32f*skid*wing;
        // 地面を進んだ右肩が先に反転し、左前方へ押し寄せる。渦の中と外で
        // 進行方向と速さを変える。薄く広がる層は進行方向の窪みで途切れる。
        float surge=0.f;
        if(f>440.f && f<474.f && p.y>22.f && p.z>1.6f) {
            float df=f-463.62f;
            float turn=ramp(f,440.f,453.f)*ramp(f,474.f,467.f)*ramp(p.y,22.f,25.f);
            float sky=ramp(p.z,1.6f,3.5f);
            float side=ramp(p.x,-1.92f,-.36f)*ramp(p.x,2.71f,1.06f);
            // 畝を床近くから連続して持ち上げ、波の背がレンズの高さを越えた後は緩める。
            float dz=p.z-4.68f-.102f*df+0.0094f*sq(max(0.f,458.f-f));
            float rise=ramp(df,4.f,-.5f);
            float back=p.y-27.02f-.052f*df;
            float trough=side*sky*ramp(f,469.f,462.29f)*ramp(f,449.f,456.f);
            crest-=turn*trough*(1.51f+.58f*ramp(p.y,26.f,29.f));
            V lock{.78f*(p.x+.128f*df),back*1.07f,dz*1.36f};
            float spiral=.34f*noise.f(lock+V{.14f*df,2,1})+.103f*noise.f(lock*2.07f+V{7,.061f*df,3});
            float tip=p.x+.123f*df-.221f+.038f*sin(.61f*df+dz)*rise
                      +.211f*sin(4.52f*dz+.02f*df+.53f)+.255f*sin(4.f*back+dz-.081f*df)-.372f*dz
                      -.37f*sq(back+.24f*dz)-.29f*sq(dz+.16f)+.216f*ragged+spiral*.9f
                      +.125f*noise.f(lock*3.67f+V{1.f,-2,.047f*df})
                      +.086f*noise.f(lock*5.74f+V{9.3f,-6,.089f*df});
            surge=turn*ramp(tip,-.133f,.098f)*ramp(p.z,1.6f,2.4f)*(3.98f+2.1f*ragged);
        }
        if((crest<=-.31f && surge<=0.f) || thickness<=-.34f)return 0.f;
        float frontWeight=ramp(thickness,-.33f,.65f);
        float envelope=frontWeight*ramp(crest,-.31f,.47f);
        surge*=frontWeight*ramp(cap,0.f,.36f);
        float sheath=ramp(d,5.76f,7.75f)*ramp(p.z,-.033f,.072f)*ramp(f,389.f,402.f);
        float billow=max(.09f,1.f+1.09f*large+.86f*detail);
        float dense=ramp(crest,.37f,1.75f);
        float gain=lerp(.79f,1.92f,forward);
        return sheath*(envelope*gain*(billow+.48f*dense)+surge);
    }
    Sample at(V p) const {
        V a=(p-origin)*V{1.f/dx,1.f/dx,1.f/dz};
        if(a.x<0 || a.y<0 || a.z<0 || a.x>=X-1 || a.y>=Y-1 || a.z>=Z-1)return {0,1,1};
        int x=int(a.x),y=int(a.y),z=int(a.z);
        float tx=a.x-x,ty=a.y-y,tz=a.z-z;
        const Sample* s=field.data()+(z*Y+y)*X+x;
        auto plane=[&](const Sample* l) {
            return blend(blend(l[0],l[1],tx),blend(l[X],l[X+1],tx),ty);
        };
        return blend(plane(s),plane(s+Y*X),tz);
    }
    void trace(V eye,V ray,float depth,float seed,float *dst) const {
        float top=origin.z+dz*(Z-1);
        float a,b;
        // ハードウェアの最前面で積分を打ち切る。支持脚の縦の面にも適用する。
        if(!interval(eye,ray,{{-20.12f,2.2f,.0f},{20.12f,31.68f,top}},min(36.f,depth),a,b))return;
        float trans=1.f;
        V sum{};
        const float near=ramp(f,451.f,476.f);
        const float ds=.118f;
        const float step=ds*norm(ray);
        float focus=0.f;
        for(float z=max(a,1.07f)+ds*seed;z<b && trans>.00026f;z+=ds) {
            V pt=eye+ray*z;
            Sample s=at(pt);
            if(s.density<.0001f)continue;
            V n=(pt+V{.71f*seconds,-4.41f*seconds,-1.85f*seconds-.82f*lift})*3.16f;
            V shear{noise(n),noise(n+V{5,-4,8}),noise(n+V{-6,11,1})};
            auto m=at(pt+shear*.145f);
            float fine=noise.f(n*1.52f+shear*1.74f);
            float sigma=m.density*max(.24f,1.f+.91f*fine);
            float alpha=1.f-exp(-sigma*step);
            float sun=sqrt(m.key);
            float floor=ramp(pt.z,.0f,1.76f);
            float y=(.067f+.138f*sun+.533f*m.key)*(.64f+.36f*floor);
            // 冷たい天空光、太陽、湿った鉄板からの照り返し。発光項を持たない。
            float warmth=(1.f-near)*min(1.f,1.28f*exp(-.057f*max(0.f,pt.y-7.f)));
            V tint=mix({.846f,.922f,1.064f},{1.037f,1.003f,.949f},sun);
            tint=tint*V{1.f+.37f*warmth,1.f+.087f*warmth,1.f-.19f*warmth};
            // 逆光の色は入射光の輝度を変えずに消す。内部で陰影による色の
            // 振れを残さず、濃度のむらや小さな影は単色の散乱光として保つ。
            if(f>446.f) {
                float cool=ramp(f,454.f,473.f);
                float bias=.097f*(1.f-cool);
                float power=dot(tint,{.2126f,.7152f,.0722f});
                V diffuse=V{1.f+bias,1.f-.19631f*bias,1.f-bias}*power;
                tint=mix(tint,diffuse,ramp(f,446.f,461.f));
            }
            // 前方散乱の微細な明暗。密度と同じ微小渦に、ゆっくり巻く湿った塊を重ねる。
            V slide{.48f*seconds,-2.01f*seconds,-1.3f*seconds-.47f*lift};
            float eddy=noise.f((pt+slide)*2.28f+shear*.55f);
            float sheen=(.076f+.116f*ramp(z,17.f,3.f))*eddy+.118f*fine;
            float value=lerp(y,.269f+.093f*fine,.77f*near);
            value*=max(.5f,1.f+sheen*(1.7f-.85f*near));
            if(f>437.f && f<476.f) {
                float shoulder=ramp(pt.x,.1f,1.6f)*ramp(pt.y,20.f,25.f)*ramp(f,437.f,445.f)*ramp(f,459.f,453.f);
                float k=ramp(f,449.f,458.f)*ramp(f,476.f,465.f)*ramp(pt.y,20.f,25.f);
                float glow=.173f+.68f*sq(m.rim)+.134f*m.key+.06f*ramp(f,461.f,468.f);
                value=lerp(value,glow*max(.45f,1.f+.91f*sheen+.145f*eddy),.734f*k);
                // 右肩には床からの回り込みが残る。下層は直射の明滅より散乱光が支配的。
                float bounce=.239f+.274f*sq(m.rim)+.078f*m.key;
                bounce=lerp(bounce,.327f+.061f*m.rim,ramp(pt.z,3.43f,2.33f));
                value=lerp(value,bounce*(1.f+.81f*sheen),.98f*shoulder);
            }
            sum+=tint*(value*alpha*trans);
            focus+=z*alpha*trans;
            trans*=1.f-alpha;
        }
        // 露出している濡れ床だけに反射光の遮蔽と、蒸気の先端が落とす影を作る。
        if(trans>.005f && depth<32.f && f<452.f && ray.z<0.f) {
            V foot=eye+ray*depth;
            if(std::abs(foot.z)<.014f) {
                V reflected{ray.x,ray.y,-ray.z};
                float optical=0.f;
                for(float z=.125f;z<15.f && optical<3.9f;z+=.25f)
                    optical+=.25f*at(foot+reflected*z).density;
                float bounce=(1.f-exp(-optical))*ramp(depth,3.f,11.f);
                float shadow=1.f-at(foot+V{0,0,.14f}).key;
                float diffuse=.19f*bounce;
                dst[5]=diffuse+.28f*shadow;
                dst[6]=diffuse*(.26f-.19f*shadow);
            }
        }
        if(trans>.999999f)return;
        float raw=1.f-trans;
        float fade=release;
        if(fade<1.f) {
            float cloud=noise.f(ray*3.76f+V{.44f*seconds,-.81f*seconds,5});
            fade=sat(fade+4.f*fade*(1.f-fade)*(.39f*cloud+.137f*ray.z-.11f*ray.x));
        }
        // 近距離を通過した後も雲の内側で散乱光の濃淡が流れる。
        float drift=max(-.46f,min(.46f,1.25f*(.6f*noise.f((eye+ray*1.98f)*1.4f+V{1.22f*seconds,-2.1f*seconds,-2.63f*seconds})+
                    .4f*noise.f((eye+ray*3.44f)*1.94f+V{.7f*seconds,-1.71f*seconds,-3.66f*seconds}))));
        float gain=fade*(1.f+(.76f*near+.41f*(1.f-near)*ramp(focus/raw,10.f,1.5f))*drift);
        // レンズが蒸気に包まれる位置。別の高さからの返りを緩やかに加える。
        if(f>454.f) {
            float inner=ramp(f,454.f,467.f);
            V billows=eye+ray*2.65f+V{.52f*seconds,-1.85f*seconds,-1.45f*seconds};
            float eddy=noise.f(billows*4.3f+V{8.f,-18.f,4.f});
            gain+=fade*inner*(.218f+.55f*drift+.33f*eddy);
        }
        // 透過する暖かい光を距離と渦の筋で分け、蒸気に包まれるまでに中立に戻す。
        if(f>453.f && f<473.f) {
            float t=ramp(f,453.f,467.f)*ramp(f,473.f,465.f);
            float b=.060f*t*max(-.34f,min(.72f,drift+.32f*noise.f(ray*9.f+V{.88f*seconds,0,3.18f*seconds})));
            b=max(b,-.095f*ramp(f,473.f,454.f));
            sum=sum*V{1.f+b,1.f-.19631f*b,1.f-b};
        }
        dst[0]=sum.z*gain;dst[1]=sum.y*gain;dst[2]=sum.x*gain;
        dst[3]=raw*fade;dst[4]=focus*fade;
    }
};
}

extern "C" int ground(float p,int w,int h,int workers,const double* camera,const float* z,float *out) {
    if(w<1 || h<1 || workers<1 || p<380 || p>506)return 1;
    wash::Bank bank(p,workers);
    auto xyz=[&](int i){return wash::axes({float(camera[i]),float(camera[i+1]),float(camera[i+2])});};
    V eye=xyz(0),right=xyz(3),down=xyz(6),forward=xyz(9);
    float fx=camera[12],fy=camera[13];
    parallel(h,workers,[&](int j){
        for(int i=0;i<w;i++) {
            int k=j*w+i;
            V ray=forward+right*((i+.5f-.5f*w)/fx)+down*((j+.5f-.5f*h)/fy);
            bank.trace(eye,ray,z[k],rnd(17371u+uint32_t(k)),out+7*k);
        }
    });
    return 0;
}
