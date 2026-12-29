"""顎を支えるのは示指。母指先は首に突っ張らず、掌に向けて曲げる。"""
from thought64 import gesture


def position():
    # 解放時刻は示指の支点から顔が離れた時刻とそろえる。
    old=gesture.POSE['Thumb']
    assert old==((-12,-9,27),10,4,134,154)
    gesture.POSE['Thumb']=((-12,-8,-19),12,4,134,154)
