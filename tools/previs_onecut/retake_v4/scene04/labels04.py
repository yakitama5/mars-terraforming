"""探索時の旧診断キャッシュがない時も、同じ支給人物から頂点ラベルだけ生成できるようにする。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pose04 import *

if __name__=='__main__':
    labels=Areas(bpy.context.scene).labels
    path=CACHE/'hand01/topology.npz'
    if path.exists():
        assert np.array_equal(labels,np.load(path)['labels'])
    else:
        path.parent.mkdir(exist_ok=True)
        np.savez_compressed(path,labels=labels)
    print('LABELS',len(labels),sha(path))
