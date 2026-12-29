"""連続する比較原画をフレーム番号を保ったまま等速/半速で検査する。"""
from pathlib import Path
import subprocess
import json
import sys

from board import DEST


def clips(take,tag,first,last):
    root=DEST/take/'qa'
    start,end=int(first),int(last)
    sources=[root/f'{tag}-{n:04}.png' for n in range(start,end+1)]
    assert all(p.exists() for p in sources)
    file=root/f'{tag}-{start:04}-{end:04}.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-framerate','30','-start_number',str(start),
                    '-i',str(root/(tag+'-%04d.png')),'-frames:v',str(len(sources)),'-an','-vcodec','libx264',
                    '-pix_fmt','yuv420p','-movflags','+faststart','-crf','13',str(file)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_frames',
          '-show_entries','frame=pts_time:stream=avg_frame_rate,nb_frames,width,height','-of','json',str(file)]))
    r=probe['streams'][0]
    assert r['avg_frame_rate']=='30/1' and int(r['nb_frames'])==len(sources)
    assert len(probe['frames'])==len(sources) and all(abs(float(v['pts_time'])-i/30)<1e-6 for i,v in enumerate(probe['frames']))
    file.with_suffix('.json').write_text(json.dumps(probe,indent=2))


if __name__=='__main__':clips(*sys.argv[1:])
