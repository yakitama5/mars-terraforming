"""航海士が頼りにする一つの星。撮影と現像は同じ天球上の単位ベクトルを使う。"""
from math import asin, hypot

RAY=(.49,-.863,.324)
REFERENCE=tuple(component/hypot(*RAY) for component in RAY)
ELEVATION=asin(REFERENCE[2])
