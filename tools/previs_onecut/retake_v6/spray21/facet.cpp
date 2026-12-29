// steel_native.ENGINE の Tree と高さ補間、clearance.cpp の setup, pose を利用。
// カテゴリーごとに最初の実交差を記録。三角形を貫く細い鋼材にも両方向の辺の検査を行う。
struct Result {
    double state, part, face, port, time, alpha, x, y, z;
};
using Face = array<V,3>;
struct Film {
    Face p, velocity;
    array<double,3> alpha;
    int source;
    Result* out;
    int group;
    double margin;
    Face at(double t) const {
        Face f;
        for (int i=0;i<3;i++) f[i]=p[i]+velocity[i]*t;
        return f;
    }
    int channel(const Tri&t) const {
        if (group==2) return t.port==source ? 2:3;
        if (group==0 && delivery(t.part)) return 4;
        return group;
    }
};

inline bool apart(const Face& a,const Face& b,const Face& target,V n,double margin) {
    // 法線は中央姿勢で選ぶが、分離は区間両端の6頂点の凸包で判定。
    // 線形移動なら間の全姿勢を含む。回転する支持腕には移動上界を足す。
    double length=n.sq();
    if (length<1e-32) return false;
    double u=n.dot(target[1]-target[0]), v=n.dot(target[2]-target[0]);
    double pad=(margin+1.e-10)*sqrt(length);
    double low=min(0.,min(u,v))-pad, high=max(0.,max(u,v))+pad;
    bool under=true, over=true;
    for(int i=0;i<3;i++) {
        double x=n.dot(a[i]-target[0]),y=n.dot(b[i]-target[0]);
        under=under && max(x,y)<low;
        over=over && min(x,y)>high;
        if (!under&&!over) return false;
    }
    return true;
}

bool cut(V a,V b,const Face &f,double& t,double& u,double& v) {
    V e=f[1]-f[0],h=f[2]-f[0],r=b-a,w=a-f[0],n=e.cross(h);
    double den=n.dot(r);
    if (abs(den)<1e-26) return false;
    t=-n.dot(w)/den;
    if (t<0 || t>1) return false;
    V p=w+r*t;
    u=p.cross(h).dot(n)/n.sq();
    v=e.cross(p).dot(n)/n.sq();
    return u>=-1e-10 && v>=-1e-10 && u+v<=1.+1e-10;
}

void intersect(const Film& film,const Tri& tri,const Face& a,const Face& b,
               double left,double right,int depth) {
    Result &result=film.out[film.channel(tri)];
    if (result.state==2) return;
    Face x, y={tri.a(0),tri.a(1),tri.a(2)};
    for (int i=0;i<3;i++) x[i]=(a[i]+b[i])*.5;
    V n=(y[1]-y[0]).cross(y[2]-y[0]), m=(x[1]-x[0]).cross(x[2]-x[0]);
    if (apart(a,b,y,n,film.margin)||apart(a,b,y,m,film.margin)) return;
    for (int i=0;i<3;i++) {
        V e=x[(i+1)%3]-x[i];
        for (int j=0;j<3;j++)
            if (apart(a,b,y,e.cross(y[(j+1)%3]-y[j]),film.margin)) return;
        if (apart(a,b,y,m.cross(e),film.margin)) return;
    }
    double alpha=-1;
    V point=x[0];
    auto &c=film.alpha;
    for (int i=0;i<3;i++) {
        int j=(i+1)%3;
        double t,u,v;
        if (cut(x[i],x[j],y,t,u,v)) {
            double value=c[i]+t*(c[j]-c[i]);
            if (value>alpha) { alpha=value; point=x[i]+(x[j]-x[i])*t; }
        }
        if (cut(y[i],y[j],x,t,u,v)) {
            double value=c[0]+u*(c[1]-c[0])+v*(c[2]-c[0]);
            if (value>alpha) { alpha=value; point=y[i]+(y[j]-y[i])*t; }
        }
    }
    double mid=.5*(left+right);
    if (alpha>=0 && m.sq()>1e-28) {
        if (alpha>0 || result.state<1)
            result={alpha>0?2.:1.,double(tri.part),double(tri.face),double(tri.port),mid,
                    alpha,point.x,point.y,point.z};
        return;
    }
    // 残余を合格扱いにせず別途集計。可動腕の本検査は時間区間を別に細分する。
    if (depth>=15 || film.margin>0 || m.sq()<1.e-28) {
        if (result.state==0)
            result={-1,double(tri.part),double(tri.face),double(tri.port),mid,
                    -1.,point.x,point.y,point.z};
        return;
    }
    intersect(film,tri,a,x,left,mid,depth+1);
    intersect(film,tri,x,b,mid,right,depth+1);
}

void walk(const Tree &tree,int index,const Node& box,const Film& film,const Face& a,
          const Face& b,double left,double right) {
    const Node &node=tree.b[index];
    for (int j=0;j<3;j++)
        if (box.hi[j]<node.lo[j]||box.lo[j]>node.hi[j]) return;
    if (node.l) {
        walk(tree,node.l,box,film,a,b,left,right);
        walk(tree,node.r,box,film,a,b,left,right);
        return;
    }
    for (int i=node.i;i<node.j;i++) {
        const Tri& tri=tree.a[i];
        if (film.out[film.channel(tri)].state==2) continue;
        bool possible=true;
        for (int j=0;j<3;j++) {
            double u=tri.data[j],v=tri.data[j+3],w=tri.data[j+6];
            if (max(u,max(v,w))<box.lo[j] || min(u,min(v,w))>box.hi[j]) { possible=false;break; }
        }
        if (possible) intersect(film,tri,a,b,left,right,0);
    }
}

void sweepFace(const Tree& tree,Film& film,int channel,Face a,Face b,
               double lo,double hi,double margin=0) {
    Node box;
    for (int k=0;k<3;k++) for(int j=0;j<3;j++) {
        box.lo[j]=min(box.lo[j],min(a[k][j],b[k][j])-margin);
        box.hi[j]=max(box.hi[j],max(a[k][j],b[k][j])+margin);
    }
    film.group=channel;
    film.margin=margin;
    walk(tree,0,box,film,a,b,lo,hi);
}

extern "C" void examine(int f, int count, double* points, int* ids, Result* out) {
    atomic<int> next(0);
    auto worker=[&]() {
        for (;;) {
            int start=next.fetch_add(128);
            if (start>=count) break;
            for (int i=start;i<min(count,start+128);i++) {
                Film film;
                film.out=out+7*i;
                film.source=ids[3*i]/3267;
                for (int j=0;j<3;j++) {
                    const double* row=points+7*ids[3*i+j];
                    film.p[j]=V{row[0],row[1],row[2]};
                    film.velocity[j]=V{row[3],row[4],row[5]};
                    film.alpha[j]=row[6];
                }
                Face a=film.at(-.25), b=film.at(.25);
                sweepFace(stationary,film,0,a,b,-.25,.25);
                sweepFace(feed,film,2,a,b,-.25,.25);
                sweepFace(deliveryLines,film,4,a,b,-.25,.25);
                sweepFace(deck,film,5,a,b,-.25,.25);
                sweepFace(arms,film,6,a,b,-.25,.25,armMargin);
                for (int k=-2;k<2;k++) {
                    double t=k*.125,u=t+.125;
                    Face l=film.at(t), r=film.at(u);
                    for (int j=0;j<3;j++) { l[j].z-=height(f+t); r[j].z-=height(f+u); }
                    sweepFace(ship,film,1,l,r,t,u);
                }
            }
        }
    };
    thread a(worker), b(worker), c(worker); worker();a.join();b.join();c.join();
}
