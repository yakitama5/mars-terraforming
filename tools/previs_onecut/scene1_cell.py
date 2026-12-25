"""Colab セル。Drive 未接続時は標準認証を使う。"""
from pathlib import Path
import subprocess
import sys

if not Path("/content/drive/MyDrive").is_dir():
    from google.colab import drive
    drive.mount("/content/drive")
source = Path("/content/drive/MyDrive/21.App/Dear Mars/RenderWork/scene01/scene1_colab.py")
script = Path("/content/scene1_colab.py")
script.write_bytes(source.read_bytes())
subprocess.run([sys.executable, str(script)], check=True)
