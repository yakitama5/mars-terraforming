"""初稿との比較。共通カラースケールで10 ms刻みのスペクトログラムと相関を保存。"""
from studio import OUT,R,ff,write,np,json
from PIL import Image,ImageDraw

D = OUT/'compare'
def read(p):
    return np.frombuffer(ff('-i',p,'-vn','-ac',1,'-ar',R,'-f','f32le','-'),'<f4')

def rms(y):
    return round(float(10*np.log10(max(1e-12,np.mean(y*y)))),2)

def qc(x,shift):
    rows = {}
    for key,t in [('Q011',62.67),('Q012',66.49),('Q014',73.2),('Q016',75.7),('Q018',80.23)]:
        t += shift if t>=73 else 0
        i = round(t*R)
        rows[key] = dict(t=t,dbfs_30ms=[rms(x[j:j+1440]) for j in range(i-7200,i+7200,1440)],
                         before100=rms(x[i-4800:i]),after100=rms(x[i:i+4800]))
    return rows

def analyze(y):
    # 40 ms窓、25 Hz刻み。70 ms以上続く帯域の変化も追う。
    frames = np.lib.stride_tricks.sliding_window_view(y,1920)[::480]
    p = abs(np.fft.rfft(frames*np.hanning(1920),axis=1)/480)**2
    field = 10*np.log10(p[:,20:260]+1e-12)
    energy = 10*np.log10(p[:,52:160].sum(axis=1)+1e-12)
    env = np.convolve(energy,np.ones(7)/7,'valid')
    # 連続増加する噴流と周期性を分離。約1秒の移動平均を取り除く。
    raw = env-env.mean()
    trend = np.convolve(np.pad(env,50,mode="reflect"),np.ones(101)/101,'valid')
    env -= trend
    env -= env.mean()
    auto = np.correlate(env,env,mode='full')[len(env)-1:]
    auto /= auto[0]
    j = int(np.argmax(auto[25:201]))+25
    wav = y.reshape(-1,480)
    stats = dict(full_envelope_sd_db=float(raw.std()),band='1300-4000 Hz',envelope_sd_db=float(env.std()),lag_ms=j*10,correlation=float(auto[j]),
                 auto_10ms=auto[:201].tolist(),rms_dbfs=rms(wav),tonal_p95_db=float(np.percentile(field.max(axis=1)-np.median(field,axis=1),95)))
    return field,stats

def main():
    img = Image.new('RGB',(1300,620),'#0c1624')
    draw = ImageDraw.Draw(img)
    qcdata = dict(v5=qc(read(OUT.parents[1]/'v5_retake_assets/master/Dear_Mars_720p30_mb_v5_sfx.mp4'),0))
    stats = {}
    for i,(key,path) in enumerate([('before',D/'before'),('after',OUT)]):
        src = path/'preview.m4a'
        x = read(src)
        qcdata[key] = qc(x,484/30)
        field,stats[key] = analyze(x[82*R:88*R])
        ff('-y','-ss',81,'-t',9,'-i',src,'-c:a','pcm_s16le',D/(key+'.wav'))
        a = np.clip((field.T[::-1]+85)/54,0,1)
        rgb = np.stack([a**1.9,a**1.2,np.sin(a*2.6)*.86],axis=-1)
        offset = 44+i*305
        img.paste(Image.fromarray((255*rgb).astype('uint8')).resize((1200,240)),(70,offset))
        draw.text((70,offset-30),key.upper()+'   |   -85 ... -31 dBFS   |   40 ms Hann / 10 ms hop',fill='white')
        for k in range(7):
            draw.text((65+k*200,offset-15),f'{82+k}s',fill='white')
        for k in range(7):
            draw.text((5,offset+k*40-5),f'{6500-k*1000} Hz',fill='white')
    # 版間でジェット原音の成分が残留していないかをモノラルで検査。
    meta = json.loads((D/'before/sfx_manifest.json').read_text())
    jet = next(r for r in meta.values() if r.get('edit',{}).get('source')=='jet' and r['edit']['offset_sec']==31)
    source = D/'before'/(jet['cache_key']+'.wav')
    mono = read(source)[round(6.1*R):round(12.1*R)]
    def bandpass(y):
        spec = np.fft.rfft(y)
        freq = np.fft.rfftfreq(len(y),1/R)
        return np.fft.irfft(np.where((freq>=1300)&(freq<4000),spec,0))
    for key,path in [('before',D/'before'),('after',OUT)]:
        data = read(path/'preview.m4a')[82*R:88*R]
        stats[key]['jet_corr'] = float(np.corrcoef(bandpass(data),bandpass(mono))[0,1])
    img.save(D/'spectrum.png')
    write(D/'correlation.json',stats)
    write(D/'qc.json',qcdata)
    for key,s in stats.items():print(key,{k:v for k,v in s.items() if k!='auto_10ms'})
    for key,data in qcdata.items():
        for q,row in data.items():print(key,q,row['before100'],row['after100'],min(row['dbfs_30ms']))
if __name__=='__main__':
    main()
