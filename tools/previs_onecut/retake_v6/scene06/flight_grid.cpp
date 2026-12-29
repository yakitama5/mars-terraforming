#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

// 注意: 無限大を使うため -ffast-math は不可。visit の戻り値は double に変換できること。
template<class F>
double trace_grid(const double* a, int n, double x, double y,
                  double vx, double vy, double tmax, F visit) {
    if (!a || n < 2) throw std::invalid_argument("trace_grid: 格子が不正");
    if (!std::isfinite(x) || !std::isfinite(y) || !std::isfinite(vx) ||
        !std::isfinite(vy) || !std::isfinite(tmax) || tmax < 0)
        throw std::invalid_argument("trace_grid: 引数が不正");
    if (!(x >= a[0] && x <= a[n-1] && y >= a[0] && y <= a[n-1]))
        throw std::out_of_range("trace_grid: 始点が領域外");
    if (tmax == 0) return -1;                       // 非零区間なし

    const double inf = std::numeric_limits<double>::infinity();
    const double eps = std::numeric_limits<double>::epsilon();
    const double tolT = 4 * eps, tolF = 8 * eps;    // 時刻と対角線判定の丸め許容(相対)
    // 初期セル(二分探索は開始時のみ)。境界上なら進行方向側、速度0なら右/上側を選ぶ
    auto locate = [&](double p, double v) {
        if (v < 0) return int(std::lower_bound(a, a + n, p) - a) - 1;
        const int k = int(std::upper_bound(a, a + n, p) - a) - 1;
        return v == 0 ? std::min(k, n - 2) : k;     // 上端の格子線上は内側セルへ
    };
    // 次の格子線への到達時刻。毎回始点から計算し、誤差を累積させない
    auto hit = [&](int k, double p, double v) {
        return v == 0 ? inf : (a[k + (v > 0)] - p) / v;
    };
    int i = locate(x, vx), j = locate(y, vy);
    if (i < 0 || j < 0 || i > n - 2 || j > n - 2)
        throw std::out_of_range("trace_grid: 開始直後に領域外");
    double tx = hit(i, x, vx), ty = hit(j, y, vy), t0 = 0;

    for (;;) {  // i,j は各軸で単調に動くため、反復は高々 2n 回で必ず停止する
        const double hx = a[i+1] - a[i], hy = a[j+1] - a[j];
        if (!(hx > 0 && hy > 0)) throw std::invalid_argument("trace_grid: a が狭義昇順でない");
        const double te = std::min(tx, ty);
        const bool last = tmax - te <= tolT * tmax; // 終点と境界の丸め差は同時とみなす
        const double t1 = last ? tmax : te;

        if (t1 > t0) {                              // 長さ0の区間は通知しない
            const double X = x - a[i], Y = y - a[j];
            // 対角線の符号付き判定値(正: lower側)。丸め誤差以内は対角線上の0とする
            auto side = [&](double t) {
                const double dx = vx * t, dy = vy * t;
                const double f = (X + dx) * hy - (Y + dy) * hx;
                const double e = tolF * ((std::abs(X) + std::abs(dx)) * hy
                                       + (std::abs(Y) + std::abs(dy)) * hx);
                return std::abs(f) <= e ? 0.0 : f;
            };
            const double f0 = side(t0), f1 = side(t1);
            bool lower = f0 > 0 || (f0 == 0 && f1 >= 0);  // 対角線上の走行は lower
            if ((f0 > 0 && f1 < 0) || (f0 < 0 && f1 > 0)) {
                const double td = t0 + (t1 - t0) * (f0 / (f0 - f1));
                if (td > t0 && td < t1) {           // 対角線で二分し、前半を先に通知
                    const double r = visit(t0, td, i, j, lower);
                    if (r >= 0) return r;
                    t0 = td;
                    lower = !lower;
                } else if (td <= t0) lower = !lower; // 前半が丸めで消えた場合
            }
            const double r = visit(t0, t1, i, j, lower);
            if (r >= 0) return r;
            t0 = t1;
        }
        if (last) return -1;

        // 丸め誤差以内で同時なら両軸を進め、格子点を斜めに通過する
        const bool cx = tx - te <= tolT * te, cy = ty - te <= tolT * te;
        if (cx) i += vx > 0 ? 1 : -1;
        if (cy) j += vy > 0 ? 1 : -1;
        if (i < 0 || j < 0 || i > n - 2 || j > n - 2)
            throw std::out_of_range("trace_grid: 経路が領域外に出た");
        if (cx) tx = hit(i, x, vx);
        if (cy) ty = hit(j, y, vy);
    }
}

