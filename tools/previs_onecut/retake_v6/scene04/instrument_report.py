"""I05hとI06gのレンダー後検査。前後の設定・カメラ・原画SHAを照合する。"""
from compare import compare
from stability import evaluate
if __name__=='__main__':
    compare('compasscontrol','walnut09','rose:120','rose-')
    compare('walnut08','walnut09','frames:120,230,325')
    compare('walnut09','night07','frames:120,230,325;lamp:120;rose:120;neck:120')
    compare('night06','night07','frames:120,230,325;lamp:120','revision-')
    evaluate('walnut09','motion03')
