"""オフライン動画試写室 zip の出荷検査(標準ライブラリのみ、Python 3.11 以降)"""
import io
import re
import stat
import tempfile
import unicodedata
import warnings
import zipfile
import zlib
from pathlib import Path

CHUNK = 1024 * 1024  # 一度に読む上限(1MiB)


def _fold(name):
    """大小文字と Unicode 正規化の差を吸収した衝突判定用キー"""
    text = unicodedata.normalize("NFKD", unicodedata.normalize("NFD", name).casefold())
    return unicodedata.normalize("NFKD", text.casefold())


def _check_names(names):
    """危険なパス、重複、衝突を拒否する"""
    seen, files = {}, set()
    for name in names:
        if not isinstance(name, str) or "\\" in name or "\0" in name:
            raise ValueError(f"不正なパス: {name!r}")
        parts = name.split("/")  # 絶対パスやディレクトリ項目は空要素として現れる
        if any(p in ("", ".", "..") or re.match(r"[A-Za-z]:", p) for p in parts):
            raise ValueError(f"不正なパス: {name!r}")
        if name in files:
            raise ValueError(f"重複: {name!r}")
        files.add(name)
        # 親ディレクトリ同士、およびファイルとディレクトリの衝突も調べる
        for i in range(1, len(parts) + 1):
            entry = ("/".join(parts[:i]), i == len(parts))
            if seen.setdefault(_fold(entry[0]), entry) != entry:
                raise ValueError(f"衝突: {name!r}")
    return files


def _compare(zf, info, source):
    """1 メンバを照合先とストリーム比較し、バイト数を返す"""
    if not isinstance(source, bytes) and not (isinstance(source, Path) and source.is_file()):
        raise ValueError(f"照合先が不正: {info.filename!r}")
    with (io.BytesIO(source) if isinstance(source, bytes) else source.open("rb")) as src:
        size = src.seek(0, io.SEEK_END)
        src.seek(0)
        if info.file_size != size:  # 展開前にサイズ差を弾く
            raise ValueError(f"内容不一致(サイズ): {info.filename!r}")
        with zf.open(info) as member:
            while True:
                actual = member.read(CHUNK)
                if actual != src.read(CHUNK):
                    raise ValueError(f"内容不一致: {info.filename!r}")
                if not actual:  # 双方が終端に到達(CRC も検査済み)
                    return size


def verify_bundle(archive, expected):
    """正常なら (件数, 総バイト数) を返し、検査不合格なら ValueError を送出する"""
    if not isinstance(expected.get("index.html"), bytes):
        raise ValueError("index.html は bytes で必須")
    try:
        with zipfile.ZipFile(archive) as zf:
            infos = zf.infolist()
            # NUL 切り詰めや区切り変換を受ける前の名前で検査する
            names = _check_names([i.orig_filename for i in infos])
            if names != _check_names(expected):
                raise ValueError(f"名前集合の不一致: {sorted(names ^ set(expected))}")
            for info in infos:
                if stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG):
                    raise ValueError(f"通常ファイル以外(symlink 等): {info.filename!r}")
                # bz2/lzma は展開量を制限できないため対象外とする
                if info.flag_bits & 1 or info.compress_type not in (0, zipfile.ZIP_DEFLATED):
                    raise ValueError(f"暗号化または非対応の圧縮: {info.filename!r}")
            total = sum(_compare(zf, i, expected[i.orig_filename]) for i in infos)
            return len(infos), total
    except (zipfile.BadZipFile, zlib.error, EOFError, RuntimeError) as exc:
        raise ValueError(f"zip が破損または非対応: {exc}") from exc


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        movie, target = Path(tmp, "movie.bin"), Path(tmp, "bundle.zip")
        movie.write_bytes(b"0123456789abcdef" * 70000)  # 1MiB 超で分割読みを通す
        data, html = movie.read_bytes(), b"<!doctype html><title>test</title>"
        good = [("index.html", html), ("media/a.mp4", data)]
        want = {"index.html": html, "media/a.mp4": movie}
        link = zipfile.ZipInfo("media/a.mp4")
        link.create_system, link.external_attr = 3, (stat.S_IFLNK | 0o777) << 16
        cases = [("成功", good, want, None), ("欠落", good[:1], want, "名前集合"),
                 ("破損", [good[0], ("media/a.mp4", data[:-1] + b"X")], want, "内容不一致"),
                 ("重複", good + good[1:], want, "重複"),
                 ("symlink", [good[0], (link, data)], want, "symlink")]
        for bad in ("MEDIA/b", "Index.html", "../x", "a//b", "C:/x", "a\\b", "/x"):
            word = "衝突" if bad in ("MEDIA/b", "Index.html") else "不正なパス"
            cases.append((bad, good + [(bad, b"x")], want | {bad: b"x"}, word))
        pair = {"\u304c.txt": b"x", "\u304b\u3099.txt": b"x"}  # 「が」の NFC と NFD
        cases.append(("正規化衝突", good + list(pair.items()), want | pair, "衝突"))
        cases.append(("CRC 破損", good, want, "破損"))
        for label, entries, spec, word in cases:
            with warnings.catch_warnings(), zipfile.ZipFile(target, "w") as out:
                warnings.simplefilter("ignore")  # 重複名の警告は意図どおり
                for entry_name, body in entries:
                    out.writestr(entry_name, body)
            if label == "CRC 破損":  # 無圧縮の本文を直接書き換える
                target.write_bytes(target.read_bytes().replace(b"<title>", b"<titLe>", 1))
            try:
                result = verify_bundle(target, spec)
            except ValueError as exc:
                if word is None or word not in str(exc):
                    raise
            else:
                if word is not None or result != (2, len(html) + len(data)):
                    raise RuntimeError(f"セルフテスト失敗: {label}")
        print(f"セルフテスト成功: {len(cases)} 件")
