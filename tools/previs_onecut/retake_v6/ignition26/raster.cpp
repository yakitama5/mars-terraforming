// raster.hpp : 汎用ソフトウェアZバッファ（C++17標準のみ）
//
// ライブラリ: c++ -std=c++17 -O3 -shared -fPIC -x c++ raster.hpp -o libraster.so
// テスト    : c++ -std=c++17 -O3 -DTEST -x c++ raster.hpp -o raster_test
//
// raster は外部シンボルとして出力するため、include は1つの翻訳単位だけで行うこと。
// 非有限値の検査が無効になるため、-ffast-math は使わないこと。
//
// 戻り値: 0=成功, -1=NULLポインタ, -2=寸法や枚数が不正, -3=カメラ引数が不正
//
// depth は h*w の行優先配列。未描画の画素は呼び出し側で +inf 等に初期化しておく。
// 既存値が NaN の画素は更新しない。
#ifndef SOFTWARE_ZBUFFER_RASTER_HPP
#define SOFTWARE_ZBUFFER_RASTER_HPP

#include <algorithm>
#include <cmath>
#include <cstddef>

namespace zbuf_detail {
namespace {

struct Cam { double x, y, z; };     // カメラ空間の頂点
struct Scr { double u, v, q; };     // 画面座標と逆深度 q=1/z

// 走査線との交点を求めるための辺
struct Edge {
    Scr a, b;                       // a が補間の基準点
    double vlo, vhi, ulo, uhi, qlo, qhi;
    double du, dq;                  // v が1増えるときの u, q の変化量
};

constexpr double kMaxCam = 1e38;    // float へ安全に戻せる範囲
constexpr double kMaxScr = 1e100;   // 後続の積が溢れない範囲

// 基準点を頂点の並び順によらず決める。
// 共有辺の交点が両側の三角形で同じ値になり、隙間が生じない。
// 原点に近い端点を選ぶのは、巨大座標での桁落ちを抑えるため。
inline bool base_first(const Scr& a, const Scr& b) {
    const double ma = std::fabs(a.u) + std::fabs(a.v);
    const double mb = std::fabs(b.u) + std::fabs(b.v);
    if (ma != mb) return ma < mb;
    if (a.u != b.u) return a.u < b.u;
    return a.v < b.v;
}

inline Edge make_edge(const Scr& p, const Scr& r) {
    Edge e;
    const bool f = base_first(p, r);
    e.a = f ? p : r;
    e.b = f ? r : p;
    e.vlo = std::min(p.v, r.v); e.vhi = std::max(p.v, r.v);
    e.ulo = std::min(p.u, r.u); e.uhi = std::max(p.u, r.u);
    e.qlo = std::min(p.q, r.q); e.qhi = std::max(p.q, r.q);
    const double dv = e.b.v - e.a.v;
    e.du = (e.b.u - e.a.u) / dv;
    e.dq = (e.b.q - e.a.q) / dv;
    return e;
}

// カメラ空間で退化（重複点・共線）しているか
inline bool degenerate(const Cam* c) {
    const double ax = c[1].x - c[0].x, ay = c[1].y - c[0].y, az = c[1].z - c[0].z;
    const double bx = c[2].x - c[0].x, by = c[2].y - c[0].y, bz = c[2].z - c[0].z;
    const double nx = ay * bz - az * by;
    const double ny = az * bx - ax * bz;
    const double nz = ax * by - ay * bx;
    const double n2 = nx * nx + ny * ny + nz * nz;
    const double a2 = ax * ax + ay * ay + az * az;
    const double b2 = bx * bx + by * by + bz * bz;
    return !(n2 > 1e-28 * a2 * b2);
}

// z>=near_z の側を残す。結果は最大4頂点の凸多角形。
inline int clip_near(const Cam* in, double near_z, Cam* out) {
    int m = 0;
    for (int i = 0; i < 3; ++i) {
        const Cam& p = in[i];
        const Cam& r = in[(i + 1) % 3];
        const bool pi = p.z >= near_z, ri = r.z >= near_z;
        if (pi) out[m++] = p;
        if (pi != ri) {
            // 常に内側から外側へ補間し、共有辺の切断点を一致させる
            const Cam& s = pi ? p : r;
            const Cam& o = pi ? r : p;
            const double t = (near_z - s.z) / (o.z - s.z);
            out[m++] = Cam{s.x + t * (o.x - s.x), s.y + t * (o.y - s.y), near_z};
        }
    }
    return m;
}

// 凸多角形を走査線で塗る。
// 逆深度は画面上で一次式なので、辺上の補間と行内の補間を重ねた結果は
// 三角形の重心座標による逆深度補間と数学的に等しい。
// 面積で割らないため、細長い三角形でも安定する。
inline void fill_convex(float* depth, int w, int h, const Scr* s, int m) {
    double umin = s[0].u, umax = s[0].u, vmin = s[0].v, vmax = s[0].v;
    double area = 0.0;
    for (int i = 1; i < m; ++i) {
        umin = std::min(umin, s[i].u); umax = std::max(umax, s[i].u);
        vmin = std::min(vmin, s[i].v); vmax = std::max(vmax, s[i].v);
        if (i + 1 < m)
            area += (s[i].u - s[0].u) * (s[i + 1].v - s[0].v)
                  - (s[i].v - s[0].v) * (s[i + 1].u - s[0].u);
    }
    if (area == 0.0) return;        // 真横から見た面など

    // int へ変換する前に double のまま画面内へ制限する
    const double fy0 = std::max(0.0, std::ceil(vmin - 0.5));
    const double fy1 = std::min(double(h) - 1.0, std::floor(vmax - 0.5));
    if (fy0 > fy1 || umax < 0.5 || umin > double(w) - 0.5) return;

    Edge edges[4];
    int ne = 0;
    for (int i = 0; i < m; ++i) {
        const Scr& p = s[i];
        const Scr& r = s[(i + 1) % m];
        // 水平な辺の端点は隣の辺が必ず含むので省ける
        if (p.v != r.v) edges[ne++] = make_edge(p, r);
    }

    const int y0 = int(fy0), y1 = int(fy1);
    for (int y = y0; y <= y1; ++y) {
        const double py = y + 0.5;
        double xl = 0, xr = 0, ql = 0, qr = 0;
        bool found = false;
        for (int i = 0; i < ne; ++i) {
            const Edge& e = edges[i];
            if (py < e.vlo || py > e.vhi) continue;
            double u, q;
            if (py == e.a.v)      { u = e.a.u; q = e.a.q; }   // 頂点上は厳密値
            else if (py == e.b.v) { u = e.b.u; q = e.b.q; }
            else {
                const double d = py - e.a.v;
                u = std::min(e.uhi, std::max(e.ulo, e.a.u + d * e.du));
                q = std::min(e.qhi, std::max(e.qlo, e.a.q + d * e.dq));
            }
            if (!found) { xl = xr = u; ql = qr = q; found = true; }
            else {
                if (u < xl) { xl = u; ql = q; }
                if (u > xr) { xr = u; qr = q; }
            }
        }
        if (!found) continue;

        // 境界上の画素中心は両側とも含める（最小値更新なので重複は無害）
        const double fx0 = std::max(0.0, std::ceil(xl - 0.5));
        const double fx1 = std::min(double(w) - 1.0, std::floor(xr - 0.5));
        if (fx0 > fx1) continue;
        const int x0 = int(fx0);
        const int count = int(fx1) - x0 + 1;

        const double qlo = std::min(ql, qr), qhi = std::max(ql, qr);
        const double width = xr - xl;
        double step = 0.0, q0 = qhi;    // 幅がほぼ0なら手前側の値を使う
        if (width > 1e-9) {
            step = (qr - ql) / width;
            const double px = x0 + 0.5;
            // 画面に近い端を基準にして桁落ちを抑える
            q0 = std::fabs(xl) <= std::fabs(xr) ? ql + (px - xl) * step
                                                : qr + (px - xr) * step;
        }

        float* row = depth + std::size_t(y) * std::size_t(w) + std::size_t(x0);
        // 分岐のない形にして自動ベクトル化を促す
        for (int i = 0; i < count; ++i) {
            double q = q0 + step * double(i);
            q = q < qlo ? qlo : q;
            q = q > qhi ? qhi : q;
            const float z = float(1.0 / q);
            const float old = row[i];
            row[i] = z < old ? z : old;
        }
    }
}

}  // namespace
}  // namespace zbuf_detail

