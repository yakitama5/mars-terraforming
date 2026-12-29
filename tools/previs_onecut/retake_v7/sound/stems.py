"""再編集用に、ダッキング済みの効果音と通信を別々に書き出して原音と照合する。"""
import numpy as np

from mix import decode, save, cli, WORK, R, TAKE
from clock7 import N, sample
import json


def validate():
    card=json.loads((WORK/'mix.json').read_text())
    dry=json.loads((WORK/'radio.json').read_text())
    master=decode(WORK/'master.wav')
    bed=decode(WORK/'effects.wav').copy()
    voice=decode(WORK/'dispatch.wav',1)[:,0]
    reference=cli.digest(WORK/'master.wav')
    assert reference==card['master_sha'] and cli.digest(WORK/'charon.wav')==TAKE['sha256']
    assert master.shape==bed.shape==(sample(N+1),2)
    # 音の置き直しを独立に検算。制御点は左右同一、時刻の単位はPCM標本。
    anchors=[[64,0],[64.74,0],[64.95,-2.8],[67.51,-2.8],[67.77,-4.8],[68.24,-5.8],
             [68.4,-5.8],[68.68,-5],[68.85,-3.7],[69.19,0],[71,0]]
    sec,decibels=zip(*anchors)
    a,b=round(R*sec[0]),round(R*sec[-1])
    gain=np.interp(np.arange(a,b)/R,sec,decibels)
    bed[a:b]*=10**(gain[:,None]/20.)
    save('background.wav',bed)
    effect=decode(WORK/'background.wav').copy()
    gate,till=dry['gate']
    assert len(voice)==till-gate
    effect[gate:till]+=voice[:,None]
    assert np.array_equal(effect,master)
    result=dict(voice_sample=gate,end_sample=till,gain_seconds_db=anchors,
                effect_sha=cli.digest(WORK/'background.wav'),tx_sha=cli.digest(WORK/'dispatch.wav'),
                master_sha=reference,pcm_equal=True,samples=len(effect),rate=R,channels=2)
    (WORK/'stems.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PCM 一致',master.shape,gate,till)


if __name__=='__main__':
    validate()