namespace {
inline double press(double f) {
    auto ramp=[](double u){return u*u*u*(10.+u*(-15.+6.*u));};
    if(f<=94.)return 0.;
    if(f<100.)return .49*ramp((f-94.)/6.);
    if(f<=123.)return .49;
    return f<144. ? .49+.51*ramp((f-123.)/21.) : 1.;
}

// 三角面では基準面と圧密差がともに時刻の一次式。上に凸な放物線なら
// 両端の高さだけで除外できる。圧密中も正の二階微分の上限Kから下界を作る。
template<class F>
double first_zero(F &h,double l,double r,double a,double b,double K) {
    const double dt=r-l;
    if(b>0. && a>=0.){
        const double d=.5*K*dt*dt;
        // h(l+u*dt) >= a*(1-u)+b*u-d*u*(1-u)
        if(std::min(a,b)>=d*.25 || std::abs(a-b)>=d)return -1.;
    }
    if(K==0. && b<=0.) {
        for(int k=0;k<40;++k) {
            double m=.5*(l+r);
            if(h(m)>0.)l=m;else r=m;
        }
        return r;
    }
    if(dt<=2e-13)return b<=0. ? r : -1.;
    double m=.5*(l+r),c=h(m);
    double left=first_zero(h,l,m,a,c,K);
    if(left>=0.)return left;
    return first_zero(h,m,r,c,b,K);
}

double contact(const double* a,int n,const double* z,const double* delta,
               const double* p,const double* v,double begin,double edge,double limit,
               long long &faces) {
    const double x=p[0],y=p[1],vx=v[0],vy=v[1];
    auto test=[&](double l,double r,int i,int j,bool lower) {
        ++faces;
        double u=(x+vx*l-a[i])/(a[i+1]-a[i]),du=vx/(a[i+1]-a[i]);
        double w=(y+vy*l-a[j])/(a[j+1]-a[j]),dw=vy/(a[j+1]-a[j]);
        int k=n*j+i, m=k+(lower?1:n), end=k+n+1;
        if(!lower){std::swap(u,w);std::swap(du,dw);}
        const double z1=z[m]-z[k],z2=z[end]-z[m],d1=delta[m]-delta[k],d2=delta[end]-delta[m];
        const double base=z[k]+u*z1+w*z2,slope=du*z1+dw*z2;
        const double D=delta[k]+u*d1+w*d2,E=du*d1+dw*d2;
        auto h=[&](double t) {
            double s=t-l;
            return p[2]-edge+(v[2]-.81*t)*t-(base+s*slope)-press(begin+30.*t)*(D+s*E);
        };
        // 全区間共通の圧密速度・二階微分の絶対値上限。2区間は重ならず、
        // C2接続なので区間境界を跨ぐ場合にも同じ評価が成立する。
        double K=0.;
        if(D!=0. || E!=0.) {
            double lo=begin+30.*l,hi=begin+30.*r;
            if((lo<100. && hi>94.) || (lo<144. && hi>123.)) {
                const double f=lo<100. ? 5. : (30./21.);
                const double scale=lo<100. ? .49 : .51;
                K=std::max(0.,-1.62+scale*(2.*std::abs(E)*1.875*f+
                    std::max(std::abs(D),std::abs(D+(r-l)*E))*5.78*f*f));
            }
        }
        return first_zero(h,l,r,l==0.?0.:std::max(0.,h(l)),h(r),K);
    };
    return trace_grid(a,n,x,y,vx,vy,limit,test);
}
}

// バッチ単位でPythonと受け渡し。例外はC++境界で捕捉し、失敗粒子の番号を返す。
extern "C" int contacts(int n,const double* a,const double* z,const double* delta,
          int size,const double* p,const double* v,const double* begin,const double* edge,
          double* times,long long* faces) {
    *faces=0;
    for(int i=0;i<size;i++) {
        try {
            times[i]=contact(a,n,z,delta,p+3*i,v+3*i,begin[i],edge[i],2.,*faces);
            if(!(times[i]>=0.))return i;
        } catch(const std::exception&) {return i;}
    }
    return -1;
}
