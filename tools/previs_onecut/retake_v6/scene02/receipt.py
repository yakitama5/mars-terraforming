"""各再撮影の終了後、同じ比較と計測をまとめて再現。Blenderは起動しない。"""
import sys
sys.dont_write_bytecode=True
import board,grip_board,casting_report,wrist_report,stroke_report
import surface_report,lighting_check,pairs,ground_check,impact_report
import evidence


def pull(name):
    here=board.DEST/name
    if name in ('oat12','oat13','oat14','oat15','oat16'):
        ref='oat%02d'%(int(name[3:])-1)
        board.compare(name,'538,539,540,541,542,543,544,545',ref,'support')
        if name in ('oat13','oat14','oat15'):board.compare(name,'451',ref,'ears')
        if name=='oat15':board.compare(name,'451,536,541,544',ref,'blades')
        if name=='oat16':board.compare(name,'391,421,451,498,536,541,544',ref,'meadow')
        board.compare(name,'451','oat09','wide')
        pairs.clips(name,'support',538,545)
        ground_check.run(name)
        impact_report.summary(name)
    if name in ('cast05','cast06','cast07'):
        import transfer_report
        ref='cast%02d'%(int(name[4:])-1)
        board.compare(name,'655,664,672,680,684,685,686,687,688,689,690,691,692,693,694,695',ref,'lead')
        pairs.clips(name,'lead',684,695)
        transfer_report.check(name)
        casting_report.compare(ref,name)
        stroke_report.main(name+'/grip.json')
        wrist_report.compare(ref,name)
        if name=='cast07':
            board.compare(name,'541,600,612,624,639,649,654,655,656,685,687,688','grip07','texture')
            grip_board.main('grip07',name)
            casting_report.compare('grip07',name)
            wrist_report.compare('grip07',name)
    if name in ('grip05','grip06','grip07'):
        ref='grip%02d'%(int(name[4:])-1)
        board.compare(name,'639,655,685,687,688',ref,'nails')
        grip_board.main(ref,name)
        casting_report.compare(ref,name)
        stroke_report.main(name+'/grip.json')
        wrist_report.compare(ref,name)
        if name=='grip07':
            board.compare(name,'541,600,612,624,639,649,685','sun09','unified')
            board.compare(name,'654,655,656',ref,'reach')
    if name=='oat11':
        board.compare(name,'538,539,540,541,542,543,544,545','oat10','grains')
        pairs.clips(name,'grains',538,545)
        ground_check.run(name)
        impact_report.summary(name)
    if name=='grip04':
        board.compare(name,'639,655,685,687,688','grip03','pads')
        grip_board.main('grip03',name)
        casting_report.compare('grip03',name)
        stroke_report.main(name+'/grip.json')
        wrist_report.compare('grip03',name)
    if name=='oat10':
        import panicle_report
        board.compare(name,'538,539,540,541,542,543,544,545','oat09','kernel')
        pairs.clips(name,'kernel',538,545)
        ground_check.run(name)
        impact_report.summary(name)
        panicle_report.run(name)
    if name=='cast03':
        import follow_report
        board.compare(name,'655,685,686,687,688,689,690,691,692','cast02','arc')
        pairs.clips(name,'arc',685,692)
        if all((board.DEST/'grip03'/f'frames/{k:04}.json').exists()for k in range(685,693)):
            board.compare(name,'655,685,686,687,688,689,690,691,692','grip03','throw')
            pairs.clips(name,'throw',685,692)
        casting_report.compare('cast02',name)
        grip_board.main('cast02',name)
        stroke_report.main(name+'/grip.json')
        wrist_report.compare('cast02',name)
        follow_report.report(name)
    if name=='sun06':
        board.compare(name,'541,600,612,624,639,649,685','sun04','reform')
        surface_report.main('sun04',name)
    if name in ('sun07','sun08','sun09'):
        ref='sun%02d'%(int(name[3:])-1)
        board.compare(name,'541,600,612,624,639,649,685',ref,'reform')
        surface_report.main(ref,name)
        from surface_report import np,Image
        import json
        rows={}
        for take in [ref,name]:
            def rgb(f):
                return np.array(Image.open(board.DEST/take/f'frames/{f:04}.png').convert('RGB'),float)
            y=rgb(639)[199:224,177:207]@[.2126,.7152,.0722]
            red,_,blue=rgb(649)[233:253,78:97].transpose(2,0,1)
            rows[take]=dict(median=float(np.median(y)),dark=int((y<10).sum()),
                            sky=int(((blue>100)&(blue>red+50)).sum()))
            elbow=rgb(639)
            axilla=elbow[264:294,170:200]@[.2126,.7152,.0722]
            top=elbow[260:297,259:278]
            limb=top[:,:,2]>top[:,:,0]+30
            edge=np.argmax(limb,axis=0)
            rows[take].update(axilla_y=float(np.median(axilla)),axilla_dark=int((axilla<10).sum()),
                              silhouette=np.where(limb.any(0),260+edge,-1).tolist())
        print('SUTURE',rows)
        (here/'qa/seams.json').write_text(json.dumps(rows,indent=2))
        assert rows[name]['dark']==rows[name]['sky']==0
    if name=='sun06cast':
        board.compare(name,'655,685,686','cast02','reform')
    if name=='grip03':
        board.compare(name,'655,685,686','cast02','wrist')
        grip_board.main('grip02',name)
        grip_board.main('cast02',name)
        casting_report.compare('cast02',name)
        stroke_report.main(name+'/grip.json')
        wrist_report.compare('grip02',name)
        wrist_report.compare('cast02',name)
    if name=='sun04':
        board.compare(name,'541,600,612,624,639,649,685','sun02','reform')
        surface_report.main('sun02',name)
    if name in ('grip02','cast02'):
        prev='sun04' if name=='grip02' else 'grip02'
        frames='600,639,649,685' if name=='grip02' else '655,658,664,685,686,688,690'
        board.compare(name,frames,prev,'grip' if name=='grip02' else 'chase')
        grip_board.main(prev,name)
        casting_report.compare(prev,name)
        stroke_report.main(name+'/grip.json')
        wrist_report.compare(prev,name)
        if name=='cast02':
            board.compare(name,'645,655,658,664,680,685,686,687,688,689,690,691,692','v5','full')
            pairs.clips(name,'full',685,692)
    if name=='oat09':
        board.compare(name,'451,535,536,537,538,539,540,541,542,543,544,545','oat08','bed')
        pairs.clips(name,'bed',535,545)
        ground_check.run(name)
        impact_report.summary(name)
    if name=='sun05':
        board.compare(name,'536,537,538,539,540,541,542,543,544,545','oat09','close')
        pairs.clips(name,'close',536,545)
    lighting_check.report(name)
    evidence.run(name)


if __name__=='__main__':
    for take in sys.argv[1:]:pull(take)
