import math


def measure(p, d, rmax=12.0, n=400):
    """円対称分布 p(d, r) の投影 I(x) から (I(0), 半値全幅, I(0.75)/I(0)) を返す。"""
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0 or n % 2:
        raise ValueError("n は正の偶数が必要です")
    if not (math.isfinite(rmax) and rmax > 0):
        raise ValueError("rmax は正の有限値が必要です")
    h = 2.0 * rmax / n

    def intensity(x):
        total = 0.0
        for i in range(n + 1):
            v = p(d, math.hypot(x, -rmax + i * h))
            if not (math.isfinite(v) and v >= 0):
                raise ValueError("p は非負の有限値が必要です")
            total += v * (1 if i in (0, n) else 4 if i % 2 else 2)
        return total * h / 3.0

    i0 = intensity(0.0)
    if not (math.isfinite(i0) and i0 > 0):
        raise ValueError("I(0) は正の有限値が必要です")
    lo, hi, half = 0.0, float(rmax), 0.5 * i0
    if intensity(hi) > half:
        raise ValueError("rmax 以内で半値に達しません")
    for _ in range(60):  # I(x) は x>=0 で単調減少と仮定
        mid = 0.5 * (lo + hi)
        if intensity(mid) > half:
            lo = mid
        else:
            hi = mid
    return i0, lo + hi, intensity(0.75) / i0


if __name__ == "__main__":
    cases = [
        # I(x) = sqrt(pi/2) * exp(-2x^2)
        ("exp(-2r^2)", lambda d, r: math.exp(-2 * r * r),
         (math.sqrt(math.pi / 2), math.sqrt(2 * math.log(2)), math.exp(-1.125))),
        # I(x) = (16/15) * (1-x^2)^(5/2)  (|x|<=1)
        ("max(0,1-r^2)^2", lambda d, r: max(0.0, 1 - r * r) ** 2,
         (16 / 15, 2 * math.sqrt(1 - 2 ** -0.4), 0.4375 ** 2.5)),
    ]
    for name, func, exact in cases:
        print(name)
        for label, a, b in zip(("I(0)", "FWHM", "I(.75)/I(0)"), measure(func, 0.0), exact):
            ok = "OK" if math.isclose(a, b, rel_tol=1e-3) else "NG"
            assert ok=="OK"
            print(f"  {label:12s} 数値={a:.8f} 解析={b:.8f} 差={a - b:+.1e} {ok}")
