"""完成版を実時間で同時復号した結果を無音版と試聴AACに照合する。"""
import subprocess
import hashlib
import time
import sys

from timeline import SOUND, OUT, sha, read, dump
from av_grid import av_grid
from gates import book


def check(c, d, mode):
    tests = OUT / 'master_tests'
    audio = OUT / 'rescore/preview.m4a'
    mux = read(book('D', d)/'mux.json')
    video = book('C', c)/'show/frames.json'
    assert sha(SOUND)==mux['sha256'] and sha(audio)==mux['aac']
    log = tests / 'timed_av.framehash'
    elapsed = tests / 'timed_av.elapsed'
    cmd = ['ffmpeg', '-nostdin', '-hide_banner', '-v', 'error', '-xerror']
    if mode == 'run':
        with log.open('xb') as target:
            start = time.monotonic()
            subprocess.run([*cmd, '-re','-i', SOUND, '-map','0:v:0','-map','0:a:0',
                            '-c:v','rawvideo','-c:a','pcm_f32le','-fps_mode:v','passthrough',
                            '-f','framehash','-'], stdout=target, check=True)
            elapsed.write_text(str(time.monotonic()-start))
    else:
        assert mode=='check'
    lines = log.read_text().splitlines()
    for entry in ('#hash: SHA256','#tb 0: 1/30','#dimensions 0: 1280x720',
                  '#tb 1: 1/48000','#codec_id 1: pcm_f32le','#channel_layout_name 1: stereo'):
        assert lines.count(entry)==1,entry
    pcm = subprocess.check_output([*cmd,'-i',audio,'-map','0:a:0','-c:a','pcm_f32le','-f','f32le','-'])
    assert hashlib.sha256(pcm).hexdigest()==mux['decoded_pcm']
    n, samples, packets = av_grid(lines, (f['yuv'] for f in read(video)), pcm)
    assert n==mux['frames'] and samples==mux['samples']
    report=dict(seconds=float(elapsed.read_text()),frames=n, samples=samples, audio_packets=packets,
                source=mux['sha256'], film_log=sha(video), pcm=mux['decoded_pcm'], output=sha(log))
    dump(tests/'timed_av.json', report)
    print(n,samples,packets,report['seconds'])


if __name__=='__main__':
    check(*sys.argv[1:])
