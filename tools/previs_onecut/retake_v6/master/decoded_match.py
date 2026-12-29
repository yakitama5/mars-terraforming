import hashlib

_END = object()


def compare_decoded(first, second, expected, size):
    """2本の復号フレーム列と期待ハッシュ列を1コマずつ厳密に照合する。"""
    if type(size) is not int or size <= 0:
        raise ValueError("sizeは正のintでなければなりません")
    sources, names = [first, second, expected], ("first", "second", "expected")
    total, manifest, n = hashlib.sha256(), hashlib.sha256(), 1

    def fail(reason, cause=None):
        raise ValueError(f"{n}コマ目: {reason}") from cause

    for i, name in enumerate(names):
        try:
            sources[i] = iter(sources[i])
        except Exception as e:
            fail(f"{name}を反復できません: {e!r}", e)
    while True:
        items = []
        for name, it in zip(names, sources):
            try:
                items.append(next(it, _END))
            except Exception as e:
                fail(f"{name}の読み取りに失敗: {e!r}", e)
        ended = [name for name, x in zip(names, items) if x is _END]
        if len(ended) == 3:
            if n == 1:
                fail("フレームが0件です")
            return {"frames": n - 1, "bytes": (n - 1) * size,
                    "sha256": total.hexdigest(), "manifest": manifest.hexdigest()}
        if ended:
            fail(f"数不一致: {', '.join(ended)}が先に終了")
        a, b, want = items
        for name, x in (("first", a), ("second", b)):
            if type(x) is not bytes:
                fail(f"{name}の型エラー: {type(x).__name__}")
            if len(x) != size:
                fail(f"{name}の長さ不一致: {len(x)} != {size}")
        if type(want) is not str:
            fail(f"expectedの型エラー: {type(want).__name__}")
        if len(want) != 64 or not set(want) <= set("0123456789abcdef"):
            fail("expectedがSHA256小文字hexではありません")
        if a != b:
            fail("画素列が一致しません")
        digest = hashlib.sha256(a)
        if digest.hexdigest() != want:
            fail("ハッシュが一致しません")
        total.update(a)
        manifest.update(digest.digest())
        n += 1


if __name__ == "__main__":
    def sha(x):
        return hashlib.sha256(x).hexdigest()

    def broken():
        yield b"abc"
        raise OSError("破損")

    F = [b"abc", b"def", b"ghi"]
    H = [sha(x) for x in F]
    good = {"frames": 3, "bytes": 9, "sha256": sha(b"abcdefghi"),
            "manifest": sha(b"".join(map(bytes.fromhex, H)))}
    if compare_decoded(iter(F), iter(F), iter(H), 3) != good:
        raise SystemExit("NG: 成功ケース")
    swapped = [F[1], F[0], F[2]]
    cases = [  # 名前, first, second, expected, size, メッセージに含まれるべき文字列
        ("順番", F, swapped, H, 3, "1コマ目: 画素列"),
        ("両方の順番", swapped, swapped, H, 3, "1コマ目: ハッシュ"),
        ("欠落", F, [F[0], F[2]], H, 3, "2コマ目: 画素列"),
        ("内容違い", F, [F[0], b"deX", F[2]], H, 3, "2コマ目: 画素列"),
        ("末尾不足", F, F[:2], H, 3, "3コマ目: 数不一致"),
        ("末尾余分", F, F + [b"xyz"], H, 3, "4コマ目: 数不一致"),
        ("ハッシュ不足", F, F, H[:2], 3, "3コマ目: 数不一致"),
        ("コマ長", F, [F[0], b"de", F[2]], H, 3, "2コマ目: secondの長さ"),
        ("破損", broken(), F, H, 3, "2コマ目: firstの読み取り"),
        ("画素の型", F, [bytearray(b"abc")], H, 3, "1コマ目: secondの型"),
        ("ハッシュの型", F, F, [None], 3, "1コマ目: expectedの型"),
        ("大文字hex", F, F, [H[0].upper()], 3, "1コマ目: expectedが"),
        ("反復不可", None, F, H, 3, "1コマ目: firstを反復"),
        ("ゼロ件", [], [], [], 3, "1コマ目: フレームが0件"),
        ("size=0", F, F, H, 0, "sizeは正"),
        ("size=bool", F, F, H, True, "sizeは正"),
    ]
    for name, a, b, h, size, text in cases:
        try:
            compare_decoded(a, b, h, size)
        except ValueError as e:
            if text not in str(e):
                raise SystemExit(f"NG: {name}: {e}")
        else:
            raise SystemExit(f"NG: {name}: 例外が出ません")
    print("自己検査OK")
