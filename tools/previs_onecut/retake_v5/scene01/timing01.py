"""両方の画で露光する火星の接点。B以降の結合でも検査専用のF0は含めない。"""
START=344
END=12
CUT=360
TAKES={1:'out03',2:'in01'}


def bridge(s,f):
    return (s==1 and START<=f<=CUT) or (s==2 and 1<=f<=END)
