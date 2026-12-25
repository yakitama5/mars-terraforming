// 色や画像を出力しない。体積の状態量と速度だけをMetalの3次元格子で追う。
import Foundation
import Metal

let source = #"""
#include <metal_stdlib>
using namespace metal;
struct Params {
    float4 spacing;     // dt, h, exposure time (frame), injection gain
    int4 resolution;
};
typedef texture3d<half,access::sample> Field;
typedef texture3d<half,access::write> Output;
constexpr sampler line(coord::normalized,address::clamp_to_edge,filter::linear);
float4 val(Field f,float3 p) { return float4(f.sample(line,p)); }
float4 get(Field f,int3 i,int3 shape) {
    return float4(f.read(uint3(clamp(i,int3(0),shape-1))));
}
float3 vr(Field f,int3 i,int3 n) {return get(f,i,n).xyz;}
float3 departure(Field v,float3 p,float3 scale) {
    float3 mid=p-.5f*scale*val(v,p).xyz;
    return p-scale*val(v,mid).xyz;
}
kernel void advect(Field u [[texture(0)]],Field a [[texture(1)]],
                   Output v [[texture(2)]],Output b [[texture(3)]],
                   constant Params& w [[buffer(0)]],uint3 tid [[thread_position_in_grid]]) {
    float3 inv=1.f/float3(w.resolution.xyz);
    float3 p=(float3(tid)+.5f)*inv;
    float3 old=departure(u,p,inv*w.spacing.x/w.spacing.y);
    v.write(half4(val(u,old)),tid);
    b.write(half4(val(a,old)),tid);
}
float4 limitField(Field f,float4 proposed,int3 j,int3 n) {
    float4 lo=float4(1.e3f), hi=-lo;
    for(int k=0;k<8;++k){
        float4 a=get(f,j+int3(k&1,(k>>1)&1,(k>>2)&1),n);
        lo=min(lo,a);
        hi=max(hi,a);
    }
    return clamp(proposed,lo,hi);
}
float sphere(float3 p,float3 q,float3 r) {
    return 1.-smoothstep(.37f,1.f,length((p-q)/r));
}
float3 noise3(float3 p,float f) {
    return sin(p.zyx*float3(2.3f,1.8f,3.3f)+cos(p.xzy*float3(3.5f,2.2f,1.53f)+f)+
                f*float3(.61f,.731f,1.34f));
}
void inlet(thread float4 &v,thread float4 &b,float mass,float3 direction,float4 components,float temp){
    v.xyz=mix(v.xyz,direction,.36f*mass);
    v.w=max(v.w,mass*temp);
    b=max(b,components*mass);
}
kernel void correct(Field u [[texture(0)]],Field a [[texture(1)]],
                    Field v [[texture(2)]],Field b [[texture(3)]],
                    Output outV [[texture(4)]],Output outD [[texture(5)]],
                    constant Params& w [[buffer(0)]],uint3 tid [[thread_position_in_grid]]) {
    int3 n=w.resolution.xyz,i=int3(tid);
    float dt=w.spacing.x, h=w.spacing.y, f=w.spacing.z;
    float3 inv=1.f/float3(n);
    float3 p=(float3(tid)+.5f)*inv;
    float3 dep=departure(u,p,inv*dt/h);
    float3 ret=departure(u,p,-inv*dt/h);
    int3 cell=int3(floor(dep*float3(n)-.5f));
    float4 vel=limitField(u,float4(v.read(tid))+.5f*(float4(u.read(tid))-val(v,ret)),cell,n);
    float4 dye=limitField(a,float4(b.read(tid))+.5f*(float4(a.read(tid))-val(b,ret)),cell,n);
    if(h>.1f) {
    // 火炎溝と送水管。ここは格子のZが鉛直。圧力源から噴出後の水滴が加熱される。
    float t=(f-162.)/30.f;
    float3 x=(float3(i)-.5f*float3(n))*h+float3(0.,-5.,12.);
    float3 roll=noise3(x*.186f,3.28f*t)+.46f*noise3(x*.49f,6.8f*t);
    float3 edge=noise3(x*1.47f,8.34f*t);
    float3 r=x+.421f*roll+.164f*edge;
    float3 wind=float3(-1.649f,-1.086f,.12f);
    if(f<151.01f) vel.xyz=wind;
    float power=smoothstep(229.f,242.f,f);
    float fade=1.-smoothstep(291.f,319.f,f);
    float water=smoothstep(162.f,186.f,f)*(1.-smoothstep(256.f,302.f,f));
    float slow=saturate(.4f*dye.y+.26f*dye.x+.46f*vel.w);
    vel.xyz+=dt*(.29f*(wind-vel.xyz)+float3(0.,0.,8.27)*vel.w);
    vel.xyz+=dt*(4.46f*roll+2.38f*edge)*slow;
    vel.w*=exp(-.781f*dt);
    dye*=exp(-dt*float4(.427f,.618f,3.29f,1.661f));
    float side=r.x<0.?-1.:1.;
    float3 along=float3(abs(r.x),r.yz);
    float jet=sphere(along,float3(9.35,-3.3,2.),float3(2.62,3.97,2.36));
    inlet(vel,dye,water*jet,float3(2.6*side,.73,3.293)+roll*2.412,
          float4(.012,1.32,.0,.0),.083+power*.52);
    float sip=sphere(along,float3(8.64,2.643,1.18),float3(1.86,2.907,1.562));
    inlet(vel,dye,water*sip,float3(1.66*side,2.476,3.69)+roll*1.926,
          float4(.006,1.092,.0,.0),.072+power*.36);
    float hose=sphere(along,float3(4.36,7.61,1.18),float3(1.24,1.48,1.184));
    inlet(vel,dye,water*hose,float3(-1.27*side,.74,1.28)+roll*1.33,
          float4(.012,.426,.0,.0),.031);
    float flue=sphere(along,float3(6.43,-2.061,-.118),float3(4.12,5.356,2.84));
    float3 impact=float3((17.21+4.9*sin(11.56*t))*side,-3.82,5.27)+roll*3.66+edge*1.71;
    inlet(vel,dye,power*flue*fade,impact,float4(.149,1.339,.18,.0),.89);
    float cloud=sphere(along,float3(9.832,-.81,2.22),float3(4.316,4.41,3.44));
    inlet(vel,dye,power*cloud*fade,float3(9.1*side,-1.669,8.33)+roll*5.27+edge*2.2,
          float4(.08,1.47,.02,.0),.93);
    float fume=sphere(along,float3(6.81,-8.31,1.53),float3(4.1,4.71,3.81));
    inlet(vel,dye,power*fume*fade,float3(2.16*side,-5.349,7.53)+roll*6.3+edge*1.73,
          float4(.791,.429,.147,.0),.69);
    float burst=sphere(along,float3(5.147,-5.27,3.65),float3(2.13,2.14,3.316));
    inlet(vel,dye,power*burst*fade,float3(1.875*side,-2.33,11.6)+roll*4.8+edge*2.52,
          float4(.184,.916,.061,.0),.97);
    if(length(x.xy)>7.76f && x.z<.16f) {
        vel.z=max(0.f,vel.z);
        dye*=smoothstep(-.15f,.15f,x.z);
    }
    } else {
    float t=(f-300.)/30.f;
    float3 x=(float3(i)-.5*float3(n))*h+float3(0.,0.,-4.88);
    float3 roll=noise3(x*.818f,3.8f*t)+.46f*noise3(x*2.f,6.8f*t);
    float3 edge=noise3(x*6.2f,9.8f*t);
    float3 r=x+.127f*roll+.058f*edge;
    float3 wind=float3(-.651f,.816f,-.1f);
    if(f<297.01f) vel.xyz=wind;
    vel.xyz+=dt*(.474f*(wind-vel.xyz)-float3(0.,0.,1.35)*vel.w);
    vel.xyz+=dt*(.54f*roll+.29f*edge)*(dye.x+dye.y+vel.w);
    vel.w*=exp(-1.13f*dt);
    dye*=exp(-dt*float4(.38f,.491f,2.99f,1.613f));
    float fire=min(dye.w,saturate(vel.w-.12f)*4.2f*dt);
    dye.w-=fire;
    dye.z+=fire*1.36f;
    dye.x+=fire*.487f;
    vel.w+=fire*.64f;
    float feed=1.-smoothstep(354.f,364.f,f);
    float3 twist=roll*1.082f+edge*.62f;
    float soot=sphere(r,float3(3.72,-2.3,-4.37),float3(2.15,1.29,1.538));
    inlet(vel,dye,soot*feed,float3(-3.47,3.2,.16)+twist,float4(1.61,0.,0.,0.),.55);
    float d=sphere(r,float3(.28,-2.906,-4.71),float3(1.52,1.28,1.18));
    inlet(vel,dye,d*feed,float3(-1.14,3.65,.16)+twist,float4(1.316,0.,.06,0.),.37);
    float smoke=sphere(r,float3(1.14,-1.84,-3.23),float3(.99,.76,.643));
    inlet(vel,dye,smoke*feed,float3(-1.641,2.51,.028)+twist,float4(.651,0.,.01,0.),.46);
    float steam=sphere(r,float3(-3.31,-1.99,-4.74),float3(1.861,1.483,1.48));
    inlet(vel,dye,steam*feed,float3(1.195,2.73,-.03)+twist,float4(.055,1.128,0.,0.),.293);
    float back=sphere(r,float3(-2.33,.48,-6.338),float3(1.853,1.384,.941));
    inlet(vel,dye,back*feed,float3(.41,.51,-.1)+twist,float4(.062,.891,.027,0.),.42);
    float wave=.831f+.143f*sin(t*14.27f);
    float plume=sphere(r,float3(2.43,-1.65,-4.14),float3(1.14,1.43,.921))*wave;
    inlet(vel,dye,plume*feed,float3(-2.41,3.42,-.11)+1.23*twist,float4(.198,0.,1.73,1.4),1.11);
    float lick=sphere(r,float3(1.19+.28*sin(t*7.6),-.994,-3.816),float3(.542,.644,.362));
    inlet(vel,dye,lick*feed,float3(-1.024,2.75,.09)+twist,float4(.163,0.,1.11,.636),.985);
    }
    float3 boundary=float3(min(i,n-1-i));
    float weight=smoothstep(0.f,8.f,min(boundary.x,min(boundary.y,boundary.z)));
    outV.write(half4(vel),tid);
    outD.write(half4(max(dye*weight,0.f)),tid);
}
constant int3 X=int3(1,0,0),Y=int3(0,1,0),Z=int3(0,0,1);
kernel void spin(Field u [[texture(0)]],Output rot [[texture(1)]],
                 constant Params& w [[buffer(0)]],uint3 tid [[thread_position_in_grid]]) {
    int3 n=w.resolution.xyz,i=int3(tid);
    float3 a=vr(u,i+X,n)-vr(u,i-X,n),b=vr(u,i+Y,n)-vr(u,i-Y,n),c=vr(u,i+Z,n)-vr(u,i-Z,n);
    float3 curl=.5f*float3(b.z-c.y,c.x-a.z,a.y-b.x)/w.spacing.y;
    rot.write(half4(float4(curl,length(curl))),tid);
}
kernel void confine(Field u [[texture(0)]],Field rot [[texture(1)]],Output v [[texture(2)]],
                 constant Params& w [[buffer(0)]],uint3 tid [[thread_position_in_grid]]) {
    int3 n=w.resolution.xyz,i=int3(tid);
    float3 grad=float3(get(rot,i+X,n).w-get(rot,i-X,n).w,get(rot,i+Y,n).w-get(rot,i-Y,n).w,
                       get(rot,i+Z,n).w-get(rot,i-Z,n).w);
    float3 force=cross(grad/(length(grad)+.01f),float3(rot.read(tid).xyz));
    float4 m=float4(u.read(tid));
    m.xyz+=w.spacing.y*w.spacing.x*3.9f*force;
    v.write(half4(m),tid);
}
kernel void divergence(Field v [[texture(0)]],Output d [[texture(1)]],Output pressure [[texture(2)]],
                 constant Params& w [[buffer(0)]],uint3 tid [[thread_position_in_grid]]) {
    int3 n=w.resolution.xyz,i=int3(tid);
    float a=get(v,i+X,n).x-get(v,i-X,n).x+get(v,i+Y,n).y-get(v,i-Y,n).y+
            get(v,i+Z,n).z-get(v,i-Z,n).z;
    d.write(half4(.5f*a),tid);
    pressure.write(half4(0.),tid);
}
kernel void solve(Field p [[texture(0)]], Field d [[texture(1)]],Output r [[texture(2)]],
                  constant Params& w [[buffer(0)]],uint3 tid [[thread_position_in_grid]]) {
    int3 n=w.resolution.xyz,i=int3(tid);
    float a=get(p,i+X,n).x+get(p,i-X,n).x+get(p,i+Y,n).x+get(p,i-Y,n).x+
            get(p,i+Z,n).x+get(p,i-Z,n).x;
    r.write(half4((a-float(d.read(tid).x))/6.f),tid);
}
kernel void project(Field v [[texture(0)]],Field p [[texture(1)]],Output u [[texture(2)]],
                    constant Params& w [[buffer(0)]],uint3 tid [[thread_position_in_grid]]) {
    int3 n=w.resolution.xyz,i=int3(tid);
    float3 grad=float3(get(p,i+X,n).x-get(p,i-X,n).x,get(p,i+Y,n).x-get(p,i-Y,n).x,
                       get(p,i+Z,n).x-get(p,i-Z,n).x);
    float4 value=float4(v.read(tid));
    value.xyz-=grad*.5f;
    value.xyz*=min(1.f,(w.spacing.y>.1f?31.f:8.f)/max(.01f,length(value.xyz)));
    u.write(half4(value),tid);
}
"""#

let root = URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
let nx = 320, ny = 216, nz = 144
let count = nx*ny*nz
guard let gpu = MTLCreateSystemDefaultDevice(), gpu.name == "Apple M5 Pro",
      let queue = gpu.makeCommandQueue() else {fatalError("M5 Pro Metal が必要")}
let library = try gpu.makeLibrary(source:source,options:nil)
var kernels = [String:MTLComputePipelineState]()
for name in ["advect","correct","spin","confine","divergence","solve","project"] {
    kernels[name] = try gpu.makeComputePipelineState(function:library.makeFunction(name:name)!)
}
print("DEVICE",gpu.name,nx,ny,nz)
let shape = MTLSize(width:nx,height:ny,depth:nz)
let block = MTLSize(width:8,height:4,depth:4)
let region = MTLRegionMake3D(0,0,0,nx,ny,nz)
let blank = Data(repeating:0,count:count*8)
func field(_ channels:Int = 4) -> MTLTexture {
    let d = MTLTextureDescriptor()
    d.textureType = .type3D
    d.pixelFormat = channels==4 ? .rgba16Float : .r16Float
    d.width=nx
    d.height=ny
    d.depth=nz
    d.usage=[.shaderRead,.shaderWrite]
    d.storageMode = .shared
    let v = gpu.makeTexture(descriptor:d)!
    blank.withUnsafeBytes {
        v.replace(region:region,mipmapLevel:0,slice:0,withBytes:$0.baseAddress!,
                  bytesPerRow:nx*channels*2,bytesPerImage:nx*ny*channels*2)
    }
    return v
}
let velocity=field(), advance=field(), before=field(), after=field(), temp=field()
let advected=field(),curl=field(),div=field(1),ping=field(1),pong=field(1)
var dye=before, target=after
var packed=Data(repeating:0,count:count*16)
let onPad=CommandLine.arguments[2]=="deck"
let frames=Set(CommandLine.arguments.dropFirst(3).compactMap(Int.init))
let last=frames.max()!
struct Params {
    let spacing:SIMD4<Float>
    let resolution:SIMD4<Int32>
}
for f in (onPad ? 151 : 297)...last {
    let start=Date()
    autoreleasepool {
        let cmd=queue.makeCommandBuffer()!
        for j in 0..<2 {
            var params=Params(spacing:SIMD4<Float>(1/60,onPad ? 0.224 : 0.04,Float(f)-0.5+0.5*Float(j),1.0),
                              resolution:SIMD4<Int32>(Int32(nx),Int32(ny),Int32(nz),0))
            func run(_ kernel:String,_ args:MTLTexture...) {
                let encoder=cmd.makeComputeCommandEncoder()!
                encoder.setComputePipelineState(kernels[kernel]!)
                for (index,m) in args.enumerated() { encoder.setTexture(m,index:index) }
                encoder.setBytes(&params,length:MemoryLayout<Params>.stride,index:0)
                encoder.dispatchThreads(shape,threadsPerThreadgroup:block)
                encoder.endEncoding()
            }
            run("advect",velocity,dye,advance,advected)
            run("correct",velocity,dye,advance,advected,temp,target)
            run("spin",temp,curl)
            run("confine",temp,curl,advance)
            run("divergence",advance,div,ping)
            for _ in 0..<6 {
                run("solve",ping,div,pong)
                run("solve",pong,div,ping)
            }
            run("project",advance,ping,velocity)
            swap(&dye,&target)
        }
        cmd.commit()
        cmd.waitUntilCompleted()
        if cmd.status != .completed { fatalError(String(describing:cmd.error)) }
        if frames.contains(f) {
            let file=root.appendingPathComponent(String(format:"mix%04d.bin",f))
            packed.withUnsafeMutableBytes { buffer in
                for (j,v) in [dye,velocity].enumerated() {
                    v.getBytes(buffer.baseAddress!.advanced(by:j*count*8),bytesPerRow:nx*8,
                               bytesPerImage:nx*ny*8,from:region,mipmapLevel:0,slice:0)
                }
            }
            try! packed.write(to:file,options:.atomic)
        }
        print(f,cmd.gpuEndTime-cmd.gpuStartTime,Date().timeIntervalSince(start))
        fflush(stdout)
    }
}
