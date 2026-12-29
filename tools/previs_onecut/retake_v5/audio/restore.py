"""CC0台帳を連番で復元。APIキーがある場合は必ず公式CLIの取得処理を通す。"""
import json
import os
import subprocess
import sys
from public_cc0 import CACHE, HERE, MANIFEST, cli, register, search


def restore():
    for task in (HERE/'sources.txt').read_text().splitlines():
        query, cue, num = task.split(':')
        rows = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
        old = rows.get(cue)
        if old:
            if old['query_or_prompt'] != f'id:{num}':
                raise ValueError(f'既存IDを変更できません {cue}')
            problem = cli.problem(CACHE, old)
            if not problem:
                continue
            if problem != 'missing':
                raise ValueError(f'{cue} {problem}')
        if os.getenv('FREESOUND_API_KEY'):
            subprocess.run([sys.executable, '-B', cli.__file__, 'freesound-fetch',
                            '--cue-id', cue, '--sound-id', num, '--cache-dir', CACHE], check=True)
            if old and old.get('public_metadata'):
                new = json.loads(MANIFEST.read_text())
                if new[cue]['sha256'] != old['sha256']:
                    raise ValueError(f'原音に変更あり {cue}')
                new[cue] = old
                MANIFEST.write_text(json.dumps(new,indent=2,ensure_ascii=False)+'\n')
        else:
            found = search(query)
            if int(num) not in found:
                raise ValueError(f'{task} はCC0検索先頭ページにありません。APIキーで再取得してください')
            register(cue, found[int(num)])
    # 過去の加工候補も再現する。異なる元WAVからの再生成を防ぐ。
    rows = json.loads(MANIFEST.read_text())
    for key, row in rows.items():
        if 'edit' not in row or not cli.problem(CACHE,row):
            continue
        from studio import derive
        e = row['edit']
        result = derive(e['source'], e['offset_sec'], e['rate'], e['samples']/48000,
                        e['hp'], e['lp'], e['trigger'], archive=e)
        if result != key or cli.problem(CACHE,row):
            raise ValueError(f'加工音の再現不一致 {key}')
    subprocess.run([sys.executable, '-B', cli.__file__, 'audit', '--cache-dir', CACHE], check=True)


if __name__ == '__main__':
    restore()
