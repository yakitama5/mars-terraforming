"""Issue #94 のパターン13を現行試写の時間で参照する。採用原画・編集表には書き込まない。"""
import base64
from decimal import Decimal
from pathlib import Path
import re

from kit import checked_path, require, sha

FOLDER = "docs/opening-previs/storyboard-pattern13"
MOVIE = "b3f4383edd0ede92791faa9a679b98170f2a61ad1febf8cc2fbe0f0982b10ee2"
# 原稿の図版順。船尾灯は02の背景にも見える。
REFERENCES = (
    ("char_01_", 2, 3), ("char_02_", 5, 10), ("prop_01_", 2, 3), ("prop_02_", 2, 4),
    ("prop_03_", 5, 7), ("prop_04_", 7, 7), ("prop_05_", 5, 8), ("prop_06_", 7, 11),
    ("env_01_", 6, 10),
)


def clock(value):
    minutes, seconds = value.split(":")
    point = (int(minutes)*60+Decimal(seconds))*30
    require(point == int(point) and 0 <= Decimal(seconds) < 60, value)
    return int(point)+1


def schedule(draft, guide):
    """監督原稿の想定タイム・目安尺・原稿の画像順と、現行Gを付した対照表を照合する。"""
    table = [line.strip("|").split("|") for line in draft.splitlines() if line.startswith("| **")]
    links = re.findall(r"!\[([^\]]+)\]\(\./([a-z0-9_/]+\.jpg)\)", draft)
    require(len(table)==12 and len(links)==21 and len(set(p for label,p in links))==21, "12案・参照9点")
    index = [line.strip("|").split("|") for line in guide.splitlines() if line.startswith("| [")]
    require(len(index)==12, "現行Gとの対照表")
    cuts = []
    cursor = 1291
    for n, (record, match) in enumerate(zip(table, index), 1):
        number, duration, times, move, action = (s.strip() for s in record)
        ref, timecode, scope, count, before = (s.strip() for s in match)
        label, path = links[n-1]
        token = f"{n:02}"
        first, after = map(clock, times.split("–"))
        require(number==f"**{token}**" and label==f"Cut {token}" and
                path.startswith(f"storyboard/cut_{token}_"), path)
        require(first == cursor < after and Decimal(duration.removesuffix("s"))*30 == after-first, times)
        require(ref.startswith(f"[{token}　") and ref.endswith(f"]({path})") and
                scope==f"{first}〜{after-1}" and int(count)==after-first and
                timecode==f"{(first-1)//1800:02}:{(first-1)//30%60:02}:{(first-1)%30:02}", ref)
        title = ref[4:ref.index("]")]
        refs = [i for i, (_, start, last) in enumerate(REFERENCES) if start<=n<=last]
        cuts.append(dict(n=token, first=first, last=after-1, title=title, path=path,
                         move=move.replace("**",""), action=action.replace("**",""), before=before, refs=refs))
        cursor = after
    require(cursor==2371, "パターン13の終端")
    for (label, path),(prefix, _, _) in zip(links[12:],REFERENCES):
        require(path.startswith("assets/"+prefix), label)
    return dict(cuts=cuts, assets=[dict(title=t, path=p) for t,p in links[12:]])


def read(root, movie, bundles=None, include_images=True):
    require(movie == MOVIE, "パターン13の比較対象はV9改訂1の通し版")
    expected = None
    if bundles is not None:
        board = [b for b in bundles if b["key"]=="pattern_13"]
        require(len(board)==1 and board[0]["group"]==5, "絵コンテの書庫")
        members = board[0]["entries"]
        expected = {r["file"]:r["sha256"] for r in members}
        require(len(expected)==len(members)==23, "絵コンテの収録点数")

    def original(path):
        name = FOLDER+"/"+path
        src = checked_path(Path(root),name)
        require(src.is_file() and (expected is None or expected.get(name)==sha(src)),name)
        return src
    data = schedule(*(original(name).read_text(encoding="utf8") for name in ("issue_71_comment.md","README.md")))
    if include_images:
        for row in data["cuts"]+data["assets"]:
            raw = original(row["path"]).read_bytes()
            require(raw.startswith(b"\xff\xd8\xff") and raw.endswith(b"\xff\xd9"), row["path"])
            row["image"] = base64.b64encode(raw).decode("ascii")
    return data
