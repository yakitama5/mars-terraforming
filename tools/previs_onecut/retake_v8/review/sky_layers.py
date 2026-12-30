"""表示用の原画と復号画で、昼の雲と夜の月縁を同じ座標から検査する。"""
import cv2
import numpy as np


def cloud_flow(root):
    # 2.4秒の両端で同じ座標を切ると別の雲になる。最初の矩形で選んだ
    # 特徴点を隣接コマ間で往復させ、最後まで追えた点の投影位置を比べる。
    boxes = dict(high=(370,284,286,96),middle=(294,390,295,88),low=(38,500,378,73))
    points,regions = [],[]
    for g in range(610,683):
        gray = cv2.imread(str(root/f'{g:04}.png'),cv2.IMREAD_GRAYSCALE)
        assert gray.shape==(720,1280)
        if g==610:
            soft = cv2.GaussianBlur(gray,(5,5),.8)
            for name,(x,y,w,h) in boxes.items():
                mask = np.zeros_like(gray)
                mask[y:y+h,x:x+w] = 255
                chosen = cv2.goodFeaturesToTrack(soft,90,.012,7,mask=mask,blockSize=5)
                assert chosen is not None,name
                points.append(chosen.reshape(-1,2))
                regions.extend([name]*len(chosen))
            tags = np.asarray(regions)
            track = np.vstack(points)[None,:,:]
        else:
            settings = dict(winSize=(25,25),maxLevel=3,
                            criteria=(cv2.TERM_CRITERIA_COUNT|cv2.TERM_CRITERIA_EPS,24,.015))
            a = np.ascontiguousarray(track[-1])
            b,status,err = cv2.calcOpticalFlowPyrLK(prev,gray,a,None,**settings)
            back,found,_ = cv2.calcOpticalFlowPyrLK(gray,prev,b,None,**settings)
            good = (status[:,0]>0)&(found[:,0]>0)&(err[:,0]<12)&(np.linalg.norm(a-back,axis=1)<.65)
            tags = tags[good]
            track = np.concatenate((track[:,good],b[good][None,:,:]))
        prev = gray
    result = {}
    for key,box in boxes.items():
        path = track[:,tags==key].astype('d')
        assert path.shape[1]>=12,key
        delta = np.median(path[-1]-path[0],axis=0)
        speed = np.linalg.norm(np.median(np.diff(path,axis=0),axis=1),axis=1)
        result[key] = dict(xywh=box,points=path.shape[1],dx_dy=delta.round(2).tolist(),
                           peak_speed_change=round(float(np.max(abs(np.diff(speed)))),3))
    return result


def cloud_tint(prior,current):
    # 雲の縁と奥の低い雲が重なる場所を固定し、復号後の表示色を測る。
    # 同じ場所の上位20%を各版で別々に選ぶ。V7 側にあるのは元の空と低い雲。
    boxes = [(610,307,397,137,79),(610,27,485,233,93),(610,763,338,103,52),
             (682,542,373,109,60),(682,336,447,177,58),(682,920,315,103,67)]
    result = []
    for g,x,y,w,h in boxes:
        row = dict(G=g,xywh=[x,y,w,h])
        for key,base in [('V7',prior),('V8',current)]:
            bgr = cv2.imread(str(base/f'{g:04}.png'))
            assert bgr.shape==(720,1280,3)
            patch = bgr[y:y+h,x:x+w,::-1].astype('d')
            luma = patch @ np.asarray([.2126,.7152,.0722])
            light = patch[luma>=np.percentile(luma,80)]
            red,green,blue = light.mean(axis=0)
            row[key] = dict(rgb=light.mean(axis=0).round(2).tolist(),
                            blue_minus_red=round(float(blue-red),2),
                            green_minus_rb_mean=round(float(green-(red+blue)/2),2),
                            luma_std=round(float(luma.std()),2))
        result.append(row)
    return result


def moon_rim(folder):
    # 月の上端が画面に入る時に、空の参照が尽きると G1133 に暗い矩形が出る。
    result = {}
    for name in ('plates','decoded'):
        series = []
        for g in range(1125,1137):
            path = folder/name/f'{g:04}.png'
            bgr = cv2.imread(str(path))
            y = bgr[0,900:1080] @ np.array([.0722,.7152,.2126])
            assert y.min()>40.,(g,name)
            series.append([g,float(y.min()),float(y[67:76].min()),float(y[67:76].max())])
        result[name] = series
    return result
