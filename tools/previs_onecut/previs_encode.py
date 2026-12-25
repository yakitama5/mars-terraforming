"""EEVEEの試写をH.264にしてデコードした全フレームの時刻と重複を検査。"""
from pathlib import Path
import argparse
import json
import os
import subprocess


def encode(folder, iteration, count, fps):
    binary = os.getenv("FFMPEG") or (folder.parent/"scene01/ffmpeg.path").read_text().strip()
    def run(*args):
        subprocess.run([binary,"-hide_banner","-loglevel","error","-y",*args],check=True,cwd=folder)
    directory = folder/f"preview_{iteration}"
    frames = sorted(directory.glob("frame_*.png"))
    if frames != [directory/f"frame_{f:04d}.png" for f in range(1,count+1)]:
        raise ValueError("連番不足または余分なコマがあります")
    video=f"{folder.name}_480p{fps}_iter_{iteration}.mp4"
    run("-framerate",str(fps),"-start_number","1","-i",directory.name+"/frame_%04d.png",
        "-frames:v",str(count),"-vf","scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
        "-c:v","libx264","-crf","14","-movflags","+faststart",video)
    samples=[round(i*(count-1)/15) for i in range(16)]
    select="+".join(f"eq(n,{i})" for i in samples)
    run("-i",video,"-vf",f"select='{select}',scale=426:240,tile=4x4","-frames:v","1",f"motion_sheet_iter_{iteration}.png")
    digest=f"decode_{iteration}.txt"
    run("-i",video,"-f","framemd5",digest)
    data=(folder/digest).read_text()
    rows=[line.split(",") for line in data.splitlines() if not line.startswith("#")]
    assert "854x480" in data and f"1/{fps}" in data and [int(r[2]) for r in rows]==list(range(count))
    hashes=[r[-1].strip() for r in rows]
    # 96×54 の輝度を比較。停止区間と画像全体が急変する区間を原画番号で報告。
    gray=subprocess.check_output([binary,"-loglevel","error","-i",video,"-vf","scale=96:54,format=gray","-f","rawvideo","-"],cwd=folder)
    step=96*54
    assert len(gray)==count*step
    differences=[round(sum(abs(a-b) for a,b in zip(gray[i-step:i],gray[i:i+step]))/step,3)
                 for i in range(step,len(gray),step)]
    audit=dict(luma_delta=differences,large_delta_original_frames=[2*i+3 for i,x in enumerate(differences) if x>20],
               frames=len(rows),fps=fps,duration=len(rows)/fps,unique=len(set(hashes)),
               duplicates=[i+1 for i in range(1,len(rows)) if hashes[i]==hashes[i-1]],
               sheet_original_frames=[2*i+1 for i in samples])
    (folder/f"decode_{iteration}.json").write_text(json.dumps(audit,indent=2))
    print({k:v for k,v in audit.items() if k!="luma_delta"})


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("iteration",type=int)
    parser.add_argument("count",type=int)
    parser.add_argument("--fps",type=int,default=12)
    args=parser.parse_args()
    encode(args.folder.resolve(),args.iteration,args.count,args.fps)
