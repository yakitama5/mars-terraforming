"""圧縮・復元用の共通指定。Python 標準ライブラリと ffmpeg / ffprobe を使用。"""
import json
import subprocess

FF = ["ffmpeg","-hide_banner","-nostdin","-v","error","-xerror"]
TAGS = ["-color_range","tv","-colorspace","bt709","-color_primaries","bt709","-color_trc","iec61966-2-1"]
SCALE = ["-movie_timescale","48000","-video_track_timescale","15360"]
RGB = ("scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
       "setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709,setsar=1")


def probe(path, *args):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-of","json",*args,str(path)]))
