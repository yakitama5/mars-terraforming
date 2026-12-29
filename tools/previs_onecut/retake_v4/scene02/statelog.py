"""評価グラフをカリング・植生更新・露光ごとに照合し、値が違う項目の名前を保存。"""
from illumination import *

def compare():
    reports={}
    for index,f in enumerate((341,694)):
        outputs={}
        for label in ['frame','tufts','cull0','cull-0.25','cull0.25']:
            seq=[BASE/'graph_341,694'/f'{index}_{label}.json',BASE/'graph_694,341'/f'{1-index}_{label}.json']
            first,second=map(read,seq)
            groups={}
            for k in first:
                changed=[name for name in sorted(set(first[k])|set(second[k]))if first[k].get(name)!=second[k].get(name)]
                groups[k]=dict(count=len(first[k]),diff=len(changed),names=changed)
            outputs[label]=dict(sha256=list(map(digest,seq)),fields=groups)
            print(f,label,{k:g['diff']for k,g in groups.items()if g['diff']})
        reports[f]=outputs
    save(BASE/'graph.json',reports)

if __name__=='__main__':compare()
