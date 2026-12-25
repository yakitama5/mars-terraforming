"""静止画ゲートで投影と速度を検査する。描画は起動しない。"""
from pathlib import Path
import sys
import bpy

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import flight
import look
import metrics
import hashlib

sc = bpy.context.scene
sc.render.fps = 30
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = .5
flight.build(sc)
metrics.flight_metrics(sc, Path(sys.argv[-1]), flight.SKY, hashlib.sha256(look.SKY.read_bytes()).hexdigest())
