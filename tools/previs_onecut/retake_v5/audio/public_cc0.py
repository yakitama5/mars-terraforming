"""API鍵がない場合のみ、Freesoundの公開検索と詳細の両方でCC0を確認。"""
import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '.agents/skills/sfx-pipeline/scripts'))
import sfx_cli as cli

CACHE = HERE / 'sfx_cache'
MANIFEST = CACHE / 'sfx_manifest.json'


def read(url):
    return subprocess.check_output(['curl', '-fsS', '--max-time', '240', '--retry', '2', url])


def search(query):
    url = 'https://freesound.org/search/?' + urlencode(dict(q=query, f='license:"Creative Commons 0"'))
    page = read(url).decode()
    rows = {}
    for item in page.split('data-sound-id="')[1:]:
        if 'title="License: Creative Commons 0"' not in item:
            continue
        sound_id = int(item.split('"', 1)[0])
        meta = dict(re.findall(r'data-([a-z]+)="([^"]*)"', item.split('tabindex=', 1)[0]))
        author = meta['username']
        if not re.fullmatch(r'[\w.-]+', author):
            continue
        rows[sound_id] = dict(search_url=url, author=author, sound_id=sound_id,
                              url=f'https://freesound.org/people/{author}/sounds/{sound_id}/',
                              title=html.unescape(meta['title']), seconds=float(meta['duration']))
    return rows


def fetch(row, target):
    sound_id = row['sound_id']
    page = read(row['url']).decode()
    if page.split('data-sound-id="')[1].split('"')[0] != str(sound_id):
        raise ValueError('ID 不一致')
    license_url = re.search(r'title="Go to the full license text" href="([^"]+)"[^>]*>Creative Commons 0</a>', page)
    if not license_url or not cli.cc0(license_url[1]):
        raise ValueError('CC0 詳細未確認')
    preview = re.search(fr'data-static-file-url="(https://cdn\.freesound\.org/previews/\d+/{sound_id}_\d+-hq\.mp3)"', page)
    if not preview:
        raise ValueError('HQ URL 不明')
    row.update(preview_url=preview[1], license_url=license_url[1])
    target.write_bytes(read(preview[1]))
    return row['url'], license_url[1], True, False


def register(cue, row):
    rows = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    args = argparse.Namespace(command='freesound-fetch', sound_id=row['sound_id'], cue_id=cue, force=False)
    # 検索・本体取得だけ公開ページに置き換え、変換・キー・台帳保存は公式手順を共有。
    original = cli.produce
    try:
        def produce(args, target):
            result = fetch(row, target)
            print(cue, row, flush=True)
            return result
        cli.produce = produce
        cli.acquire(args, MANIFEST, rows)
    finally:
        cli.produce = original
    if 'preview_url' in row:
        rows[cue]['public_metadata'] = row
        temp = MANIFEST.with_suffix('.tmp')
        temp.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + '\n')
        temp.replace(MANIFEST)
