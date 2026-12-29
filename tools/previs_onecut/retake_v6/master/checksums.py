import hashlib
import os
import stat
import tempfile
import unicodedata
from pathlib import Path


def make_list(files: list[Path]) -> str:
    """shasum -a 256 -c 互換の一覧を返す。不正な入力は ValueError。"""
    def key(st):
        return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, stat.S_IFMT(st.st_mode)

    if not files:
        raise ValueError("入力が空です")
    if len({p.parent.resolve() for p in files}) != 1:
        raise ValueError("親フォルダが一致しません")
    names = [p.name for p in files]
    for name in names:
        if not name or "\\" in name or any(unicodedata.category(c) == "Cc" for c in name):
            raise ValueError(f"使用できない名前です: {name!r}")
    if len(set(names)) != len(names):
        raise ValueError("名前が重複しています")
    lines, buf = [], memoryview(bytearray(1 << 20))
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_BINARY", 0)
    for p in sorted(files, key=lambda q: q.name.encode("utf-8")):
        before = os.lstat(p)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"通常ファイルではありません: {p.name!r}")
        digest, total = hashlib.sha256(), 0
        with open(os.open(p, flags), "rb", buffering=0) as f:
            same = key(os.fstat(f.fileno())) == key(before)
            while same and total <= before.st_size and (n := f.readinto(buf)):
                digest.update(buf[:n])
                total += n
            same = same and total == before.st_size and key(os.fstat(f.fileno())) == key(before)
        if not same or key(os.lstat(p)) != key(before):
            raise ValueError(f"読み取り中に変更されました: {p.name!r}")
        lines.append(f"{digest.hexdigest()}  {p.name}\n")
    return "".join(lines)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        a, ja, sub, link = root / "a.txt", root / "日本語.txt", root / "sub", root / "link"
        a.write_bytes(b"abc")
        ja.write_bytes(b"")
        sub.mkdir()
        (sub / "b.txt").write_bytes(b"b")
        link.symlink_to(a)
        assert make_list([ja, a]) == (
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad  a.txt\n"
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  日本語.txt\n")
        for bad in ([], [a, sub / "b.txt"], [a, a], [root / "x\ny"], [root / "x\\y"], [link], [sub]):
            try:
                make_list(bad)
            except ValueError:
                continue
            raise AssertionError(f"エラーになりません: {bad}")
    print("OK")
