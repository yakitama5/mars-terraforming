"""Blender で保存した圧縮なしマルチパート32bit scanline EXRの画素を名前で取り出す。"""
import struct
import numpy as np


def layers(path):
    with open(path,'rb') as f:
        def name():
            s=bytearray()
            while True:
                b=f.read(1)
                if b==b'\0':return s.decode()
                if not b:raise EOFError(path)
                s.extend(b)
        magic,version=struct.unpack('<II',f.read(8))
        assert magic==20000630 and version&0x1000
        parts=[]
        while True:
            attr={}
            while k:=name():
                kind=name()
                attr[k]=f.read(struct.unpack('<I',f.read(4))[0])
            if not attr:break
            parts.append(attr)
        out={}
        for attr in parts:
            assert attr['compression']==b'\0'
            x,y,u,v=struct.unpack('<4i',attr['dataWindow'])
            w,h=u-x+1,v-y+1
            data=attr['channels']
            keys=[]
            while data!=b'\0':
                key,data=data.split(b'\0',1)
                fmt,dx,dy=struct.unpack('<i4xii',data[:16])
                assert fmt==2 and dx==dy==1
                keys.append(key.decode())
                data=data[16:]
            stride=len(keys)*w*4+12
            offsets=np.frombuffer(f.read(h*8),'<u8')
            assert (np.diff(offsets)==stride).all()
            dt=np.dtype([('part','<i4'),('line','<i4'),('size','<i4'),('pixels','<f4',(len(keys),w))])
            arr=np.memmap(path,dt,mode='r',offset=int(offsets[0]),shape=(h,))
            assert (arr['line']==np.arange(y,v+1)).all()
            out.update({k:arr['pixels'][:,i,:] for i,k in enumerate(keys)})

        return out

if __name__=='__main__':
    import sys
    for k,a in layers(sys.argv[1]).items():print(k,a.shape,a.mean())
