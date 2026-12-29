"""検査済みの動画、原画、復号とカメラ境界標本を結び付ける。審査判定は含めない。"""
import json
import hashlib
import sys
from pathlib import Path
from PIL import Image

from capture import ROOT
from movie import digest,save


def load(path):
    return json.loads(path.read_text())


def package(folder, scene, following, offset, transition):
    report = load(folder/'movie.json')
    settings = load(folder/'settings.json')
    transfer = load(folder/'qa/transfer.json')
    decoded = load(folder/'qa/decoded.json')
    capture = load(folder/'qa/capture.json')
    end = report['count']
    source = folder/f'frames/{end:04}.png'
    last = folder/f'decoded/{end-1:04}.png'
    movie = folder/report['mp4']
    assert report['fps']==30 and report['unique']==end==len(decoded)
    assert digest(movie)==report['sha256']
    assert digest(source)==report['end_sha256']==capture['frames'][-1]['sha256']
    assert digest(folder/'qa/capture.json')==report['capture_sha256']
    assert digest(folder/'qa/decoded.json')==report['decode_sha256']
    assert capture['camera']==digest(folder/'camera.json')
    assert capture['settings']==digest(folder/'settings.json')
    assert capture['log']==digest(folder/'cycles.log')
    assert transfer['source_sha256']==settings['source']
    assert transfer['trajectory']==settings['scripts']
    rgb = Image.open(last).convert('RGB')
    assert hashlib.sha256(rgb.tobytes()).hexdigest()==decoded[-1]['rgb_sha256']
    terminal = transfer['terminal']
    assert terminal['frame']==end and terminal['relative_frame']==0
    assert terminal['fps']==30 and terminal['shutter_position']=='CENTER' and terminal['shutter_frames']==.5
    assert {end-1,end-.25,end,end+.25} <= {row['frame'] for row in transfer['samples']}
    assert abs(terminal['global_time_s']-(offset+end-1)/30)<1e-8
    for field in ('sensor_mm','lens_mm','fov_x_rad','fov_y_rad','focus_m','fstop','exposure_ev'):
        assert terminal[field] is not None
    # 欠落した時刻やハッシュ違いを持ち越さず、審査済みの同時刻だけを読み出せるようにする。
    state = dict(edition='retake_v4',scene=scene,next_scene=following,take=folder.name,
                 transition=transition,count=end,global_last_index=offset+end-1,global_start_index=offset,
                 fps=30,shutter_frames=.5,shutter_position='CENTER',size=report['size'],
                 mp4=movie.name,mp4_sha256=report['sha256'],end_png_sha256=report['end_sha256'],
                 decoded_end_sha256=digest(last),decoded_end_rgb_sha256=decoded[-1]['rgb_sha256'],
                 camera_sha256=capture['camera'],capture_sha256=report['capture_sha256'],
                 settings_sha256=capture['settings'],decode_sha256=report['decode_sha256'],
                 trace_source_sha256=digest(folder/'qa/transfer.json'),**transfer)
    if (folder/'end_state.json').exists():
        for k,v in load(folder/'end_state.json').items():
            if k not in state:
                state[k] = v
    save(folder/'handoff.json',state)
    print('HANDOFF',digest(folder/'handoff.json'),state['global_last_index'],terminal['fov_x_rad'],terminal['fov_y_rad'])


if __name__=='__main__':
    scene,take,following,offset,transition = sys.argv[1:]
    package(ROOT/scene/take,scene,following,int(offset),transition)