// triangles      : ワールド空間の三角形 (n,3,3)
// world_to_camera: 行優先 3x4。カメラ座標は +X右, +Y下, +Z前方
// 非有限値や絶対値1e38超のカメラ座標を含む三角形は、その1枚だけを無視する。
extern "C" int raster(float* depth, int w, int h, const float* triangles, int n,
                      const double* world_to_camera,
                      double fx, double fy, double cx, double cy, double near_z) {
    using namespace zbuf_detail;

    if (w <= 0 || h <= 0 || n < 0) return -2;
    if (!depth || !world_to_camera || (n > 0 && !triangles)) return -1;
    if (!std::isfinite(fx) || !std::isfinite(fy) || !std::isfinite(cx) ||
        !std::isfinite(cy) || !std::isfinite(near_z) ||
        fx <= 0.0 || fy <= 0.0 || near_z <= 0.0) return -3;
    for (int i = 0; i < 12; ++i)
        if (!std::isfinite(world_to_camera[i])) return -3;

    const double* M = world_to_camera;
    for (int t = 0; t < n; ++t) {
        const float* p = triangles + std::size_t(t) * 9;
        Cam c[3];
        bool ok = true;
        for (int k = 0; k < 3; ++k) {
            const double X = p[k * 3], Y = p[k * 3 + 1], Z = p[k * 3 + 2];
            c[k].x = M[0] * X + M[1] * Y + M[2]  * Z + M[3];
            c[k].y = M[4] * X + M[5] * Y + M[6]  * Z + M[7];
            c[k].z = M[8] * X + M[9] * Y + M[10] * Z + M[11];
            // NaN は比較が偽になるので、ここで一緒に除外される
            ok = ok && std::fabs(c[k].x) <= kMaxCam &&
                       std::fabs(c[k].y) <= kMaxCam &&
                       std::fabs(c[k].z) <= kMaxCam;
        }
        if (!ok) continue;
        if (c[0].z < near_z && c[1].z < near_z && c[2].z < near_z) continue;
        if (degenerate(c)) continue;

        Cam poly[4];
        const int m = clip_near(c, near_z, poly);
        if (m < 3) continue;

        Scr s[4];
        for (int i = 0; i < m; ++i) {
            s[i].u = cx + fx * poly[i].x / poly[i].z;
            s[i].v = cy + fy * poly[i].y / poly[i].z;
            s[i].q = 1.0 / poly[i].z;
            ok = ok && std::fabs(s[i].u) <= kMaxScr &&
                       std::fabs(s[i].v) <= kMaxScr && std::isfinite(s[i].q);
        }
        if (ok) fill_convex(depth, w, h, s, m);
    }
    return 0;
}

