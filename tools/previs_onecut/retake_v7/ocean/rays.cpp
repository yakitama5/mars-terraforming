// V4 海面の投影。窓から見た最初の交差だけを残し、法線と泡を透視補間する。
// カメラは Blender の右手系。海のローカル空間で +Y が沖、+Z が鉛直。
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace {
using std::min;
using std::max;
struct V {
    float x, y, z;
    V operator-(V b) const { return {x-b.x, y-b.y, z-b.z}; }
    V operator+(V b) const { return {x+b.x, y+b.y, z+b.z}; }
    V operator*(float a) const { return {x*a, y*a, z*a}; }
    float dot(V b) const { return x*b.x + y*b.y + z*b.z; }
    V cross(V b) const { return {y*b.z-z*b.y, z*b.x-x*b.z, x*b.y-y*b.x}; }
};
struct Vertex { float x, y, rz; V slope; };
struct Pixel { float rz; V slope; };
struct Light { float soft, silver, foam, range; };
struct Camera { V origin, right, up, back, moon; float focal, time; };
static_assert(sizeof(V)==3*sizeof(float) && sizeof(Camera)==17*sizeof(float));
static_assert(sizeof(Light)==4*sizeof(float));
constexpr int W=1280;

float sat(float a) { return max(0.f,min(a,1.f)); }
float mix(float a, float b, float t) { return a+t*(b-a); }
float fade(float a) { return a*a*(3.f-2.f*a); }
float sq(float a) { return a*a; }
float hash(int x, int y) {
    uint32_t h=uint32_t(x)*0x1f123bb5u ^ uint32_t(y)*0x5f356495u;
    h^=h>>16; h*=0x7feb352du; h^=h>>15; h*=0x846ca68bu; h^=h>>16;
    return float(h)*(1.f/2147483648.f)-1.f;
}
float noise(float x,float y) {
    int u=int(std::floor(x)), v=int(std::floor(y));
    float a=fade(x-u), b=fade(y-v);
    return mix(mix(hash(u,v),hash(u+1,v),a),mix(hash(u,v+1),hash(u+1,v+1),a),b);
}
void triangle(Vertex a, Vertex b, Vertex c, int top, int bottom, Pixel *buf) {
    if (a.rz<=0 || b.rz<=0 || c.rz<=0) return;
    int x0=max(0,int(std::ceil(min({a.x,b.x,c.x}))));
    int x1=min(W-1,int(max({a.x,b.x,c.x})));
    if (x1<x0) return;
    int y0=max(top,int(std::ceil(min({a.y,b.y,c.y}))));
    int y1=min(bottom-1,int(max({a.y,b.y,c.y})));
    if (y1<y0) return;
    float bx=b.x-a.x, by=b.y-a.y, cx=c.x-a.x, cy=c.y-a.y;
    float area=bx*cy-by*cx;
    if (area>=-1.e-7f) return;  // 裏側の水面
    float inv=1.f/area;
    for(int y=y0;y<=y1;++y) for(int x=x0;x<=x1;++x) {
        float u=((x-a.x)*cy-(y-a.y)*cx)*inv;
        float v=((y-a.y)*bx-(x-a.x)*by)*inv;
        float w=1.f-u-v;
        if (min({u,v,w}) < -1.e-5f) continue;
        auto &q=buf[(y-top)*W+x];
        float rz=a.rz*w+b.rz*u+c.rz*v;
        if(rz>q.rz) q={rz,(a.slope*w+b.slope*u+c.slope*v)*(1.f/rz)};
    }
}

// 風波の他に水面材の微細な傾斜を連続な雑音場で補う。遠いほど視線と
// 直交する標本は距離、平行な標本は距離の二乗で粗くし、切替を混合する。
V detail(float x, float y, float size, float t) {
    float u=(x+.069f*t)/(.42f*size), v=(y-.391f*t)/(.54f*size*size);
    float a=noise(.72f*u+.13f*v,.89f*v+.15f*u);
    float b=noise(1.73f*u+.51f*a,1.17f*v-.14f*u+3.f);
    float c=noise(.52f*u-.09f*v+77.f,1.44f*v+.71f*a+.18f*u);
    return {a+.65f*b,c+.42f*b,0};
}
Light shade(const Camera &cam, V ray, Pixel p) {
    V v=ray*(-1.f/std::sqrt(ray.dot(ray)));
    V pos=cam.origin+ray*(1.f/p.rz);
    V h=cam.moon+v;
    float dist=1.f/p.rz;
    float lod=max(0.f,std::log2(dist/72.f));
    float scale=std::exp2(std::floor(lod));
    float q=fade(lod-std::floor(lod));
    V wind=detail(pos.x,pos.y,scale,cam.time)*(1.f-q)
          +detail(pos.x,pos.y,scale*2.f,cam.time)*q;
    float foam=p.slope.z;
    float sx=p.slope.x+.26f*wind.x, sy=p.slope.y+.155f*wind.y;
    float eye=max(0.f,sx*v.x+sy*v.y+v.z);
    float sun=max(0.f,sx*cam.moon.x+sy*cam.moon.y+cam.moon.z);
    float fresnel=.0204f+.9796f*(sq(sq(1.f-eye))*(1.f-eye));
    float visibility=sat((eye+.010f)/.065f)*sat((sun+.014f)/.080f);
    // 月の見かけ半径は約 0.048rad。未解像スロープを加えた広い反射と、
    // 円盤近傍を向く細かい波頭に別々の分布を使う。
    float broad=sq((h.x-(p.slope.x+.048f*wind.x)*h.z)/(.042f+.165f*h.z))
               +sq((h.y/h.z-p.slope.y)/.195f);
    float narrow=sq((h.x-sx*h.z)/(.023f+.041f*h.z))+sq((h.y/h.z-sy)/.055f);
    float soft=std::exp(-.5f*broad);
    float silver=std::exp(-.5f*narrow)*(.46f+.84f*fresnel)*visibility*(1.f-.65f*foam);
    return {soft,silver,foam,dist};
}
}

extern "C" void sea(const Camera *cam, const V *grid, const float *foam,
                    int nx, int ny, int top, int bottom, Light *out) {
    std::vector<Vertex> v(nx*ny);
    std::vector<Pixel> pix((bottom-top)*W);
    for(int y=0;y<ny;y++) for(int x=0;x<nx;x++) {
        int k=y*nx+x;
        V d=grid[k]-cam->origin;
        float z=-d.dot(cam->back);
        if(z<1.f) continue;
        V dx=grid[k+(x+1<nx)]-grid[k-(x>0)];
        V dy=grid[k+nx*(y+1<ny)]-grid[k-nx*(y>0)];
        V n=dx.cross(dy);
        float rz=1.f/z;
        v[k]={639.5f+cam->focal*rz*d.dot(cam->right),
              359.5f-cam->focal*rz*d.dot(cam->up),
              rz,{rz*n.x/n.z,rz*n.y/n.z,rz*foam[k]}};
    }
    for(int y=0;y<ny-1;y++) for(int x=0;x<nx-1;x++) {
        int a=y*nx+x, b=a+1,c=b+nx,d=a+nx;
        triangle(v[a],v[b],v[c],top,bottom,pix.data());
        triangle(v[a],v[c],v[d],top,bottom,pix.data());
    }
    for (int y=top;y<bottom;y++) for (int x=0;x<W;x++) {
        int k=(y-top)*W+x;
        if(!pix[k].rz) continue;
        V ray=cam->right*((x-639.5f)/cam->focal)+cam->up*((359.5f-y)/cam->focal)-cam->back;
        out[k]=shade(*cam,ray,pix[k]);
    }
}
