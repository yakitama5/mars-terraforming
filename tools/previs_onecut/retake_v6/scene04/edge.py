"""机側面と陶器の反射。コントラスト増幅画は検品のみで使用。"""
from compare import ROOT,np,Image,json
def edge(before,after):
    board=Image.new('RGB',(1536,1050),(10,10,10))
    data={}
    for i,k in enumerate((before,after)):
        im=Image.open(ROOT/k/'frames/0120.png').convert('RGB')
        face=im.crop((260,641,1028,705))
        cup=im.crop((71,442,263,620))
        board.paste(face.resize((1536,128)),(0,128*i))
        gain=face.point(lambda v:min(255,v*4))
        board.paste(gain.resize((1536,128)),(0,256+128*i))
        board.paste(cup.resize((576,534)),(768*i+96,512))
        # 前面の傾きを各列で相殺。横差分が高度をまたいで相関すれば縦縞。
        xy=np.arange(310,875)
        height=np.round(681-(xy-310)*.025).astype(int)
        field=np.asarray(im,dtype='f')[height[None,:]+np.arange(1,18)[:,None],xy[None,:],0]
        dx=np.diff(field,axis=1)
        corr=float(np.corrcoef(dx[:5].mean(0),dx[-5:].mean(0))[0,1])
        left=np.asarray(im,dtype='f')[524:574,132:185,0].mean(0)
        data[k]=dict(vertical_stripe_correlation=corr,edge_luma=float(field.mean()),
                     cup_largest_step=float(abs(np.diff(left)).max()),cup_step_rms=float(np.std(np.diff(left,2))))
    board.save(ROOT/after/'edge.png')
    (ROOT/after/'edge.json').write_text(json.dumps(data,indent=2))
    print(data)
if __name__=='__main__':edge('walnut01','walnut02')
