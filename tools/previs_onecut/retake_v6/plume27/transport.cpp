// 低い気化雲と噴流の放射輸送。座標系は発射台原点、単位 m / s、色は線形 RGB。
// カメラ方向から手前の鋼材までだけを積分する。遮蔽物の奥にある光源の像は前に置かない。
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <limits>
#include <thread>
#include <vector>
namespace {
using std::min;
using std::max;
using std::exp;
using std::sqrt;
using std::sin;
using std::cos;
struct V {
    float x,y,z;
    V operator+(V b) const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(V b) const{return {x*b.x,y*b.y,z*b.z};}
    V operator*(float b) const{return {x*b,y*b,z*b};}
    V&operator+=(V b){x+=b.x;y+=b.y;z+=b.z;return *this;}
};
inline float sq(float x){return x*x;}
inline float sat(float v){return min(1.f,max(0.f,v));}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float norm(V a){return sqrt(dot(a,a));}
inline V unit(V a){return a*(1.f/max(1.e-6f,norm(a)));}
inline float lerp(float a,float b,float t){return a+t*(b-a);}
inline V mix(V a,V b,float t){return a+(b-a)*t;}
inline float smooth(float t){t=sat(t);return t*t*(3.f-2.f*t);}
inline float ramp(float x,float a,float b){return smooth((x-a)/(b-a));}
inline float rnd(uint32_t x){
    x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;
    return (x>>8)*(1.f/16777216.f);
}
template<class F> void parallel(int n,int threads,F action){
    std::atomic<int> index{0};std::vector<std::thread> team;
    for(int k=0;k<threads;k++)team.emplace_back([&]{
        for(;;){int z=index.fetch_add(1,std::memory_order_relaxed);if(z>=n)return;action(z);}
    });
    for(auto& t:team)t.join();
}
// 連続ノイズ。乱数は空間の格子に固定。露光毎のシードは使わない。
struct Noise{
    static constexpr int N=64,M=N-1;
    float v[N*N*N];
    Noise(){for(int i=0;i<N*N*N;i++)v[i]=rnd(i+19690716)-.5f;}
    float operator()(V p)const{
        float a=std::floor(p.x),b=std::floor(p.y),c=std::floor(p.z);
        int i=int(a),j=int(b),k=int(c);
        float x=smooth(p.x-a),y=smooth(p.y-b),z=smooth(p.z-c);
        auto line=[&](int q,int r){
            const float* row=v+((r&M)*N+(q&M))*N;
            return lerp(row[i&M],row[(i+1)&M],x);
        };
        return lerp(lerp(line(j,k),line(j+1,k),y),lerp(line(j,k+1),line(j+1,k+1),y),z);
    }
    float f(V p)const{
        float a=(*this)(p);
        p=V{p.y-p.z*.51f,p.z+p.x*.51f,p.x-p.y*.51f}*1.92f+V{19,14,-24};
        a+=.554f*(*this)(p);
        p=V{p.z-.3f*p.y,p.x+.4f*p.z,p.y-.37f*p.x}*2.07f;
        a+=.319f*(*this)(p)+.167f*(*this)(p*1.975f);
        return a;
    }
};
const Noise noise;
#include "../depth63/contact.hpp"
struct Box{V lo,hi;};
inline bool interval(V o,V v,const Box &box,float end,float &a,float &b){
    V inv{1.f/(v.x==0?1.e-9f:v.x),1.f/(v.y==0?1.e-9f:v.y),1.f/(v.z==0?1.e-9f:v.z)};
    V l=(box.lo-o)*inv,h=(box.hi-o)*inv;
    a=max(0.f,max(min(l.x,h.x),max(min(l.y,h.y),min(l.z,h.z))));
    b=min(end,min(max(l.x,h.x),min(max(l.y,h.y),max(l.z,h.z))));
    return b>a;
}
struct Voxel{float d=0,lit=0,glow=0,aux=0;};
inline Voxel interp(Voxel a,Voxel b,float t){
    return {lerp(a.d,b.d,t),lerp(a.lit,b.lit,t),lerp(a.glow,b.glow,t),lerp(a.aux,b.aux,t)};
}
struct Parcel{
    V center,size;
    float power;
};
struct Steam{
    static constexpr float cell=.214f;
    static constexpr int X=328,Y=165,Z=123;
    const V corner{-35.096f,-20.13f,-.2f};
    const Box box{corner+V{0,0,.21f},corner+V{X-1,Y-1,Z-1}*cell};
    std::vector<Parcel> jets;
    std::vector<Voxel> field;
    float t,fade,fire,frame,height;
    int threads;
    Steam(float f,float h,float pressure,int workers):
        t((f-75)/30),fade(ramp(f,75,108)*ramp(f,407,341)),fire(pressure),frame(f),height(h),threads(workers){
        if(fade<.00001f)return;
        // 押し出された気体。最初は水平方向へ、離れると大きな渦を巻いて上昇する。
        for(int side:{-1,1}){
            for(int id=0;id<38;id++){
                int seed=734*side+id*1927;
                auto r=[&](int n){return rnd(uint32_t(seed+n));};
                float born=.14f+id*.226f+.085f*r(0);
                float a=t-born;
                if(a<0||a>6.9f)continue;
                float h0=side>0?.71f:1.f;
                float e=ramp(a,0,.49f)*ramp(a,6.87f,4.65f)*ramp(born,8.6f,6.45f);
                float u=1.f-exp(-.67f*a);
                float z=.67f+a*(.84f+1.24f*r(1))+.34f*a*a;
                float x=side*(6.3f+u*(10.f+9.17f*r(2))+.92f*a);
                float y=-3.5f+(r(3)-.5f)*10.6f+u*(r(4)-.5f)*6.1f;
                float size=1.26f+a*(1.26f+.465f*r(5));
                float amount=(.76f+.55f*r(6))*e;
                jets.push_back({{x,y,z*h0},{size*1.21f,size*.94f,size*(1.06f+.52f*r(7))},amount});
                // 同一の渦の外縁。浮力で細い方が先行する。
                for(int j=0;j<3;j++){
                    float angle=6.283185f*r(8+j)+side*.66f*a;
                    V child{x+cos(angle)*size*.84f,y+sin(angle)*size*.94f,z*h0+size*(.395f+.64f*r(11+j))};
                    float radius=size*(.44f+.28f*r(15+j));
                    jets.push_back({child,{radius*1.12f,radius,radius*1.14f},amount*.88f});
                }
            }
            // 床近くの薄い湯気。支持腕の手前と奥に分かれ、外側へ流れる。
            for(int i=0;i<57;i++){
                int s=i*3167+237*side;
                float start=.176f*i+.15f*rnd(s),a=t-start;
                if(a<0||a>2.73f)continue;
                float e=ramp(a,0,.51f)*ramp(a,2.69f,1.74f)*ramp(start,9.f,7.1f);
                float w=1.08f+2.1f*a;
                jets.push_back({{side*(3.78f+(6.42f+3.62f*rnd(s+2))*a),4.38f+3.4f*rnd(s+3)+.91f*a,.28f+.74f*a},
                            {w*1.47f,w*.87f,w*(.29f+.411f*rnd(s+4))},e*.341f});
            }
        }
        field.resize(X*Y*Z);
        parallel(Z,threads,[&](int k){seed(k);});
        parallel(Z,threads,[&](int k){decorate(k);});
        parallel(Z,threads,[&](int k){shade(k);});
    }
    int index(int i,int j,int k)const{return (k*Y+j)*X+i;}
    V world(int i,int j,int k)const{return corner+V{float(i),float(j),float(k)}*cell;}
    void seed(int k){
        float z=corner.z+k*cell;
        for(auto &d:jets){
            float dz=sq((z-d.center.z)/d.size.z);
            if(dz>=1.f)continue;
            V b=(d.center-corner)*(1.f/cell),r=d.size*(1.f/cell);
            int lo=max(0,int(b.x-r.x)),hi=min(X-1,int(b.x+r.x)+1);
            for(int j=max(0,int(b.y-r.y));j<=min(Y-1,int(b.y+r.y)+1);j++){
                float e=1.f-dz-sq((j-b.y)/r.y);
                if(e<0)continue;
                for(int i=lo;i<=hi;i++){
                    float n=max(0.f,e-sq((i-b.x)/r.x));
                    field[index(i,j,k)].aux+=d.power*n*n;
                }
            }
        }
    }
    float sample(V p,bool aux)const{
        V q=(p-corner)*(1.f/cell);
        int i=int(q.x+.5f),j=int(q.y+.5f),k=int(q.z+.5f);
        if(unsigned(i)>=X||unsigned(j)>=Y||unsigned(k)>=Z)return 0;
        auto &v=field[index(i,j,k)];
        return aux?v.aux:v.d;
    }
    void decorate(int k){
        for(int j=0;j<Y;j++)for(int i=0;i<X;i++){
            V p=world(i,j,k);float x=std::abs(p.x);
            if(x<1.3f || p.z<0 || (x<5.6f&&p.z>4.6f))continue;
            auto &v=field[index(i,j,k)];
            if(v.aux<.00002f)continue;
            // 横に膨らむ渦は上空の雲に移る。粒の流れと密度変化を同じ時間軸で動かす。
            V u=p-V{std::copysign(2.53f,p.x),.363f,2.26f}*t;
            V v0=u*.249f;
            V offset{noise(v0),noise(v0+V{11,-23,4}),noise(v0+V{-3.2f,16.5f,-11.1f})};
            float v1=noise.f(v0*1.185f+offset*1.18f);
            float q=sample(p+offset*min(4.7f,1.19f+.51f*p.z),true);
            float ridge=std::abs(noise((u+offset*1.37f)*1.234f));
            float bulk=std::log1p(.391f*v.aux+.609f*q);
            float f=ramp(bulk+.754f*v1+.291f*ridge,.21f,.51f);
            float edge=ramp(x,1.5f,7.2f)*ramp(35.f-x,0.f,8.f)*ramp(p.z,0.f,.32f);
            edge*=ramp(p.z,25.86f,19.7f)*ramp(p.y,-19.9f,-12.6f)*ramp(p.y,14.7f,10.9f);
            edge*=ramp(std::hypot(p.x,p.y),5.83f,7.5f);
            v.d=mixing(u,t,p.z,bulk,ridge)*fade*f*edge*min(2.3f,bulk*4.1f)*(.66f+1.18f*(v1+.32f));
        }
    }
    void shade(int k){
        // 半透明の外縁へだけ日光が届く。温かい溝の面光源は雲の付け根に沿って透ける。
        for(int j=0;j<Y;j++)for(int i=0;i<X;i++){
            V p=world(i,j,k);auto& v=field[index(i,j,k)];
            if(v.d<1.e-6f)continue;
            V sun{.746f,-.413f,.519f};
            float tau=0;
            for(float r:{.27f,.59f,.99f,1.59f,2.44f,3.7f,5.48f,8.36f})tau+=sample(p+sun*r,false)*(.159f+.32f*r);
            float bounce=.063f+.123f*ramp(p.z,-.36f,12.f);
            v.lit=bounce+1.15f*exp(-1.21f*tau)+.25f*exp(-.258f*tau);
            V beam=V{0.f,3.16f,.83f}-p;
            float distance=norm(beam);
            V dir=unit(beam);
            float own=sample(p+dir*.4f,false)*.346f+sample(p+dir*1.22f,false)*.752f+
                    sample(p+dir*2.75f,false)*1.31f;
            v.glow=(.11f+.89f*exp(-own*.67f))*fire*(1.f-ramp(height,3.f,54.f))*
                   (56.f/(8.f+sq(distance*.613f)))*(.88f+.12f*sin(frame*.614f-.49f*p.z+.61f*p.x));
        }
    }
    Voxel lookup(V p)const{
        V q=(p-corner)*(1.f/cell);
        int i=int(q.x),j=int(q.y),k=int(q.z);
        if(unsigned(i)>=X-1||unsigned(j)>=Y-1||unsigned(k)>=Z-1)return {};
        int n=index(i,j,k);
        auto row=[&](int a){return interp(field[a],field[a+1],q.x-i);};
        auto plane=[&](int a){return interp(row(a),row(a+X),q.y-j);};
        return interp(plane(n),plane(n+X*Y),q.z-k);
    }
};
struct Pixel{V rgb;float trans;float heatx,heaty,jet,steam;};
// 原撮影に含まれる流体の光学厚さ。台座座標で三線形補間する。
// 撮影済みの散乱光は二重に発光させず、その手前の光だけを加える。
struct Foreground{
    const float* density;
    float gain;
    float lookup(V p)const{
        if(gain<=0.f)return 0.f;
        V st=(p-V{0.f,-5.f,12.f})*(1.f/.224f)+V{160.f,108.f,72.f};
        int x=int(st.x),y=int(st.y),z=int(st.z);
        if(unsigned(x)>=319||unsigned(y)>=215||unsigned(z)>=143)return 0.f;
        const float* a=density+x+320*(y+216*z);
        auto along=[&](int n){return lerp(a[n],a[n+1],st.x-x);};
        auto layer=[&](int n){return lerp(along(n),along(n+320),st.y-y);};
        return max(0.f,lerp(layer(0),layer(320*216),st.z-z))*gain;
    }
};
// 点像の各投影点が覆う立体角を、最前水面までの距離と対にする。
// 1画素内の互いに素な領域なので、奥の水束による遮蔽を手前の飛沫に加算しない。
struct Water {
    struct Hit { float z,area; };
    static constexpr int width=14;
    Hit hit[width*width];
    int count;
    void gather(const float* mask,const float* depth,int x,int y,int w,int h,const float* kernel){
        count=0;
        float area=0.f;
        for(int i=0;i<width;i++){
            int row=2*y+i-width/2+1;
            if(row<0||row>=2*h)continue;
            for(int j=0;j<width;j++){
                int col=2*x+j-width/2+1;
                if(col<0||col>=2*w)continue;
                int k=row*2*w+col;
                if(mask[k]<=0.f)continue;
                float weight=mask[k]*kernel[i]*kernel[j];
                hit[count++]={depth[k],weight};
                area+=weight;
            }
        }
        std::sort(hit,hit+count,[](Hit a,Hit b){return a.z<b.z;});
        float response=.422f+.578f*min(1.f,area*2.53f);
        for(int i=0;i<count;i++)hit[i].area*=response;
    }
};
struct Transport {
    const Steam& steam;
    V eye;
    Box firebox;
    float t,altitude,pressure,drift,weight,steamlight,heat;
    Transport(const Steam& cloud,V origin,float gain,float illumination,float hot):
        steam(cloud),eye(origin),t(cloud.t),altitude(cloud.height),pressure(cloud.fire),
        drift(1.f-ramp(cloud.height,.4f,20.f)),weight(gain),steamlight(illumination),heat(hot){
        float r=15.6f;
        firebox={{-r,-r,0.012f},{r,r,altitude+4.1f}};
    }
    float curve_fuel(V p,float n,float hair,float descend)const{
        V limb=p*V{2.46f,2.37f,.085f}+V{.27f*t,-.31f*t,2.02f*t};
        limb.x+=.19f*hair-n;
        limb.y+=.58f*n+.31f*hair;
        float flame=noise(limb)+.51f*noise(limb*1.87f);
        return lerp(ramp(flame+.545f*hair+.372f*n,-.532f,.45f),.51f,ramp(descend,6.f,24.f));
    }
    void plasma(V p,float ds,Pixel& px,float level)const{
        const float drop=altitude-p.z;
        float x=p.x,y=p.y;
        float r2=x*x+y*y;
        float z=p.z;
        float radiance=0,hot=0,optical=0;
        V light{0,0,0};
        // 下流へ引き込まれた暗い燃料層と、空気を巻き込む白熱部を別のスケールで積分。
        float radial=std::sqrt(r2);
        if(drop>=-.41f){
            float blend=ramp(drop,1.9f,15.5f);
            float reach=min(14.4f,5.38f+drop*.119f);
            if(radial>reach+3.86f)return;
            float d2=min(r2,min(sq(std::abs(x)-5.135f)+sq(y),sq(x)+sq(std::abs(y)-5.135f)));
            if(d2>sq(3.37f+blend*12.2f))return;
            // シャッターの流れの方向に物質座標を移流する。
            V q{p.x-.443f*t,p.y+.547f*t,drop-32.6f*t};
            V pivot=q*V{.375f,.375f,.047f};
            float n=noise.f(pivot);
            V bend{noise(pivot+V{13,9,3}),noise(pivot+V{-7,11,0}),n};
            V swept=q*V{1.084f,1.094f,.089f}+bend*1.815f;
            float hair=noise.f(swept);
            float d=sqrt(d2);
            float outlet=ramp(drop,-.36f,.31f);
            float shell=1.594f+.083f*min(7.f,drop)+.293f*n+.34f*hair;
            float jet=outlet*ramp(d,shell+.68f,shell-.293f);
            // せん断層に沿った渦の折り返し。下流の輝線を外縁で途切れさせず、
            // 中心では隣り合う噴流の谷を先に埋める。
            V edge=swept*V{.847f,.912f,2.22f}+bend*1.37f;
            float curl=noise.f(edge);
            float rim=reach+ramp(drop,1.2f,12.f)*(1.72f*n+1.64f*hair+1.98f*curl);
            float stream=ramp(radial,rim+1.09f,rim-2.26f);
            float filament=sat(.54f+n*.855f+hair*.532f);
            float boundary=ramp(filament,.013f,.645f);
            float mixg=blend*ramp(drop,7.92f,29.1f);
            float root=ramp(filament+.176f*n,.216f,.712f);
            float inner=lerp(jet*(.493f+.69f*root),stream*boundary*root,blend);
            // 圧力に対する光量をここで制御し、輪郭の熱による屈折は別に積分する。
            float thrust=sat(pressure)*ramp(drop,153.f,79.f);
            float core=ramp(drop+.98f*hair+.92f*curl+1.17f*n,.244f,6.83f);
            float trail=lerp(.018f,.826f,core)*lerp(1.f,.221f,mixg);
            // 濃いガスの筋が混合層に進む間、発光開始の位置が個別に変わる。
            float filament_hot=drop<24.f?curve_fuel(p,n,hair,drop):.51f;
            trail*=lerp(.373f,1.57f,filament_hot);
            float soot=jet*thrust*(1.f-ramp(drop+.814f*curl,.43f,2.83f));
            optical=.806f*soot+.152f*inner*thrust;
            float ign=thrust*inner*trail*(.38f+1.21f*filament)*lerp(1.f,.399f+1.25f*ramp(curl+.55f*hair,-.15f,.31f),blend);
            float orange=ramp(drop+.77f*hair+1.37f*filament_hot,4.47f,16.73f);
            V temp=mix({1.f,.119f,.004f},{1.f,.873f,.639f},sat(.116f*filament+.663f*orange));
            float flare=ign*lerp(1.f,.397f,ramp(drop,11.f,58.f))*.819f;
            light+=temp*flare;
            // 燃料過多の境界層から縦に裂ける舌。各ベルの軸を別々にたどる。
            // 視線が複数のノズルを横切っても平らな褐色の幕を作らない。
            if(drop<30.f&&altitude<89.f){
                float ax=x,ay=y;
                if(std::abs(x)>std::abs(y)&&std::abs(x)>2.5675f)ax-=std::copysign(5.135f,x);
                else if(std::abs(y)>2.5675f)ay-=std::copysign(5.135f,y);
                // 環状に分かれた酸化面。各噴口の周方向と下流方向で、加熱と混合が始まる距離が異なる。
                float az=std::atan2(ay,ax);
                float centerX=x-ax,centerY=y-ay;
                float phase=centerX*1.461f+centerY*2.85f;
                float out=ramp(drop,.06f,5.9f);
                // 滑らかな大きい巻き込みと、その縁でちぎれて下流に進む小さい渦を分ける。
                float aa=az+phase+.21f*curl+.133f*drop;
                float delay=drop-(8.6f+1.36f*sin(phase))*t;
                V cells{cos(aa)*2.46f+phase,sin(aa)*2.46f,delay*.548f};
                float roll=noise.f(cells+V{n,hair,.56f*curl});
                float twist=noise.f(cells*1.6f+V{9.25f,2.41f,1.37f});
                float lift=.49f*roll+.38f*twist+.29f*hair;
                float smear=ramp(drop,.134f,2.71f);
                V axis{ax+.748f*smear*roll,ay+.736f*smear*twist,drop};
                V drift=axis*V{1.87f,1.91f,.569f}+V{phase,0,-6.82f*t};
                float eddy=noise.f(drift+bend*.628f+V{twist,roll,.3f*n}*.84f);
                float split=noise.f(drift*1.977f+V{1.f,1.f,1.f}*eddy);
                float threads=noise(V{cos(aa)*13.9f+phase+twist,sin(aa)*13.9f+roll,delay*.438f+eddy});
                float radius=1.618f+.052f*drop+.174f*curl+.101f*split
                        +smear*(.72f*lift+.263f*eddy);
                float distance=sqrt(sq(axis.x)+sq(axis.y));
                float shell=ramp(distance,radius-.441f,radius-.1f)*ramp(distance,radius+.163f,radius);
                float plume=ramp(distance,radius+.17f,radius-.32f)*ramp(drop,-.141f,.113f);
                float start=2.83f+1.27f*noise(V{phase,3.1f,-.99f*t})-2.75f*roll-1.99f*twist-1.18f*eddy;
                // 速い流れと周囲の境で渦面が巻き返し、圧力と放射の強い場所が流下する。
                float billow=noise.f(V{ax+twist,ay+roll,.436f*delay}+V{5.33f,.29f,12.2f});
                float phaseLocal=1.044f*delay+phase+1.91f*billow+1.1f*twist;
                float engulf=sin(phaseLocal)*(.237f+.83f*smear+.49f*roll);
                float pulse=ramp(drop+1.2f*threads+.91f*split+engulf,start-2.07f,start+1.08f);
                float shear=sat(.38f+.58f*roll+1.08f*eddy+.54f*split+1.26f*threads+.31f*hair);
                float ragged=sat(.51f+1.216f*billow+.614f*roll+.427f*engulf);
                float heat0=.116f+.92f*pulse+out*.41f;
                float flame=thrust*plume*(.078f+.982f*heat0)*(.126f+1.91f*shear*shear)*lerp(.359f,1.79f,ragged);
                float interior=ramp(drop+1.85f*eddy+1.38f*twist+.37f*curl,4.88f,9.61f);
                V bronze=mix({.978f,.052f,.001f},{1.92f,.251f,.003f},sat(pulse*.346f+shear*.607f));
                V umber=mix(bronze,{1.38f,.994f,.411f},interior);
                float fade=ramp(altitude,89.f,57.f);
                float base=fade*ramp(drop,14.38f,5.66f);
                optical=lerp(optical,thrust*(plume*(.407f+.82f*(1.-shear)+.169f*(1.f-ragged))+.28f*shell*outlet),base);
                light=mix(light,umber*flame+bronze*(outlet*shell*shear*thrust*.216f),base);
                // 下流で噴流が合流するまで、離れた噴口の間の空気を過度に発光させない。
                float cool=fade*ramp(drop,21.6f,7.19f)*ramp(drop,.27f,2.41f);
                float reveal=ramp(distance,radius-.263f,radius+1.121f);
                float density=lerp(1.f,.38f,reveal);
                float tongues=sat(.39f+1.31f*eddy+.43f*threads+.44f*lift+.51f*split+.196f*engulf+.481f*billow);
                light=light*lerp(1.f,density*lerp(.29f,1.667f,tongues),cool);
            }
            // 炎の縁で放射が急に途切れないよう、燃え残りは薄い橙と可視域の屈折へ。
            float wing=sat(stream-inner)*sat((filament-.19f)*1.61f)*ramp(drop,3.38f,24.f);
            light+=V{.122f,.037f,.008f}*(wing*thrust);
            hot=thrust*(ramp(d,3.9f,1.7f)+blend*ramp(radial,reach+2.43f,reach-1.38f));
        }
        if(drift>.0001f&&radial<10.37f&&z<3.81f){
            // 水平に溝を出る発光ガスは中央が白く、流れの外側で酸化し薄い火粉となる。
            V q{radial*1.553f-12.473f*t,std::atan2(y,x)*3.93f,z*2.33f};
            float n=noise.f(q);
            float area=ramp(radial,9.78f,5.16f);
            float layer=ramp(z,.002f,.101f)*ramp(z,1.23f+1.06f*n+.187f*sin(3.09f*x+t),.18f);
            float strength=trench(t,z,n,radial)*pressure*drift*(.96f+.078f*sin(t*22.f+.46f*x)+.41f*n);
            radiance=area*strength*layer*(3.15f+.53f*n);
            float mist=ramp(z,2.75f+.97f*n,.195f)*area*strength;
            light+=V{1.f,.828f,.572f}*radiance+V{.482f,.161f,.031f}*mist;
            optical+=mist*.248f;
            hot+=1.5f*strength*area*ramp(z,3.61f,1.38f);
        }
        float k=px.trans*ds;
        px.rgb+=light*(weight*k);
        px.jet+=light.x*k;
        px.trans*=exp(-optical*ds*weight);
        if(hot>0){
            V haze=V{x,y,p.z+.41f*drop}*V{2.86f,2.57f,1.19f}+V{t*.53f,-.17f*t,-t*7.08f};
            px.heatx+=k*hot*noise(haze)*level;
            px.heaty+=k*hot*noise(haze+V{12.52f,10.2f,-4.31f})*level;
        }
    }
    Pixel ray(V direction,float end,const Foreground& raw,const Water& water,float span)const{
        Pixel px{{0,0,0},1.f,0,0,0,0};
        float l1=0,h1=0,l2=0,h2=0;
        const bool mist=steam.fade>0.f&&interval(eye,direction,steam.box,end,l1,h1);
        const bool jet=pressure>.0001f&&interval(eye,direction,firebox,end,l2,h2);
        if(!(mist||jet))return px;
        float a=mist&&jet?min(l1,l2):(mist?l1:l2);
        float b=mist&&jet?max(h1,h2):(mist?h1:h2);
        float alpha=.648f+.21f*std::max(0.f,direction.z);
        float path=0,retained=0;
        int next=0;
        float open=1.f;
        auto encounter=[&](float opacity){
            float captured=px.trans*opacity;
            retained+=captured;
            px.trans-=captured;
        };
        for(float r=a;r<b&&px.trans>.0031f;){
            float h=altitude-eye.z-direction.z*r;
            float step=.286f;
            if(jet&&r>=l2-.6f&&r<h2)step=lerp(.153f,.286f,ramp(h,8.f,10.f));
            if(mist&&r>l1-.32f&&r<h1){
                // 外側の雲はセルの約半分で追い、境界に刻みの段差を作らない。
                float side=ramp(std::abs(eye.x+direction.x*r),2.85f,4.85f);
                step=lerp(step,.119f,side);
            }
            if(drift>.01f)step=min(step,lerp(.147f,.286f,ramp(eye.z+direction.z*r,1.8f,2.68f)));
            if(!mist)step=lerp(step,.563f,ramp(h,21.f,25.f));
            // 隣接する光線を同位相の中点則で進める。噴口直下の薄いせん断層は
            // 物質座標で刻みを縮め、境界を通過するときも連続的に復帰させる。
            V entry=eye+direction*r;
            if(jet&&h<13.f&&h>-.9f&&r>=l2-.6f&&r<h2){
                float x=std::abs(entry.x),y=std::abs(entry.y);
                float d2=min(x*x+y*y,min(sq(x-5.135f)+y*y,x*x+sq(y-5.135f)));
                float refine=ramp(d2,14.f,8.f)*ramp(h,13.f,6.f)*ramp(h,-.9f,-.36f);
                step=lerp(step,.071f,refine);
            }
            float ds=min(step,b-r);
            V p=eye+direction*(r+ds*.5f);
            // 交点を通過した面積を未遮蔽の面積に対する比率に変換する。
            float captured=0.f;
            while(next<water.count && water.hit[next].z*span<=r+ds*.5f)
                captured+=water.hit[next++].area;
            if(captured>0.f){
                encounter(sat(captured/max(1.e-7f,open)));
                open-=captured;
            }
            // 未解像のセル内の空隙率を補って、既存の三次元蒸気が占める部分だけを戻す。
            if(raw.gain>0.f){
                float rho=raw.lookup(p);
                if(rho>1.e-5f)encounter(1.f-exp(-.381f*rho*ds));
            }
            bool cloud=mist&&(r>=l1-step&&r<=h1);
            if(cloud){
                // 雲の縁を、転がる大きな節とその接面で裂ける細かい房に分ける。
                V u=(p-V{std::copysign(2.53f,p.x),.363f,2.26f}*t);
                V u1=u*.746f;
                V w{noise(u1),noise(u1+V{-7,13,-2}),noise(u1+V{-4,2,14})};
                V detail=u*2.91f+w*3.2f;
                V f0{noise(detail),noise(detail+V{16,-22,13}),noise(detail+V{-1,6,-12})};
                V displaced=p+w*1.47f+f0*.43f;
                auto s=steam.lookup(displaced);
                if(s.d>.0011f){
                    // 体積の縁のサブボクセル。物理メートルに固定し、画面やフレーム番号では乱数を振らない。
                    V q=detail+f0*1.27f;
                    float patch=noise.f(q*.587f+V{-.43f,17.f,6.f});
                    float texture=sat(.58f+1.47f*patch);
                    float sigma=s.d*max(.13f,texture*2.19f);
                    float grad=steam.lookup(displaced+V{.146f,-.084f,.174f}).d;
                    float lit=1.f+.454f*std::tanh((s.d-grad)*1.86f+patch*1.16f);
                    s.lit*=lit;
                    float T=exp(-sigma*ds);
                    float li=s.lit*(.709f+.31f*texture);
                    V base=mix({.687f,.659f,.613f},{.963f,.878f,.781f},ramp(p.x,-14.f,8.f));
                    base=base*(li*alpha)+V{.014f,.021f,.036f};
                    V source=base+V{.843f,.385f,.117f}*(s.glow*steamlight);
                    float amt=px.trans*(1.f-T);
                    px.rgb+=source*amt;
                    px.steam+=amt;
                    px.trans*=T;
                    path+=amt*s.glow;
                }
            }
            if(jet&&r>=l2-step&&r<h2)plasma(p,ds,px,max(.08f,22.f/max(11.f,r)));
            r+=ds;
            if(ds<.00002f)break;
        }
        px.trans=sat(px.trans+retained);
        float lens=heat*(1.f+.33f*path);
        px.heatx=1.94f*std::tanh(px.heatx*lens);
        px.heaty=1.21f*std::tanh(px.heaty*lens);
        return px;
    }
};
}
// camera は、台座から見たレンズ位置および右・下・前の単位ベクトル、焦点距離 (px)。
extern "C" int project_volume(const double* camera,const float* depth,int w,int h,float a,float rise,
                             float pressure,float gain,float steamlight,float heat,int threads,float* out,
                             const float *grid,float strength,const float *mask,const float *water,int samples,int waterSamples){
    if(w<2||h<2||!depth||!out||threads<1||threads>24||!camera||a<1||a>603)return -1;
    if(camera[12]<1||camera[13]<1)return -2;
    auto vec=[&](int n){return V{float(camera[n]),float(camera[n+1]),float(camera[n+2])};};
    V eye=vec(0),right=vec(3),down=vec(6),forward=vec(9);
    Steam steam(a,rise,pressure,threads);
    Transport field(steam,eye,gain,steamlight,heat);
    Foreground raw{grid,strength};
    if(samples!=1&&samples!=2)return -3;
    if(waterSamples!=0&&waterSamples!=2)return -4;
    float kernel[Water::width],sum=0;
    for(int i=0;i<Water::width;i++)
        sum+=kernel[i]=exp(-.5f*sq((i-(Water::width-1)*.5f)/(2.f*1.13f)));
    for(float& k:kernel)k/=sum;
    parallel(h,threads,[&](int i){
        Water film;
        film.count=0;
        for(int j=0;j<w;j++){
            int index=i*w+j;
            if(waterSamples)film.gather(mask,water,j,i,w,h,kernel);
            auto cast=[&](float x,float y,float limit){
                V ray=forward+right*((j+x-camera[14])/camera[12])+down*((i+y-camera[15])/camera[13]);
                float span=norm(ray);
                return field.ray(unit(ray),min(392.f,limit*span),raw,film,span);
            };
            Pixel pix{};
            if(samples==1)pix=cast(.5f,.5f,depth[index]);
            else{
                const float* here=depth+4*w*i+2*j;
                float a=here[0],b=here[1],c=here[2*w],d=here[2*w+1];
                float near=min(min(a,b),min(c,d)),far=max(max(a,b),max(c,d));
                if(far-near>max(.092f,near*.007f)){
                    for(Pixel p:{cast(.25f,.25f,a),cast(.75f,.25f,b),cast(.25f,.75f,c),cast(.75f,.75f,d)}){
                        pix.rgb+=p.rgb*.25f;
                        pix.trans+=.25f*p.trans;pix.jet+=.25f*p.jet;pix.steam+=.25f*p.steam;
                        pix.heatx+=.25f*p.heatx;pix.heaty+=.25f*p.heaty;
                    }
                }else pix=cast(.5f,.5f,near);
            }
            float* d=out+index*8;
            d[0]=pix.rgb.x;d[1]=pix.rgb.y;d[2]=pix.rgb.z;d[3]=pix.trans;
            d[4]=pix.heatx;d[5]=pix.heaty;d[6]=pix.jet;d[7]=pix.steam;
        }
    });
    return 0;
}
