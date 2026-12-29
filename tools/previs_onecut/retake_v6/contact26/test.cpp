Tree mounts[4];
extern "C" void init(int n, const float *points){
    for(int j=0;j<4;j++){
        Tree &tree=mounts[j];tree.a.resize(n);
        for(int i=0;i<n;i++){
            auto &t=tree.a[i];copy_n(points+9*(n*j+i),9,t.data);
            t.part=j;t.face=i;t.port=-1;
        }
        tree.build(0,n);
    }
}
int collision(V a,V b,double r){
    for(int j=0;j<4;j++) if(test(mounts[j],0,a,b,r))return j+1;
    return 0;
}
extern "C" void inspect(int n,Exposure *rows,int *out){
 for(int i=0;i<n;i++){
    auto &e=rows[i];V p{e.p[0],e.p[1],e.p[2]},v{e.v[0],e.v[1],e.v[2]};
    out[i]=collision(p-v*(1./120.),p+v*(1./120.),e.r);
 }
}
extern "C" void segments(int n,double *rows,int *out){
 for(int i=0;i<n;i++,rows+=7)
    out[i]=collision({rows[0],rows[1],rows[2]},{rows[3],rows[4],rows[5]},rows[6]);
}
extern "C" void trace(int n,Track *rows,double *out){
 atomic<int>next(0);
 auto worker=[&](){
    for(;;){
        int begin=next.fetch_add(256); if(begin>=n)return;
        for(int i=begin;i<min(begin+256,n);i++){
            Track &q=rows[i];double end=q.start+q.life*30+.25;
            if(end<194.75)continue;
            for(double f=q.start;f<end;f+=1.){
                double finish=min(end,f+1.);
                if(collision(q.pos(f),q.pos(finish),q.size(f)+.006)){
                    out[i]=f;
                    break;
                }
            }
        }
    }
 };
 thread x(worker),y(worker);worker();x.join();y.join();
}
