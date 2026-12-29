"""指先は示指と同じ向きに伸ばさず、母指の末節を曲げ、爪側を少し見せる。"""
from thought64 import gesture

def position():
    assert gesture.POSE['Thumb']==((-12,-9,27),10,4,134,154)
    gesture.POSE['Thumb']=((-8,-7,-45),1,-12,134,154)
