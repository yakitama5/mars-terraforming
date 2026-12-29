"""先行分を再撮影せず、全コマ走査に1度ずつ現れることを照合。Claude Code Opus 5.6。"""
def capture_order(events, expected):
    def is_frame(x):
        return type(x) is int and x > 0

    if type(expected) is not list or not expected or not all(map(is_frame, expected)):
        raise ValueError("expected は正の int の非空リストが必要です")
    if any(a >= b for a, b in zip(expected, expected[1:])):
        raise ValueError("expected は重複なしの昇順が必要です")

    try:
        log = list(events)
    except TypeError as exc:
        raise ValueError("events は反復可能である必要があります") from exc

    for event in log:
        if type(event) not in (tuple, list) or len(event) != 2:
            raise ValueError(f"不正なイベント形式: {event!r}")
        kind, frame = event
        if type(kind) is not str or kind not in ("saved", "verified") or not is_frame(frame):
            raise ValueError(f"不正なイベント値: {event!r}")

    split = len(log) - len(expected)
    if split < 0:
        raise ValueError("イベントが不足しています")

    head, scan = log[:split], log[split:]
    early = [frame for _, frame in head]
    early_set = set(early)

    if any(kind != "saved" for kind, _ in head):
        raise ValueError("先行分に saved 以外が含まれています")
    if len(early_set) != len(early) or not early_set <= set(expected):
        raise ValueError("先行分に重複または対象外のコマがあります")

    for (kind, frame), want in zip(scan, expected):
        want_kind = "verified" if want in early_set else "saved"
        if frame != want or kind != want_kind:
            raise ValueError(
                f"走査の不一致: 期待 {(want_kind, want)!r}, 実際 {(kind, frame)!r}"
            )

    return early + [frame for kind, frame in scan if kind == "saved"]
