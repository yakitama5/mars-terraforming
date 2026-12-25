"""EEVEE の一時的な色かぶりを原画列、復号後の試写の両方で検出。"""
import argparse
import json
from pathlib import Path
import subprocess


def audit(folder,i,video=False):
    ffmpeg=(folder.parent/"scene01/ffmpeg.path").read_text().strip()
    source=["-i",str(folder/f"scene04_480p12_iter_{i}.mp4")] if video else [
        "-framerate","12","-start_number","1","-i",str(folder/f"preview_{i}/frame_%04d.png")]
    width,height=192,108
    size=width*height
    data=subprocess.check_output([ffmpeg,"-loglevel","error",*source,"-vf",
                                  f"scale={width}:{height}:out_color_matrix=bt709,format=yuv444p","-f","rawvideo","-"])
    assert len(data)==size*3*216
    rows=[]
    for n in range(216):
        row={"frame":n*2+1}
        for j,k in enumerate(("Y","U","V")):
            start=(n*3+j)*size
            plane=data[start:start+size]
            region=plane[size//2:]
            row[k+"_bottom_mean"]=round(sum(region)/len(region),4)
            if k=="V":
                row["red_165"]=sum(x>=165 for x in region)
            if n:
                prev=data[start-3*size:start-2*size]
                row[k+"_delta"]=round(sum(abs(x-y) for x,y in zip(plane,prev))/size,4)
            if 0<n<215:
                following=data[start+3*size:start+4*size]
                # 前後両方より同方向に突出した画素の面積を測る。
                row[k+"_flash"]=sum(abs(x-y)>13 and abs(x-z)>13 and (x-y)*(x-z)>0 for x,y,z in zip(plane,prev,following))
        rows.append(row)
    flags=[]
    isolated_flags=[]
    for a,b,c in zip(rows,rows[1:],rows[2:]):
        isolated=b["red_165"]-max(a["red_165"],c["red_165"])
        if isolated>40 or max(b["V_flash"],b["U_flash"])>size*.03 or max(b["U_delta"],b["V_delta"])>3.5:
            flags.append(b["frame"])
        if isolated>40 or max(b["V_flash"],b["U_flash"])>size*.03 or b["Y_flash"]>size*.06:
            isolated_flags.append(b["frame"])
    return dict(flags=flags,isolated_flags=isolated_flags,frames=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("iteration",type=int)
    args=parser.parse_args()
    i=args.iteration
    test=dict(png=audit(args.folder,i),decoded=audit(args.folder,i,True),
              note="192×108 BT.709 YUV444、下半面のV≧165数が両隣より40超突出、U/Vの全画面平均絶対差3.5超、または両隣から13超突出する色差画素3%超を候補とする。isolated_flagsでは隣接差のみの変化を除き、輝度が両隣から13超突出する画素6%超も対象。")
    (args.folder/f"color_{i}.json").write_text(json.dumps(test,ensure_ascii=False,indent=2))
    for kind in ("png","decoded"):
        rows=test[kind]['frames']
        print(kind,test[kind]["flags"],[(r["frame"],r["red_165"],r["V_flash"]) for r in rows if 109<=r["frame"]<=113 or 123<=r["frame"]<=127])
