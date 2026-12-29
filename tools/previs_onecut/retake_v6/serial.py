"""旧版とも同じ撮影機のロックを共有し、v6の履歴を別に保存する。"""
import datetime
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ASSETS = Path(__file__).resolve().parents[1] / "assets"
ROOT = ASSETS / "v6_retake_assets"
LOCK = ROOT / "cycles.lock"
PRIOR = ASSETS / "v5_retake_assets/cycles.lock"


def serial(args):
    ROOT.mkdir(exist_ok=True)
    with PRIOR.open("rb") as machine, LOCK.open('a+') as log:
        fcntl.flock(machine, fcntl.LOCK_EX)
        fcntl.flock(log, fcntl.LOCK_EX)
        start = time.monotonic()
        def record(event, result=None):
            log.write(json.dumps(dict(time=datetime.datetime.now().astimezone().isoformat(),
                pid=os.getpid(), event=event, args=args, seconds=time.monotonic()-start,
                rc=result), ensure_ascii=False)+'\n')
            log.flush()
        env = dict(os.environ, MARS_SERIAL_LOCK=str(LOCK), MARS_LEGACY_LOCK=str(PRIOR),
                   PYTHONDONTWRITEBYTECODE="1")
        record('start')
        try:
            code = subprocess.run(args, env=env, pass_fds=(machine.fileno(),log.fileno())).returncode
        except BaseException:
            record('interrupted')
            raise
        record('end', code)
        return code

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("serial.py <command> ...")
    raise SystemExit(serial(sys.argv[1:]))
