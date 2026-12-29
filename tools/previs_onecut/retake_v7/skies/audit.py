"""追走と夕景の2区間を、前後の連続原画で比較する。"""
def probe(before, after, folder, *, night=False):
    # V6(before)とV7(after)の連番PNGを比較し、motion.json と compare.png を保存する
    import hashlib
    import json
    import cv2
    import numpy as np

    spans = [(953, 1074), (1101, 1194)]  # 差し替え区間(両端含む)
    picks = [980, 1051, 1119, 1141, 1151, 1171]
    if night:
        spans = [(1113, 1400)]
        picks = [1149, 1185, 1208, 1235, 1300, 1351]
    replaced = {g for a, b in spans for g in range(a, b + 1)}
    if folder.resolve() in (before.resolve(), after.resolve()):
        raise ValueError("出力先が原画フォルダと同じです")
    found = {int(p.stem) for p in after.glob("*.png") if p.stem.isdigit()}
    if replaced - found:
        raise FileNotFoundError(f"不足している通し番号 {sorted(replaced - found)}")

    def load(root, g):
        # 1回の読み込みで画像とsha256を得る
        path = root / f"{g:04d}.png"
        raw = path.read_bytes()
        img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        if img is None or img.shape != (720, 1280, 3):
            raise ValueError(f"読込失敗またはサイズ不正 {path}")
        return img, hashlib.sha256(raw).hexdigest()

    def luma(img):
        # 丸め誤差を避けるためfloatで輝度化(0..255)
        return cv2.cvtColor(img.astype(np.float32), cv2.COLOR_BGR2GRAY)

    def duplicates(hashes):
        # 同一sha256を持つGのグループ
        groups = {}
        for g, h in sorted(hashes.items()):
            groups.setdefault(h, []).append(g)
        return [{"sha256": h, "G": v} for h, v in groups.items() if len(v) > 1]

    old_hash, new_hash, thumbs, sections = {}, {}, {}, []
    for a, b in spans:
        rows, prev = [], None
        for g in range(a - 1, b + 2):  # 前後1枚を含める
            # 夜空の薄い雲は夕景の現像まで済んだ画に重ねる。つなぎの前後も同じ条件で検査する。
            origin = after.parent.parent / 'Gold03/plates' if night and 1101 <= g <= 1194 else before
            old, old_hash[g] = load(origin, g)
            if g in replaced:
                new, new_hash[g] = load(after, g)
            else:
                new, new_hash[g] = old, old_hash[g]
            if g in picks:
                thumbs[g] = [cv2.resize(im, (500, 281), interpolation=cv2.INTER_AREA)
                             for im in (old, new)]
            cur = (luma(old), luma(new))
            if prev is not None:
                d_old, d_new = (cv2.mean(cv2.absdiff(p, c))[0] for p, c in zip(prev, cur))
                rows.append({"from": g - 1, "to": g, "old": d_old, "new": d_new,
                             "new_minus_old": d_new - d_old})
            prev = cur
        for i, r in enumerate(rows):
            # 自分を除く前後3組の中央値と比較
            near = [x["new"] for x in rows[max(0, i - 3):i] + rows[i + 1:i + 4]]
            r["near_median"] = float(np.median(near))
            r["new_minus_median"] = r["new"] - r["near_median"]

        def top(key):
            return sorted(rows, key=lambda r: abs(r[key]), reverse=True)[:5]

        sections.append({
            "range": [a, b],
            "mean_old": float(np.mean([r["old"] for r in rows])),
            "mean_new": float(np.mean([r["new"] for r in rows])),
            "zero_pairs_old": [[r["from"], r["to"]] for r in rows if r["old"] == 0],
            "zero_pairs_new": [[r["from"], r["to"]] for r in rows if r["new"] == 0],
            "top5_new_vs_old": top("new_minus_old"),
            "top5_new_vs_median": top("new_minus_median"),
            "edges": {"enter": rows[0], "exit": rows[-1]},  # 区間の入口と出口
            "pairs": rows})

    result = {
        "metric": "全画面の輝度平均絶対差(0..255)",
        "replaced_count": len(replaced),
        "unexpected_after_G": sorted(found - replaced),
        "same_file_old_new_G": [g for g in sorted(replaced) if old_hash[g] == new_hash[g]],
        "sha256_duplicates_old": duplicates(old_hash),
        "sha256_duplicates_new": duplicates(new_hash),
        "sections": sections}

    # 左=旧、右=新 の比較画像を縦6行で作る
    lines = []
    for g in picks:
        for im, name in zip(thumbs[g], ("Base" if night else "V6", "V7")):
            for color, width in (((0, 0, 0), 4), ((255, 255, 255), 1)):
                cv2.putText(im, f"G{g:04d} {name}", (10, 28), cv2.FONT_HERSHEY_SIMPLEX,
                            0.8, color, width, cv2.LINE_AA)
        lines.append(np.hstack(thumbs[g]))
    ok, png = cv2.imencode(".png", np.vstack(lines))
    if not ok:
        raise RuntimeError("compare.pngの生成に失敗")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "compare.png").write_bytes(png.tobytes())
    (folder / "motion.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result

if __name__ == '__main__':
    from pathlib import Path
    import sys
    import cv2
    cv2.setNumThreads(1)
    base = Path(__file__).resolve().parents[2] / 'assets'
    name = sys.argv[1]
    assert name.isidentifier()
    target = base / 'v7_retake_assets/skies' / name
    report = probe(base / 'v6_retake_assets/C/01/show/plates', target / 'plates', target / 'quality',
                   night=name.startswith('Sable'))
    assert not report['sha256_duplicates_new'] and not report['unexpected_after_G']
    for part in report['sections']:
        assert not part['zero_pairs_new']
        worst = part['top5_new_vs_median'][0]
        print(part['range'], round(part['mean_old'],3), round(part['mean_new'],3),
              worst['to'], round(worst['new_minus_median'],3))
