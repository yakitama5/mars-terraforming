"""正方形の標高データを同心状につなぐ。境界の五角形も含めて一枚の月面。"""
import numpy as np

from clock9 import check


def indexed(surface):
    n = surface.shape[1] - 1
    check(n % 4 == 0 and surface.shape[2:] == (n+1,3), "月球の格子")
    m = n//4
    p = n-m
    sections = []
    indices = []
    counts = []
    count = 0
    prev = None

    def add(faces):
        check(np.all(faces>=0) and np.all(faces<count), "格子点の参照")
        indices.append(faces.ravel())
        counts.append(np.full(len(faces),faces.shape[1],dtype="i"))

    for level, coords in enumerate(surface):
        keep = np.ones((n+1,n+1),bool)
        if level:
            keep[m:p+1,m:p+1] = False
        ids = np.full(keep.shape,-1,dtype="i")
        ids[keep] = np.arange(count,count+keep.sum(),dtype="i")
        vertices = coords[keep]
        sections.append(vertices)
        count += len(vertices)
        use = np.ones((n,n),bool)
        if level:
            ids[m:p+1:2*m,m:p+1] = prev[::n,::2]
            ids[m:p+1,m:p+1:2*m] = prev[::2,::n]
            use[m:p,m:p] = False
            # 内輪の奇数番の頂点を同じ辺の両側で共有。段差や光漏れを防ぐ。
            edges = [(m-1,slice(m,p),2,prev[0,1::2]),
                     (p,slice(m,p),0,prev[-1,1::2]),
                     (slice(m,p),m-1,1,prev[1::2,0]),
                     (slice(m,p),p,3,prev[1::2,-1])]
            for row,col,edge,mid in edges:
                use[row,col] = False
                corners = [ids[:-1,:-1][row,col],ids[:-1,1:][row,col],
                           ids[1:,1:][row,col],ids[1:,:-1][row,col]]
                corners.insert(edge+1,mid)
                add(np.column_stack(corners))
        add(np.stack((ids[:-1,:-1][use], ids[:-1,1:][use],ids[1:,1:][use],ids[1:,:-1][use]),-1))
        prev = ids
    sizes = np.concatenate(counts)
    order = np.concatenate(indices)
    check(2*count-(len(order)+4*n)+2*len(sizes)==2, "月球に余分な境界")
    starts = np.cumsum(sizes,dtype='i')-sizes
    return np.vstack(sections),order,starts
