// steel_native.ENGINE の BVH と steel_check.VALIDATE の線分対三角形検査を前置してビルド。
Tree arms, deliveryLines, nozzles[2], otherFeeds;
double armMargin;

extern "C" void setup(const char* directory) {
    int index = 0;
    for (auto t : {&stationary, &ship, &feed, &deck}) {
        char path[4096];
        snprintf(path, sizeof(path), "%s/tree%d.bin", directory, index++);
        FILE* fp = fopen(path, "rb");
        assert(fp);
        fseek(fp, 0, SEEK_END);
        t->a.resize(ftell(fp)/sizeof(Tri));
        rewind(fp);
        assert(fread(t->a.data(), sizeof(Tri), t->a.size(), fp) == t->a.size());
        fclose(fp);
    }
    // 初回の口金離脱に限り自分の口と給水管を除外できるよう木を分ける。
    for (auto &t : feed.a) {
        auto &tree = t.port == 4 ? nozzles[0] : t.port == 6 ? nozzles[1] : otherFeeds;
        tree.a.push_back(t);
    }
    auto end = remove_if(stationary.a.begin(), stationary.a.end(), [](const Tri& t){
        if (!delivery(t.part)) return false;
        deliveryLines.a.push_back(t);
        return true;
    });
    stationary.a.erase(end, stationary.a.end());
    for (auto t : {&stationary,&ship,&feed,&deck,&deliveryLines,&nozzles[0],&nozzles[1],&otherFeeds})
        t->build(0,t->a.size());
    char path[4096];
    snprintf(path, sizeof(path), "%s/lift.bin", directory);
    FILE* fp = fopen(path, "rb");
    assert(fp && fread(lift,sizeof(float),4800,fp) == 4800);
    fclose(fp);
}

extern "C" void pose(int n, const float* xyz, double margin) {
    arms.b.clear();
    arms.a.resize(n);
    for (int i=0;i<n;i++) copy_n(xyz+9*i,9,arms.a[i].data);
    arms.build(0,n);
    armMargin = margin;
}

// 1=構造物、2=可動腕、3=機体、4=配管、5=口金離脱中、6=床露光。
int sweep(V a, V b, double r, double start, double stop, bool emerging, int port) {
    if (test(stationary,0,a,b,r)) return 1;
    if (test(arms,0,a,b,r+armMargin)) return 2;
    // 機体の高さ表が線形になる1/8コマの境界で分割。
    V x=a; x.z-=height(start);
    for (int k=int(start*8)+1;;k++) {
        double f=min(k*.125,stop);
        V y=stop==start?b:a+(b-a)*((f-start)/(stop-start));
        y.z-=height(f);
        if (test(ship,0,x,y,r)) return 3;
        if (f>=stop) break;
        x=y;
    }
    if (!emerging) {
        if (test(feed,0,a,b,r) || test(deliveryLines,0,a,b,r)) return 4;
    } else {
        if (test(otherFeeds,0,a,b,r) || test(nozzles[port==4],0,a,b,r)) return 4;
        if (test(nozzles[port==6],0,a,b,r) || test(deliveryLines,0,a,b,r)) return 5;
        array<const Tri*,256> inside{};
        deliveryLines.parity(a,0,inside);
        feed.parity(a,0,inside);
        for (int i:{77,94,95,125,83,101,131}) if (inside[i]) return 5;
    }
    return 0;
}

struct Sample { V previous,p,v,landing; double radius,previousRadius,age,port,sinceLanding; };
extern "C" void check(int f, int n, const Sample *rows, int *status) {
    atomic<int> next(0);
    auto worker=[&](){
        for (;;) {
            int start=next.fetch_add(256);
            if (start>=n) return;
            for (int i=start;i<min(n,start+256);i++) {
                if (status[i]>=1 && status[i]<=4) continue;
                bool emerging=status[i]==5;
                auto &s=rows[i];
                double r=s.radius+.002;
                double start=f-min(1.,30*s.age), landing=f-s.sinceLanding;
                double width=max(s.previousRadius,s.radius)+.005;
                bool split=landing>start && landing<f;
                int hit=sweep(s.previous,split?s.landing:s.p,width,start,split?landing:f,
                              emerging,int(s.port));
                if (split && (hit==0 || hit==5))
                    hit=sweep(s.landing,s.p,width,landing,f,false,int(s.port));
                if (hit==0 || hit==5) {
                    V a=s.p-s.v*(1./120.), b=s.p+s.v*(1./120.);
                    hit=sweep(a,b,r,f-.25,f+.25,emerging,int(s.port));
                    if (!hit && emerging && 30*s.age<=.25) hit=5;
                    if (!hit && (min(a.z,b.z)<=r || test(deck,0,a,b,r))) hit=6;
                }
                status[i]=hit;
            }
        }
    };
    thread a(worker),b(worker),c(worker);worker();a.join();b.join();c.join();
}

// 前進計算の接触履歴・口金例外を参照せず、残った全粒の両端を直接照合する。
extern "C" int audit(int f,int n,const double* rows) {
    int bad=0;
    for (int i=0;i<n;i++,rows+=7) {
        V p{rows[0],rows[1],rows[2]},v{rows[3],rows[4],rows[5]};
        V a=p-v*(1./120.),b=p+v*(1./120.);
        double r=rows[6];
        const Tri* t=test(stationary,0,a,b,r);
        if (!t) t=test(deliveryLines,0,a,b,r);
        if (!t) t=test(feed,0,a,b,r);
        if (!t) t=test(deck,0,a,b,r);
        if (!t) t=test(arms,0,a,b,r+armMargin);
        for (int k=-2;k<2&&!t;k++) {
            V u=p+v*(k/240.),w=p+v*((k+1)/240.);
            u.z-=height(f+k*.125);
            w.z-=height(f+(k+1)*.125);
            t=test(ship,0,u,w,r);
        }
        if (t) bad++;
    }
    return bad;
}