#ifdef TEST
#undef NDEBUG                       // リリース設定でも assert を有効にする
#include <cassert>
#include <cstdio>
#include <limits>
#include <vector>

namespace {

constexpr int W = 64, H = 48;
constexpr double F = 32.0, CX = 32.0, CY = 24.0;
const float INF = std::numeric_limits<float>::infinity();
const double I34[12] = {1,0,0,0, 0,1,0,0, 0,0,1,0};
using Buf = std::vector<float>;

int draw(Buf& d, const Buf& t, double near_z = 0.1, const double* M = I34) {
    return raster(d.data(), W, H, t.data(), int(t.size() / 9), M, F, F, CX, CY, near_z);
}

bool close_to(double a, double b) { return std::fabs(a - b) <= 1e-5 * std::fabs(b); }

// 画面座標(u,v)と深度zからカメラ空間の頂点を作って追加する
void push_uv(Buf& t, double u, double v, double z) {
    t.push_back(float((u - CX) / F * z));
    t.push_back(float((v - CY) / F * z));
    t.push_back(float(z));
}

// 傾いた平面 z=2+0.2x+0.1y を解析解と比較する
void test_analytic() {
    const Buf front = {-4,-4,0.8f, 12,-4,4.0f, -4,12,2.4f};
    const Buf back  = {-4,-4,0.8f, -4,12,2.4f, 12,-4,4.0f};
    // 軸の入れ替えと平行移動: cam=(wy+1, wz-2, wx+3)
    const double M[12] = {0,1,0,1, 0,0,1,-2, 1,0,0,3};
    Buf world;
    for (std::size_t i = 0; i < front.size(); i += 3) {
        world.push_back(front[i + 2] - 3.0f);
        world.push_back(front[i] - 1.0f);
        world.push_back(front[i + 1] + 2.0f);
    }
    Buf a(W * H, INF), b(W * H, INF), c(W * H, INF);
    assert(draw(a, front) == 0);
    assert(draw(b, back) == 0);
    assert(draw(c, world, 0.1, M) == 0);
    for (int y = 0; y < H; ++y) for (int x = 0; x < W; ++x) {
        const double X = (x + 0.5 - CX) / F, Y = (y + 0.5 - CY) / F;
        const double z = 2.0 / (1.0 - 0.2 * X - 0.1 * Y);
        const int i = y * W + x;
        assert(close_to(a[i], z));
        assert(close_to(b[i], z));  // 裏面
        assert(close_to(c[i], z));  // 外部行列
    }
}

// 床 y=1 の解析解は z=1/Y。カメラ裏へ伸びる部分を切る。
void check_floor(const Buf& t, double near_z) {
    Buf d(W * H, INF);
    assert(draw(d, t, near_z) == 0);
    for (int y = 0; y < H; ++y) for (int x = 0; x < W; ++x) {
        const double Y = (y + 0.5 - CY) / F;
        const float v = d[y * W + x];
        if (Y > 0 && 1.0 / Y >= near_z) assert(close_to(v, 1.0 / Y));
        else assert(v == INF);
    }
}

void test_clipping() {
    const Buf one_in = {-1000,1,-10, 1000,1,-10, 0,1,1000};     // 1頂点が前方
    const Buf two_in = {0,1,-10, 1000,1,1000, -1000,1,1000};    // 2頂点が前方
    const Buf quad = {-1000,1,-10, 1000,1,-10, 1000,1,1000,     // 共有辺ごと切る
                      -1000,1,-10, 1000,1,1000, -1000,1,1000};
    for (double nz : {0.1, 2.0}) {
        check_floor(one_in, nz);
        check_floor(two_in, nz);
        check_floor(quad, nz);
    }
    Buf d(W * H, INF);
    assert(draw(d, {-1,-1,-2, 1,-1,-2, 0,1,-2}) == 0);          // 全体が裏
    for (float v : d) assert(v == INF);
}

void test_existing_and_offscreen() {
    Buf t;
    push_uv(t, 10, 10, 2); push_uv(t, 30, 10, 2); push_uv(t, 10, 30, 2);
    Buf nearer(W * H, 1.0f), farther(W * H, 5.0f);
    assert(draw(nearer, t) == 0);
    assert(draw(farther, t) == 0);
    for (int y = 0; y < H; ++y) for (int x = 0; x < W; ++x) {
        const bool in = x >= 10 && y >= 10 && x + y + 1 <= 40;
        assert(nearer[y * W + x] == 1.0f);
        assert(farther[y * W + x] == (in ? 2.0f : 5.0f));
    }

    // 何も描かれないはずの入力
    const float nan = std::numeric_limits<float>::quiet_NaN();
    const Buf none = {
        1e30f,0,2, 2e30f,0,2, 1e30f,1e30f,2,    // 巨大な画面外
        -9,0,2, -8,0,2, -9,1,2,                 // 左の画面外
        nan,0,2, 1,0,2, 0,1,2,                  // NaN
        INF,0,2, 1,0,2, 0,1,2,                  // 無限大
        0,0,2, 0,0,2, 0,0,2,                    // 1点に縮退
        -1,-1,2, 0,0,2, 1,1,2                   // 共線
    };
    // 前後に番兵を置き、範囲外書き込みも検出する
    Buf g(W * H + 2 * W, 7.0f);
    assert(raster(g.data() + W, W, H, none.data(), int(none.size() / 9),
                  I34, F, F, CX, CY, 0.1) == 0);
    for (float v : g) assert(v == 7.0f);

    // 画面を覆う巨大三角形は、画面内だけを正しく塗る
    const Buf huge = {-1e20f,-1e20f,2, 3e20f,-1e20f,2, -1e20f,3e20f,2};
    assert(raster(g.data() + W, W, H, huge.data(), 1, I34, F, F, CX, CY, 0.1) == 0);
    for (int i = 0; i < int(g.size()); ++i) {
        if (i >= W && i < W + W * H) assert(close_to(g[i], 2.0));
        else assert(g[i] == 7.0f);
    }
}

void test_watertight() {
    // 頂点を揺らした格子で画面全体を覆う
    constexpr int N = 16;
    unsigned seed = 12345;
    auto rnd = [&seed]() {
        seed = seed * 1664525u + 1013904223u;
        return double(seed >> 8) / double(1u << 24);
    };
    for (int trial = 0; trial < 200; ++trial) {
        Buf v;
        for (int j = 0; j <= N; ++j) for (int i = 0; i <= N; ++i) {
            const double u = -8 + 5.0 * i + (rnd() - 0.5) * 2.0;
            const double q = -8 + 4.0 * j + (rnd() - 0.5) * 2.0;
            push_uv(v, u, q, 2.0 + 2.0 * rnd());
        }
        Buf t;
        auto add = [&](int i, int j) {
            const std::size_t k = std::size_t(j * (N + 1) + i) * 3;
            for (std::size_t a = 0; a < 3; ++a) t.push_back(v[k + a]);
        };
        for (int j = 0; j < N; ++j) for (int i = 0; i < N; ++i) {
            add(i, j); add(i + 1, j); add(i + 1, j + 1);
            add(i, j); add(i + 1, j + 1); add(i, j + 1);
        }
        Buf d(W * H, INF);
        assert(draw(d, t) == 0);
        for (float z : d) assert(z > 1.99f && z < 4.01f);
    }

    // 共有頂点がちょうど画素中心にある扇形
    const double c = 20.5, r = 5.3;
    const double q[4][2] = {{c-r,c-r}, {c+r,c-r}, {c+r,c+r}, {c-r,c+r}};
    Buf t;
    for (int i = 0; i < 4; ++i) {
        const int k = (i + 1) % 4;
        push_uv(t, c, c, 2);
        push_uv(t, q[i][0], q[i][1], 2);
        push_uv(t, q[k][0], q[k][1], 2);
    }
    Buf d(W * H, INF);
    assert(draw(d, t) == 0);
    for (int y = 0; y < H; ++y) for (int x = 0; x < W; ++x) {
        const bool in = std::abs(x - 20) <= 5 && std::abs(y - 20) <= 5;
        assert((d[y * W + x] != INF) == in);
    }
}

void test_arguments() {
    Buf d(W * H, 3.0f);
    const Buf t = {-1,-1,2, 1,-1,2, 0,1,2};
    const double nan = std::numeric_limits<double>::quiet_NaN();
    double bad[12];
    std::copy(I34, I34 + 12, bad);
    bad[5] = nan;
    assert(raster(nullptr, W, H, t.data(), 1, I34, F, F, CX, CY, 0.1) < 0);
    assert(raster(d.data(), W, H, nullptr, 1, I34, F, F, CX, CY, 0.1) < 0);
    assert(raster(d.data(), W, H, t.data(), 1, nullptr, F, F, CX, CY, 0.1) < 0);
    assert(raster(d.data(), 0, H, t.data(), 1, I34, F, F, CX, CY, 0.1) < 0);
    assert(raster(d.data(), W, -1, t.data(), 1, I34, F, F, CX, CY, 0.1) < 0);
    assert(raster(d.data(), W, H, t.data(), -1, I34, F, F, CX, CY, 0.1) < 0);
    assert(raster(d.data(), W, H, t.data(), 1, I34, 0, F, CX, CY, 0.1) < 0);
    assert(raster(d.data(), W, H, t.data(), 1, I34, F, F, nan, CY, 0.1) < 0);
    assert(raster(d.data(), W, H, t.data(), 1, I34, F, F, CX, CY, 0.0) < 0);
    assert(raster(d.data(), W, H, t.data(), 1, bad, F, F, CX, CY, 0.1) < 0);
    assert(raster(d.data(), W, H, nullptr, 0, I34, F, F, CX, CY, 0.1) == 0);
    for (float v : d) assert(v == 3.0f);    // 失敗時も depth は不変
}

}  // namespace

int main() {
    test_analytic();
    test_clipping();
    test_existing_and_offscreen();
    test_watertight();
    test_arguments();
    std::puts("全テスト成功");
    return 0;
}
#endif  // TEST

#endif  // SOFTWARE_ZBUFFER_RASTER_HPP
