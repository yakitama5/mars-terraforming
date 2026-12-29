def summarize(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("rows は空でないリストが必要")
    seen = {"attempt": set(), "who": set()}
    topics, streak = {}, {}
    for i, r in enumerate(rows):
        if not isinstance(r, dict):
            raise ValueError(f"{i}行目: dict ではない")
        for k in ("topic", "count"):
            if type(r.get(k)) is not int or r[k] < 1:  # bool も除外
                raise ValueError(f"{i}行目: {k} は1以上の整数")
        for k, used in seen.items():
            v = r.get(k)
            if not isinstance(v, str) or not v:
                raise ValueError(f"{i}行目: {k} は空でない文字列")
            if v in used:
                raise ValueError(f"{i}行目: {k} が重複: {v}")
            used.add(v)
        verdict, t = r.get("verdict"), r["topic"]
        if verdict not in ("PASS", "FAIL"):
            raise ValueError(f"{i}行目: verdict は PASS か FAIL")
        s = topics.setdefault(t, {
            "topic": t, "latest": "", "verdict": "", "attempts": 0,
            "failures": 0, "pairs": 0, "longest_fail": 0, "history": []})
        failed = verdict == "FAIL"
        streak[t] = streak.get(t, 0) + 1 if failed else 0
        s["latest"], s["verdict"] = r["attempt"], verdict
        s["attempts"] += 1
        s["failures"] += failed
        s["pairs"] += r["count"]
        s["longest_fail"] = max(s["longest_fail"], streak[t])
        s["history"].append(r["attempt"])
    return [topics[t] for t in sorted(topics)]


if __name__ == "__main__":
    def row(t, a, w, v="PASS", c=1):
        return {"topic": t, "attempt": a, "who": w, "verdict": v, "count": c}

    out = summarize([row(2, "z", "w1", "FAIL", 3), row(1, "m", "w2"),
                     row(2, "b", "w3", "FAIL", 4), row(2, "a", "w4", "PASS", 5)])
    assert [s["topic"] for s in out] == [1, 2]
    assert out[1] == {"topic": 2, "latest": "a", "verdict": "PASS", "attempts": 3,
                      "failures": 2, "pairs": 12, "longest_fail": 2,
                      "history": ["z", "b", "a"]}
    bad = [[], None, ["x"], [{}], [row(True, "a", "w")], [row(0, "a", "w")],
           [row(1, "", "w")], [row(1, "a", "w", "pass")], [row(1, "a", "w", c=True)],
           [row(1, "a", "w1"), row(2, "a", "w2")], [row(1, "a", "w"), row(2, "b", "w")]]
    for b in bad:
        try:
            summarize(b)
        except ValueError:
            continue
        raise AssertionError(f"ValueError にならない: {b!r}")
    print("OK")
