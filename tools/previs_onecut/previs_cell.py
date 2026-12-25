"""Colab でこのセルを実行。パック本体と公式アーカイブはマウントした Drive から取得。"""
from pathlib import Path
import hashlib
import subprocess
import sys

if not Path("/content/drive/MyDrive").is_dir():
    from google.colab import drive
    drive.mount("/content/drive")
source = Path("/content/drive/MyDrive/21.App/Dear Mars/RenderWork/__SCENE__/previs_colab.py")
script = Path("/content/previs_colab.py")
code = source.read_bytes()
if hashlib.sha256(code).hexdigest() != "__SCRIPT_SHA__":
    raise ValueError("実行コードのSHAが異なります")
script.write_bytes(code)
subprocess.run([sys.executable, str(script)], check=True)
