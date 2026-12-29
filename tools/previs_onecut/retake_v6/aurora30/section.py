import math

def cross_section(terms, d):
    """真横から見た (中心輝度, FWHM)。I(x)=Σ √π P exp(-k d - x²/w²)/w"""
    if not terms or d < 0:
        raise ValueError("terms は1個以上、d >= 0 が必要")
    ws = [w0 + s * d for _, w0, s, _ in terms]
    logs = [math.log(P * math.sqrt(math.pi) / w) - k * d
            for (P, _, _, k), w in zip(terms, ws)]
    m = max(logs)
    a = [math.exp(v - m) for v in logs]  # 正規化し、強い減衰でも半値幅を安定化
    total = math.fsum(a)
    center = math.exp(m) * total
    c = math.sqrt(math.log(2))
    lo, hi = min(ws) * c, max(ws) * c    # 半値点は必ずこの区間内
    if len(terms) > 1:
        for _ in range(80):
            x = (lo + hi) / 2
            if math.fsum(q * math.exp(-(x / w) ** 2) for q, w in zip(a, ws)) > total / 2:
                lo = x
            else:
                hi = x
    return center, lo + hi

if __name__ == "__main__":
    # 単一成分: 解析値
    P, w0, s, k, d = 2.0, 0.5, 0.1, 0.3, 4.0
    w = w0 + s * d
    I, F = cross_section([(P, w0, s, k)], d)
    assert math.isclose(I, P * math.sqrt(math.pi) * math.exp(-k * d) / w, rel_tol=1e-12)
    assert math.isclose(F, 2 * w * math.sqrt(math.log(2)), rel_tol=1e-12)

    # 混合: 体積発光 e を視線 y 方向に台形積分
    terms = [(1.0, 0.3, 0.05, 0.2), (3.0, 1.0, 0.2, 0.1)]
    def project(x, d, n=4000):
        L = 10 * max(w0 + s * d for _, w0, s, _ in terms)
        h = 2 * L / n
        def e(y):
            return sum(P * math.exp(-k * d - (x*x + y*y) / (w0 + s*d)**2) / (w0 + s*d)**2
                       for P, w0, s, k in terms)
        return h * (math.fsum(e(-L + i * h) for i in range(1, n)) + (e(-L) + e(L)) / 2)
    for d in (0.0, 2.0, 10.0):
        I, F = cross_section(terms, d)
        assert math.isclose(project(0, d), I, rel_tol=1e-9)
        assert math.isclose(project(F / 2, d), I / 2, rel_tol=1e-9)
    print("OK")
