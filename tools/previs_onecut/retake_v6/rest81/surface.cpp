#include <algorithm>
#include <cmath>
#include <cstddef>
#include <limits>

// 共有辺の符号を両側の三角形で厳密に反転させるため、FMA縮約を禁止
#pragma STDC FP_CONTRACT OFF

static inline double cross2(double ax, double ay, double bx, double by) {
    return ax * by - ay * bx;
}

extern "C" int surfaces(int w, int h, int n, int m, const float* xyz, const int* abc,
                        float* depth, int* face, float* bary) {
    if (w <= 0 || h <= 0 || n <= 0 || m <= 0) return -1;
    if (!xyz || !abc || !depth || !face || !bary) return -1;
    for (std::size_t i = 0, e = std::size_t(m) * 3; i < e; ++i)
        if (abc[i] < 0 || abc[i] >= n) return -1;

    const std::size_t count = std::size_t(w) * std::size_t(h);
    std::fill(depth, depth + count, std::numeric_limits<float>::infinity());
    std::fill(face, face + count, -1);
    std::fill(bary, bary + count * 3, 0.0f);

    for (int f = 0; f < m; ++f) {
        const int* t = abc + std::size_t(f) * 3;
        double X[3], Y[3], Z[3];
        for (int k = 0; k < 3; ++k) {
            const float* p = xyz + std::size_t(t[k]) * 3;
            X[k] = p[0]; Y[k] = p[1]; Z[k] = p[2];
        }
        if (!(Z[0] > 0 && Z[1] > 0 && Z[2] > 0)) continue;
        const double area = cross2(X[1] - X[0], Y[1] - Y[0], X[2] - X[0], Y[2] - Y[0]);
        if (area == 0) continue;
        const double s = area > 0 ? 1.0 : -1.0;  // 両面対応

        // 画素中心が外接矩形に入る範囲
        const auto bx = std::minmax({X[0], X[1], X[2]});
        const auto by = std::minmax({Y[0], Y[1], Y[2]});
        const int x0 = int(std::max(0.0, std::ceil(bx.first - 0.5)));
        const int y0 = int(std::max(0.0, std::ceil(by.first - 0.5)));
        const int x1 = int(std::min(w - 1.0, std::floor(bx.second - 0.5)));
        const int y1 = int(std::min(h - 1.0, std::floor(by.second - 0.5)));

        for (int y = y0; y <= y1; ++y) {
            const double ay = Y[0] - (y + 0.5), cy = Y[1] - (y + 0.5), dy = Y[2] - (y + 0.5);
            for (int x = x0; x <= x1; ++x) {
                const double ax = X[0] - (x + 0.5), cx = X[1] - (x + 0.5), dx = X[2] - (x + 0.5);
                const double e0 = s * cross2(cx, cy, dx, dy);
                const double e1 = s * cross2(dx, dy, ax, ay);
                const double e2 = s * cross2(ax, ay, cx, cy);
                if (e0 < 0 || e1 < 0 || e2 < 0) continue;  // 辺上は含む
                const double sum = e0 + e1 + e2;
                if (!(sum > 0)) continue;

                // q の総和 / sum が補間された逆深度
                const double q0 = e0 / Z[0], q1 = e1 / Z[1], q2 = e2 / Z[2];
                const double q = q0 + q1 + q2;
                const float z = float(sum / q);
                const std::size_t i = std::size_t(y) * std::size_t(w) + std::size_t(x);
                if (!(z < depth[i])) continue;  // 同深度は小さい面番号を優先
                depth[i] = z;
                face[i] = f;
                bary[i * 3 + 0] = float(q0 / q);
                bary[i * 3 + 1] = float(q1 / q);
                bary[i * 3 + 2] = float(q2 / q);
            }
        }
    }
    return 0;
}
