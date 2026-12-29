"""等速比較。左から旧版復号、原画、試写復号。末尾の15枚は共通の旧版Scene 2。"""
from screen import h, QA, ROOT, V3, frame, still, FFMPEG, digest, json, save, np, Image, subprocess
from check import crop, font
from PIL import ImageDraw

old = V3/'scene01_720p30_mb_v3.mp4'
next_shot = V3/'scene02_720p30_mb_v3.mp4'
cameras = [json.loads((path/'camera.json').read_text())['rows'] for path in [V3/old.stem,ROOT]]
out = QA/'comparison.mp4'
cell_w = 512
tile = Image.new('RGB',(cell_w*3,480))
draw = ImageDraw.Draw(tile)


def show(image,n,j):
    x0 = j*cell_w
    title = ('v3 720p decoded',f'v4 {h}p PNG',f'v4 {h}p decoded')[j]
    if n>360:
        title = 'v3 S2 reference'
    draw.text((x0+8,6),f'{title}  F{n if n<=360 else n-360:03}',font=font,fill='white')
    tile.paste(image.resize((cell_w,288),Image.Resampling.LANCZOS),(x0,30))
    ref = cameras[int(j>0)][(min(n,360)-1)*2]
    if n<300:
        center = np.array(ref['bounds']).mean(axis=0)
        width = np.clip(np.ptp(np.array(ref['bounds'])[:,0])*1.55,.075,.8)
        label = 'tracking'
    else:
        center = [307/1280,516/720] if j==0 else [451/1280,468/720]
        width = .044
        label = 'fixed'
    x,y = np.rint(center* np.array(image.size)).astype(int)
    dx = round(width*image.width/2)*2
    dy = max(2,round(dx/8)*2)
    zoom = crop(image,x,y,dx,dy)
    tile.paste(zoom.resize((cell_w,128),Image.Resampling.NEAREST),(x0,348))
    draw.text((x0+8,324),f'{label}   x={x}  y={y}  {dx}x{dy}',font=font,fill='#dac9b1')


def video():
    for file,start,count in [(old,196,165),(next_shot,1,15)]:
        cmd=[*FFMPEG,'-i',file,'-vf',f'trim=start_frame={start-1}:end_frame={start-1+count}',
             '-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
            for i in range(count):
                yield Image.frombytes('RGB',(1280,720),proc.stdout.read(1280*720*3))
        assert proc.returncode==0


if __name__=='__main__':
    cmd = [*FFMPEG,'-f','rawvideo','-pix_fmt','rgb24','-s','1536x480','-framerate','30','-i','-',
           '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709',
           '-color_primaries','bt709','-color_trc','iec61966-2-1','-c:v','libx264','-crf','7','-movflags','+faststart',out]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for n,im in enumerate(video(),196):
            tile.paste('black',(0,0,1536,480))
            show(im,n,0)
            if n<=360:
                show(still(n),n,1)
                show(frame(n),n,2)
            else:
                show(im,n,1)
                show(im,n,2)
            proc.stdin.write(tile.tobytes())
    assert proc.returncode==0
    decoded = subprocess.check_output([*FFMPEG,'-i',out,'-fps_mode','passthrough','-f','framemd5','-']).decode()
    hashes = [r.split(',') for r in decoded.splitlines() if not r.startswith('#')]
    assert len(hashes)==180 and all(int(r[2])==k for k,r in enumerate(hashes))
    save('comparison.json',dict(sha256=digest(out),fps=30,first=196,last=360,reference_frames=15,
                               v3=digest(old),next_reference=digest(next_shot),tracking_through=299))
