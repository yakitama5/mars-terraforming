"""承認本番6と7の2本だけを一時連結。符号化スライスと復号全画素を原映像と照合する。"""
from stream07 import *
from annex06 import units

def slices(path, joint):
    cmd=[*FFMPEG,'-i',path,'-map','0:v','-c:v','copy','-bsf:v','h264_mp4toannexb,filter_units=pass_types=1|5','-f','h264','-']
    digest=hashlib.sha256()
    length=0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as child:
        while block:=child.stdout.read(2**20):
            digest.update(block);joint.update(block)
            length+=len(block)
        assert child.wait()==0
    return dict(source=sha(path),command=list(map(str,cmd)),length=length,sha=digest.hexdigest())

def check_copy(folder):
    assert dims(folder)==(1280,720)
    out=folder/'qa/codec'
    out.mkdir(exist_ok=True)
    clips=[];raw=[]
    for src in (PRIOR,folder):
        mov=read(src/'movie.json')
        clip=src/mov['mp4']
        assert sha(clip)==mov['sha256'] and sha(src/'qa/decoded.json')==mov['decode_sha256']
        clips.append(clip)
        raw.extend(read(src/'qa/decoded.json'))
    assert len(raw)==920
    listing=out/'sources.txt'
    listing.write_text(''.join("file '"+str(path)+"'\n"for path in clips))
    output=out/'compatibility.mp4'
    command=[*FFMPEG,'-f','concat','-safe','0','-i',listing,'-map','0:v','-c:v','copy','-movflags','+faststart',output]
    subprocess.run(command,check=True)
    descriptors=[units(p)for p in [*clips,output]]
    assert len({(r['sps'],r['pps'])for r in descriptors})==1
    joint=hashlib.sha256()
    elementary=[slices(p,joint)for p in clips]
    elementary.append(slices(output,hashlib.sha256()))
    assert joint.hexdigest()==elementary[-1]['sha']
    rows=inspect_stream(output,out,'compatibility',[1280,720],920)
    rgb=[*FFMPEG,'-i',output,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    with subprocess.Popen(rgb,stdout=subprocess.PIPE)as player:
        for i,(item,original) in enumerate(zip(rows,raw,strict=True)):
            block=player.stdout.read(1280*720*3)
            assert len(block)==1280*720*3
            assert item['md5']==original['md5']and item['key']==original['key']and item['kind']==original['kind']
            assert hashlib.sha256(block).hexdigest()==original['rgb_sha256']
            item.update(scene=6 if i<360 else 7,f=original['frame'],G=2316+i,global_time_s=(2315+i)/30,
                        rgb_sha256=original['rgb_sha256'],png_original=original['source'])
        assert not player.stdout.read(1)and player.wait()==0
    assert rows[359]['G']==2675 and rows[360]['f']==1 and rows[-1]['G']==3235
    timed(output,out,'compatibility')
    dump(out/'copy.json',dict(command=list(map(str,command)),rgb=list(map(str,rgb)),inputs=signature(*clips),
         sha=sha(output),headers=descriptors,slices=elementary,joint=joint.hexdigest(),rows=rows,
         read_rate=read(out/'compatibility_timed.json'),software=signature(SRC6/'annex06.py'),ffmpeg=sha(Path(movie.FF))))
    print('VERIFIED copy',len(rows),sha(output),descriptors[0]['sps'],descriptors[0]['pps'],flush=True)
if __name__=='__main__':check_copy(CACHE/sys.argv[1])
