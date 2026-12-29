// 低い視点に達する排気溝の水蒸気。右・上・奥のメートル座標。
// 既存の連続3Dノイズと算術だけを共有。発射光、熱屈折、レンズの加算項はない。
#include "../../retake_v6/plume27/transport.cpp"
namespace eddy {
struct Drop {
    float d, direct;
};
inline Drop blend(Drop a, Drop b, float u) {
    return {lerp(a.d,b.d,u), lerp(a.direct,b.direct,u)};
}

struct Column {
    // 格子は画角の外まで光路を取る。直達日射を上から順に積分。
    static constexpr int X=388, Y=276, Z=164;
    static constexpr float dx=.071f;
    static constexpr V origin{-13.70f,-8.02f,1.48f};
    std::vector<Drop> field;
    float t, wind, start, tail;
    Column(float f, int threads):field(X*Y*Z), t((f-305.f)/30.f),
             wind(1.09f*t+.28f*t*t), start(ramp(f,305.f,315.f)),tail(ramp(f,376.f,352.f)) {
        parallel(Z,threads,[&](int z){
            for(int y=0;y<Y;y++) {
                V q=origin+V{0,float(y),float(z)}*dx;
                Drop* row=&field[(z*Y+y)*X];
                for(int x=0;x<X;x++) {
                    q.x=origin.x+x*dx;
                    row[x].d=extinction(q);
                }
            }
        });
        // 太陽の方向 (0.572, 1, -0.285)。手前で細く、奥で広がる半影。
        for(int y=Y-1;y>=0;y--) {
            for(int z=0;z<Z;z++) {
                Drop* line=&field[X*(z*Y+y)];
                for(int x=0;x<X;x++) {
                    float beam=1.f;
                    if(x<X-1 && y<Y-1 && z>0) {
                        const Drop* q=&line[x+X];
                        const Drop* back=q-X*Y;
                        beam=lerp(lerp(q[0].direct,q[1].direct,.572f),
                                  lerp(back[0].direct,back[1].direct,.572f),.285f);
                    }
                    line[x].direct=beam*exp(-.0751f*line[x].d);
                }
            }
        }
    }
    float extinction(V p) const {
        // 底に当たった蒸気が二つの肩に分かれ、中央の層がノズルの前に出る。
        const float rise=10.75f*t-1.55f*t*t;
        const float cx=p.x+.55f*wind;
        const float cz=p.z+2.91f*t-9.52f;
        float surge=1.77f*exp(-.099f*sq(cx+.46f))*(1.f-ramp(t,.475f,1.09f));
        float u=p.y+7.43f-rise-surge-.37f*std::sin(.53f*cx+.455f*t);
        float dist=u+.216f*cz*cz;
        if(dist>4.98f||std::abs(cz)>7.1f)return 0.f;
        V local{cx,u,cz};
        V v=local*.71f+V{13.78f,-2.40f,4.1f};
        V bend{noise(v),noise(v+V{-4.1f,-1.29f,7.7f}),noise(v+V{6.3f,1.86f,-11.4f})};
        float spin=1.13f*t+.384f*bend.y;
        // 回転する大きな渦の外周を、小さい渦と流れ方向のせん断でちぎる。
        float k=cz-.8f*bend.x, r=u-1.27f+.45f*bend.z;
        float roll=spin/(1.02f+.19f*k*k+.18f*r*r);
        float sn=sin(roll),cs=cos(roll);
        V curled{cx+.61f*bend.z,r*cs-k*sn,k*cs+r*sn};
        V q=curled*.436f+bend*.82f+V{22.7f,18.f,-2.26f};
        float ridges=noise.f(q);
        float fray=noise.f(q*3.21f+V{.39f*t,-.66f*t,.4f});
        float rim=.714f*std::abs(std::sin(.808f*cx-.2f*t+.114f*cz))+
                  .45f*std::cos(1.77f*cx+.83f*cz+1.2f*t);
        float shoulders= .18f*std::abs(cx)+.56f*std::sin(.593f*cx-.22f*cz+.3f);
        float front=1.01f+rim+shoulders-dist+2.85f*ridges+1.15f*fray;
        if(front<=-.59f)return 0.f;
        float sigma=ramp(front,-.59f,.91f)*ramp(std::abs(cz),6.94f,3.27f);
        float hetero=1.12f+1.14f*ridges+.893f*fray;
        float core=ramp(front,.68f,2.37f);
        // 尾部の巻き返しには空隙を残す。光が届かない深部も散乱でわずかに照らされる。
        return ramp(p.z,1.61f,2.83f)*(sigma*max(.068f,hetero)*1.827f+core*1.12f);
    }
    inline Drop lookup(V p)const {
        V a=(p-origin)*(1.f/dx);
        int x=int(a.x),y=int(a.y),z=int(a.z);
        if(a.x<0||a.y<0||a.z<0||x>=X-1||y>=Y-1||z>=Z-1)return {0.f,1.f};
        float tx=a.x-x,ty=a.y-y,tz=a.z-z;
        const Drop* src=&field[(z*Y+y)*X+x];
        auto plane=[&](const Drop* d) {
            return blend(blend(d[0],d[1],tx),blend(d[X],d[X+1],tx),ty);
        };
        return blend(plane(src),plane(src+X*Y),tz);
    }
    void trace(V startPoint, V ray, float seed, float* dst) const {
        const float ds=.093f;
        const float dl=ds*norm(ray);
        float trans=1.f, shade=0.f;
        for(float z=1.57f+ds*seed;z<12.98f && trans>.00038f;z+=ds) {
            V pt=startPoint+ray*z;
            // 体積の境を微小な渦に追従させる。乱数を画像面やコマに固定しない。
            Drop sample=lookup(pt);
            if(sample.d<=.00004f)continue;
            V u=pt+V{.55f*wind,-6.4f*t,2.91f*t};
            V n=u*3.92f;
            V curl{noise(n),noise(n+V{10,-4.5f,-1}),noise(n+V{-6,-3,1.27f})};
            Drop r=lookup(pt+curl*.235f);
            float edges=noise.f(n*1.44f+curl*1.58f);
            float absorb=1.f-exp(-r.d*max(.19f,1.f+.96f*edges)*dl);
            float shadow=std::sqrt(r.direct);
            float ambient=.089f+.153f*shadow+.095f*ramp(pt.y,-4.f,5.f);
            float value=ambient+.527f*r.direct+.046f*edges;
            shade+=trans*absorb*value;
            trans*=1.f-absorb;
        }
        float a=1.f-trans;
        float albedo=shade/max(.00001f,a);
        float soften=ramp(t,1.04f,1.93f);
        float fade=tail;
        if(tail<1.f) {
            float pattern=noise.f(ray*3.35f+V{.37f*t,-.85f*t,1});
            float edge=.32f*pattern+.23f*ray.y-.114f*ray.x+.61f*(albedo-.27f);
            fade=sat(tail+4.f*tail*(1.f-tail)*edge);
        }
        float opacity=min(1.f,(a*1.0004f))*start*fade;
        float neutral=lerp(albedo,.294f,.69f*soften);
        float warmth=ramp(t,.18f,1.36f);
        V tint=mix({1.062f,1.f,.913f},{.985f,.999f,1.036f},warmth);
        V color=tint*(neutral*opacity);
        dst[0]=color.z; dst[1]=color.y; dst[2]=color.x; dst[3]=opacity;
    }
};
}
extern "C" int silver(float f,int width,int height,int workers,const float* pose,float* rgba) {
    if(f<305.f||f>376.f||width<=0||height<=0||workers<1)return 1;
    eddy::Column field(f,workers);
    auto vec=[&](int i){return V{pose[i],pose[i+1],pose[i+2]};};
    V eye=vec(0),right=vec(3),up=vec(6),forward=vec(9);
    float fx=pose[12],fy=pose[13];
    parallel(height,workers,[&](int j){
        for(int i=0;i<width;i++){
            V ray=forward+right*((i+.5f-width*.5f)/fx)+up*((height*.5f-j-.5f)/fy);
            field.trace(eye,ray,rnd(8263u+uint32_t(j*width+i)),rgba+4*(j*width+i));
        }
    });
    return 0;
}
