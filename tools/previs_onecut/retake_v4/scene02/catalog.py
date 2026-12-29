"""走行周期とAVIの連番を監査し、出典と照合値を保存する。"""
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import hashlib

def sha(p):
 return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,d):
 Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=1))
data=json.load(open('run.json'))
mats=np.load('run.npz')
P=mats['world'][:,:,:3,3]
skeleton={'names':list(data['nodes']),'loop_translation_max_m':data['loop_max_translation_m']}
for name in ('DEF-pelvis','DEF-head','DEF-scapula.L','DEF-scapula.R','DEF-trunk_01','DEF-trunk_16','DEF-ear_root.L'):
 i=data['nodes'].index(name)
 skeleton[name]=dict(range_xyz_m=np.ptp(P[:,i],axis=0).tolist(),repeat_26_error_m=float(np.linalg.norm(P[:27,i]-P[26:,i],axis=1).max()))
contact={'frame_zero':'GLB t=0, 30fps, 0 through 52, endpoint included','threshold_m':.010,
         'method':'足または肉球のウェイト合計が0.5超、バインド高さ22cm未満の頂点に線形ブレンドスキニング。最低Yが10mm以内を支持候補とした。底面平均はバインド高さ40mm未満。速度は離接地前後を除く支持中の底面平均Z差分の中央値。','feet':{}}
support=np.zeros(52,dtype=int)
for leg,d in data['feet'].items():
 floor=np.array(d['min_y_m'])[:52]
 sole=np.array(d['sole_center_m'])[:52]
 mask=floor<=.01
 support+=mask.astype(int)
 assert (mask[:26]==mask[26:]).all()
 starts=np.flatnonzero(mask&~np.roll(mask,1))
 segments=np.arange(starts[0]+1,starts[0]+12)%52
 speed=-np.diff(sole[segments,2])*30
 v=np.median(speed)
 drift=np.ptp(sole[segments,2]+np.arange(len(segments))*v/30)
 contact['feet'][leg]=dict(onsets=starts.tolist(),support_slots=np.flatnonzero(mask[:26]).tolist(),
                            min_y_m=floor.min(),max_y_m=floor.max(),median_speed_m_s=v,
                            drift_m_at_median_velocity=drift,repeat_y_error_m=abs(floor[:26]-floor[26:]).max())
contact['support_count']=support.tolist()
write('skeleton.json',skeleton)
write('contact.json',contact)
print(contact)
print({k:v.get('repeat_26_error_m') for k,v in skeleton.items() if isinstance(v,dict)})
print(data['loop_max_translation_m'])
group='https://static-content.springer.com/esm/art%3A10.1038%2F422493a/MediaObjects/41586_2003_BF422493a_MOESM'
gh='https://github.com/animalanimator/african-elephant-rig-blender'
glb=next(Path('.').glob('*.glb'))
urls={glb.name:gh+'/releases/download/v3.0/'+glb.name,'release.json':'https://api.github.com/repos/animalanimator/african-elephant-rig-blender/releases/tags/v3.0','animalanimator.html':'https://animalanimator.github.io/african-elephant-rig-blender/','CC-BY-4.0.html':'https://creativecommons.org/licenses/by/4.0/','nature.html':'https://www.nature.com/articles/422493a','study_only/movie1.avi':group+'1_ESM.avi','study_only/movie2.avi':group+'3_ESM.avi','study_only/supplement.doc':group+'5_ESM.doc'}
sources=dict(date='2026-12-23',release=gh+'/releases/tag/v3.0',credit='African Elephant Bull 3D model by AnimalAnimator.com (https://animalanimator.com), licensed under CC BY 4.0',conditions='商用・改変可。作者へのリンク、CC BY 4.0ライセンスへのリンク、素材へのリンクと変更内容の表示を保持。公開時にはマンモスへの転用や調整箇所を明示。',reference='Hutchinson, Famini, Lair & Kram (2003), Nature 422, 493–494, doi:10.1038/422493a',limits='study_only は観察・比較専用。論文資料・動画・抽出画像を本編や配布物に使用しない。実写はアジアゾウ、GLBはアフリカゾウ。動画の収録速度と再生速度の関係、個体速度は未確認。',files={name:dict(url=url,sha256=sha(name),size=Path(name).stat().st_size) for name,url in urls.items()},movies={})
font=ImageFont.truetype('/System/Library/Fonts/SFNSMono.ttf',14)
for n in (1,2):
 stem=Path('study_only')/f'movie{n}'
 rows=[r.split(',') for r in stem.with_suffix('.md5').read_text().splitlines() if not r.startswith('#')]
 verify=[]
 for k,r in enumerate(rows):
  file=stem/f'{k:04}.png'
  rgb=Image.open(file).convert('RGB')
  assert rgb.size==(320,240) and int(r[2])==k and int(r[3])==1
  assert hashlib.md5(rgb.tobytes()).hexdigest()==r[-1].strip()
  verify.append(dict(k=k,time_s=k*16683/500000,sha256=sha(file)))
 write(str(stem)+'.json',verify)
 sources['movies'][str(stem)]=dict(frames=len(rows),fps=500000/16683,interval_s=16683/500000,unique=len(set(r[-1].strip() for r in rows)),width=320,height=240,coverage='1本目は前半から終盤を疾走、2本目はより低速。画面右方向。脚付近にロープが重なる。')
 for start in range(0,len(rows),20):
  sheet=Image.new('RGB',(1280,5*126),'#121820')
  draw=ImageDraw.Draw(sheet)
  for i,k in enumerate(range(start,min(len(rows),start+20))):
   x,y=i%4*320,i//4*126
   draw.text((x+6,y+2),f'M{n} k{k}   {k*16683/500000:.3f} s',font=font,fill='white')
   sheet.paste(Image.open(stem/f'{k:04}.png').crop((0,70,320,176)),(x,y+20))
  sheet.save(str(stem)+f'_contact_{start:03}.png')
write('sources.json',sources)
print(sources['movies'])
