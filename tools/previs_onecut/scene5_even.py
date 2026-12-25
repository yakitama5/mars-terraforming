"""奇数原画を試写採用コマと同期し、24fpsの遮蔽区間と白煙を検査する。"""
from pathlib import Path
import sys,shutil
D=Path(__file__).resolve().parent/'assets/v2_gallery_models/_pipeline_runs/scene05'
i=sys.argv[-1]
p=D/f'originals_{i}'
for f in [*range(161,178,2),*range(269,280,2)]:
    shutil.copy2(D/f'preview_{i}/frame_{(f+1)//2:04d}.png',p/f'original_{f:04d}.png')
