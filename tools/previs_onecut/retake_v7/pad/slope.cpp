#include "vapour.cpp"

// 密度と透過率は固定し、日射の方向による影だけを追い直す。
namespace eddy {
void relight(Column& c,int workers) {
    constexpr int X=Column::X,Y=Column::Y,Z=Column::Z;
    const float weight=ramp(c.t,.03f,.32f)*(1.f-ramp(c.t,.84f,1.25f));
    if(weight<.00001f)return;
    // 日射側だけを細分化する。近い渦は流れを横切りながらレンズの方へ進む。
    std::vector<float> density(X*Y*Z);
    parallel(Z,workers,[&](int k){
        for(int j=0;j<Y;j++) {
            V p=Column::origin+V{0,float(j),float(k)}*Column::dx;
            for(int i=0;i<X;i++){
                const int id=(k*Y+j)*X+i;
                float sigma=c.field[id].d;
                if(!sigma)continue;
                p.x=Column::origin.x+i*Column::dx;
                V v=p+V{1.33f*c.wind,-4.27f*c.t,2.91f*c.t};
                V u=v*.44f+V{7.f,-4.5f,17.6f};
                V q=v*1.41f+V{noise(u),noise(u+V{1,-6,7}),noise(u+V{-6,7,4})}*5.09f;
                float a=noise.f(q)+.76f*noise.f(q*2.03f+V{2.7f,.4f,7.5f});
                density[id]=sigma*max(.13f,1.18f+3.07f*a);
            }
        }
    });
    // 斜めに入る光の減衰。蒸気の密度格子を変えずに谷と肩を分ける。
    std::vector<float> direct(X*Y*Z,1.f);
    for(int y=Y-1;y>=0;y--) {
        for(int z=0;z<Z;z++){
            const int off=X*(z*Y+y);
            for(int x=0;x<X;x++){
                float b=1.f;
                if(x<X-1 && y<Y-1 && z>0){
                    const float* q=&direct[off+x+X];
                    const float* next=q-X*Y;
                    b=lerp(lerp(q[0],q[1],.60f),lerp(next[0],next[1],.60f),.184f);
                }
                int id=off+x;
                float sun=b*exp(-.084f*density[id]);
                direct[id]=sun;
                float local=density[id]/max(.02f,c.field[id].d);
                float key=lerp(c.field[id].direct,sun,.78f);
                key=sat(key*(1.24f-.168f*local)+.117f*(1.f-local));
                c.field[id].direct=lerp(c.field[id].direct,key*ramp(key,-.75f,.48f),weight);
            }
        }
    }
}
}
// カメラを包んだ層の中で、手前の三つの深度にある渦が奥から届く拡散光を遮る。
// カメラの姿勢を含む煙の3次元座標を使用。スクリーンへ模様を投影しない。
inline float cover(V pt,float t){
    V v=pt+V{1.32f*t,-2.66f*t,1.29f*t};
    V u=v*.72f+V{11,6,-4};
    V bend{noise(u),noise(u+V{3,7,-4}),noise(u+V{7,-5,1})};
    V q=v*1.49f+bend*1.99f+V{-.81f,-.54f,6.28f};
    return noise.f(q)+.31f*noise.f(q*3.43f+bend*1.6f);
}

extern "C" int beam(float f,int width,int height,int workers,const float* pose,float* rgba){
    if(f<305.f||f>376.f||width<=0||height<=0||workers<1)return 1;
    eddy::Column field(f,workers);
    // 霧を一律の薄膜で出す代わりに、先に届く濃い芯は早く不透明になる。
    if(f<315.f){
        const float rate=sq(ramp(f,305.f,311.45f));
        field.start=1.f;
        for(auto &cell:field.field)cell.d*=rate;
    }
    eddy::relight(field,workers);
    const float t=field.t;
    const float near=ramp(t,.98f,1.38f)*(1.f-ramp(t,1.74f,2.13f));
    const float warmth=ramp(t,.02f,.18f)*(1.f-ramp(t,.22f,.66f));
    auto vec=[&](int i){return V{pose[i],pose[i+1],pose[i+2]};};
    V eye=vec(0),right=vec(3),up=vec(6),forward=vec(9);
    float fx=pose[12],fy=pose[13];
    parallel(height,workers,[&](int j){
        for(int i=0;i<width;i++){
            V ray=forward+right*((i+.5f-width*.5f)/fx)+up*((height*.5f-j-.5f)/fy);
            float* dst=rgba+4*(j*width+i);
            field.trace(eye,ray,rnd(8263u+uint32_t(j*width+i)),dst);
            if(warmth>.0001f){
                // 日の当たる前縁と地面からの暖色の反射。発光や加算の項は持たせない。
                dst[0]*=1.f-.171f*warmth;
                dst[1]*=1.f-.075f*warmth;
                dst[2]*=1.f+.046f*warmth;
            }
            if(near>.0001f&&dst[3]>.00001f){
                const float w=.57f*cover(eye+ray*2.38f,t)+.29f*cover(eye+ray*3.41f,t)+
                              .14f*cover(eye+ray*5.17f,t);
                float shade=1.f+near*(max(-.43f,min(.46f,w*1.37f))-.036f);
                const float gray=.072f*dst[0]+.715f*dst[1]+.213f*dst[2];
                for(int k=0;k<3;k++)dst[k]=shade*lerp(dst[k],gray,.48f*near);
            }
        }
    });
    return 0;
}
