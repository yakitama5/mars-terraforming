"""実環境、デバイス、レンダーバージョンの確認。"""
import bpy, os, sys
from pathlib import Path
assert os.environ.get('MARS_SERIAL_LOCK') == str(Path(__file__).resolve().parents[1] / 'assets/v6_retake_assets/cycles.lock')
assert bpy.app.version_string=='5.3.1'
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='METAL'
p.refresh_devices()
for d in p.devices:
    print(d.name, d.type, flush=True)
assert any(d.type=='METAL' and 'M5 Pro' in d.name for d in p.devices)
