from pathlib import Path
import sys,subprocess,json
d=Path(__file__).resolve().parent/'assets/v2_gallery_models/_pipeline_runs/scene07'
it=sys.argv[-1]
ff=(d.parent/'scene01/ffmpeg.path').read_text().strip()
def run(*args):
 subprocess.run([ff,'-hide_banner','-loglevel','error','-y',*args],check=True,cwd=d)
video=f'scene07_480p12_iter_{it}.mp4'
run('-i',video,'-vf','scale=214:120,tile=8x17','-frames:v','1',f'all_{it}.png')
run('-i',video,'-vf',"select='between(n,64,83)',scale=342:192,tile=4x5",'-frames:v','1',f'flyby_{it}.png')
run('-i',video,'-vf',"select='between(n,116,131)',scale=342:192,tile=4x4",'-frames:v','1',f'fade_{it}.png')
q=d/f'originals_{it}'
for f in range(41,87,2):
 orig=d/f'preview_{it}'/f'frame_{(f+1)//2:04d}.png'
 (q/f'original_{f:04d}.png').write_bytes(orig.read_bytes())
run('-start_number','41','-i',q/'original_%04d.png','-vf','scale=342:192,tile=4x7','-frames:v','1',f'pivot_{it}.png')
run('-start_number','1','-i',d/f'preview_{it}'/'frame_%04d.png','-vf',"select='between(n,25,44)',crop=460:360:200:60,scale=345:270,tile=4x5",'-frames:v','1',f'window_{it}.png')

run('-start_number','67','-i',q/'original_%04d.png','-vf','scale=342:192,tile=4x5','-frames:v','1',f'lights_{it}.png')
