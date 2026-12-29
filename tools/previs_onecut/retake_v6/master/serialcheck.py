"""Claude Code Opus 5.6 の区間検査。開始側の rc は未確定で null。"""
from pathlib import Path
import sys
import hashlib
import json
from datetime import datetime, timezone

def audit(events, allow_active=False):
    """直列実行を検証。okは記録の整合と重複なしを表し、異常終了はfailedだけに載せる。"""
    errors, failed, runs, opened, last, total = [], [], [], {}, {}, 0
    for i, e in enumerate(events):
        try:
            t = datetime.fromisoformat(e["time"].replace("Z", "+00:00"))
            pid, kind, args, rc = e["pid"], e["event"], e["args"], e.get("rc")
            if (t.utcoffset() is None or type(pid) is not int or kind not in ("start", "end")
                    or not isinstance(args, list) or not all(isinstance(a, str) for a in args)
                    or (type(rc) is not int if kind == "end" else rc is not None)):
                raise ValueError("項目の型または値が不正")
            t = t.astimezone(timezone.utc)
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as x:
            errors.append(f"[{i}] 不正な記録: {x!r}")
            continue
        if kind == "start":  # 同一pid内は書き込み順で対応付け、終了後の再利用は許す
            total += 1
            if pid in opened:
                errors.append(f"[{opened[pid][0]}] pid {pid} の終了前に [{i}] で再び開始")
            if pid in last and t < last[pid]:
                errors.append(f"[{i}] pid {pid} の前回終了より早い開始時刻")
            opened[pid] = (i, t, args)
        elif pid not in opened:
            errors.append(f"[{i}] pid {pid} に対応する開始がない終了")
        else:
            s, begin, start_args = opened.pop(pid)
            last[pid] = t
            if rc != 0:
                failed.append(s)
            if args != start_args:
                errors.append(f"[{i}] 開始 [{s}] とargsが不一致")
            if t < begin:
                errors.append(f"[{i}] 開始 [{s}] より早い終了時刻")
            else:
                runs.append((begin, t, s))
    active = sorted(s for s, _, _ in opened.values())
    if active and not (allow_active and len(active) == 1):
        errors.append(f"終了記録がない開始: {active}")
    far = datetime.max.replace(tzinfo=timezone.utc)  # 稼働中は終端なしの区間とみなす
    busy, covered, prev = 0.0, None, None
    for begin, end, s in sorted(runs + [(b, far, s) for s, b, _ in opened.values()]):
        if prev and begin < prev[0]:
            errors.append(f"[{prev[1]}] と [{s}] の実行が重複")
        if s not in active:  # 重複分を二重計上しない完了区間の合計
            busy += max(0.0, (end - max(begin, covered or begin)).total_seconds())
            covered = max(end, covered or end)
        prev = max(prev or (end, s), (end, s))
    return {"ok": not errors, "total": total, "failed": sorted(failed),
            "errors": errors, "active": active, "busy_seconds": busy}


def check_synthetic():
    def entry(p,k,t):
        return dict(pid=p,event=k,time=f'2026-12-27T00:00:{t:02d}+00:00',args=['test'],rc=None if k=='start'else 0)
    a=entry(1,'start',0)
    b=entry(1,'end',2)
    c=entry(2,'start',2)
    d=entry(2,'end',3)
    assert audit([a,b,c,d])['busy_seconds']==3
    assert audit([a,b,dict(c,pid=1),dict(d,pid=1)])['ok']
    assert audit([a,dict(b,rc=1)])['failed']==[0]
    assert audit([a,b,c],True)['ok'] and not audit([a,b,c])['ok']
    assert not audit([a,a,b])['ok'] and not audit([b])['ok']
    assert not audit([a,entry(2,'start',1),b,d])['ok']
    assert not audit([a,b,entry(2,'start',4),d])['ok']

def report(root,active):
    from timeline import OUT, dump
    raw=(OUT/'cycles.lock').read_bytes()
    rows=list(map(json.loads,raw.splitlines()))
    record=audit(rows,active)
    record.update(log_prefix_bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        failures=[rows[i]['args']for i in record['failed']],first=rows[0]['time'],last=rows[-1]['time'])
    print(record['ok'], record['total'],len(record['failed']),record['active'],record['errors'],round(record['busy_seconds'],3))
    dump(root/'serial.json',record)
    assert record['ok']

if __name__=='__main__':
    from timeline import OUT
    check_synthetic()
    target=(OUT/sys.argv[1]/sys.argv[2]) if len(sys.argv)==3 else OUT/'logs'
    report(target,len(sys.argv)==1)
