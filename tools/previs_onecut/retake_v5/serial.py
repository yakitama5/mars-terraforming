"""v5の全シーンを一つのMetalキューで実行。子終了までロックを継承。"""
import datetime
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VAULT = ROOT / "assets/v5_retake_assets"
LOCK = VAULT / "cycles.lock"


def serial(args):
    VAULT.mkdir(exist_ok=True)
    with LOCK.open("a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        def log(event, code=None):
            handle.write(json.dumps(dict(timestamp=datetime.datetime.now().astimezone().isoformat(),
                                         pid=os.getpid(), operation=event, args=args, code=code),
                                    ensure_ascii=False) + "\n")
            handle.flush()
        log("start")
        env = dict(os.environ, MARS_SERIAL_LOCK=str(LOCK), PYTHONDONTWRITEBYTECODE="1")
        try:
            code = subprocess.run(args, env=env, pass_fds=(handle.fileno(),)).returncode
        except BaseException:
            log("interrupted")
            raise
        log("end", code)
        return code


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("serial.py <command> ...")
    sys.exit(serial(sys.argv[1:]))
