"""公開原典のローカルコピーを照合して、実写コマと走行関節を再生成する。"""
from donor import *
import subprocess,sys

def run(script):
    subprocess.run([sys.executable,'-B',HERE/script],check=True,cwd=REF)


if __name__=='__main__':
    meta=json.loads((REF/'sources.json').read_text())
    for name,record in meta['files'].items():
        p=REF/name
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=record['sha256']:
            raise RuntimeError(f"{p} を原典と照合できない {record['url']}")
    run('measure.py')
    binary=(HOME/'assets/v2_gallery_models/_pipeline_runs/scene01/ffmpeg.path').read_text().strip()
    for j in (1,2):
        base=REF/'study_only'/f'movie{j}'
        base.mkdir(exist_ok=True)
        args=[binary,'-hide_banner','-loglevel','error','-nostdin','-y','-xerror','-i',base.with_suffix('.avi'),
              '-an','-pix_fmt','rgb24','-fps_mode','passthrough']
        subprocess.run(args+['-start_number','0',base/'%04d.png'],check=True)
        subprocess.run(args+['-f','framemd5',base.with_suffix('.md5')],check=True)
    run('catalog.py')
    run('study.py')
    run('profile_source.py')
