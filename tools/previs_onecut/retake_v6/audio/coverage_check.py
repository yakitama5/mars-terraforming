"""汎用SFXマニフェストと実配置の照合(標準ライブラリのみ、ファイルIOなし)。"""
import copy
import json
import math
import re
from collections import Counter
from urllib.parse import urlsplit

CC0 = tuple(s + "://creativecommons.org/publicdomain/zero/1.0/" for s in ("http", "https"))


def need(ok, message):
    """条件を満たさなければValueErrorを送出する。"""
    if not ok:
        raise ValueError(message)


def integer(value, name, minimum=1):
    """boolを除く整数を検証する。整数と同値のfloatは許容しintで返す。"""
    ok = type(value) is int or (type(value) is float and value.is_integer())
    need(ok and value >= minimum, f"{name}は{minimum}以上の整数が必要: {value!r}")
    return int(value)


def text(value, name):
    """空白だけではない文字列を検証する。"""
    need(isinstance(value, str) and value.strip(), f"{name}は空でない文字列が必要")
    return value


def canon(value):
    """JSON値を比較用のハッシュ可能な形へ変換する(1と1.0は同値、Trueは別物)。"""
    if value is None or isinstance(value, (bool, str)):
        return type(value).__name__, value
    if isinstance(value, (int, float)):
        need(isinstance(value, int) or math.isfinite(value), "有限でない数値")
        return "number", value
    if isinstance(value, list):
        return "list", tuple(canon(v) for v in value)
    need(isinstance(value, dict), f"JSON化できない型: {type(value).__name__}")
    need(all(isinstance(k, str) for k in value), "辞書のキーは文字列が必要")
    return "dict", frozenset((k, canon(v)) for k, v in value.items())


def check_event(event, frames):
    """イベントを検証し、(比較キー, フレーム, cue_id)を返す。"""
    need(isinstance(event, dict), "イベントは辞書が必要")
    frame = integer(event.get("frame"), "frame")
    need(frame <= frames, f"frameが範囲外: {frame}")
    cue = text(event.get("cue_id"), "cue_id")
    try:
        return canon(event), frame, cue
    except RecursionError:
        raise ValueError("イベントの入れ子が深すぎるか循環している") from None


def check_source(key, source):
    """素材の出典情報とライセンスを検証し、宣言された使用回数を返す。"""
    text(key, "素材キー")
    need(isinstance(source, dict), f"{key}: 素材は辞書が必要")
    meta = source.get("metadata")
    need(isinstance(meta, dict), f"{key}: metadataは辞書が必要")
    sha = source.get("sha256")
    need(isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha), f"{key}: sha256が不正")
    need(source.get("license") in CC0, f"{key}: licenseがCC0ではない")
    need(meta.get("license_url") in CC0, f"{key}: license_urlがCC0ではない")
    for field in ("author", "title", "url"):
        text(meta.get(field), f"{key}: {field}")
    url = urlsplit(meta["url"])
    need(url.scheme in ("http", "https") and url.hostname, f"{key}: 出典urlが不正")
    integer(meta.get("sound_id"), f"{key}: sound_id")
    return integer(source.get("count"), f"{key}: count")


def coverage(events, usage, sources, frames, fps, hz):
    """予定と実配置の完全一致を検証し、集計を返す。不正はValueError。"""
    need(isinstance(events, list) and isinstance(usage, list), "eventsとusageはリストが必要")
    need(isinstance(sources, dict), "sourcesは辞書が必要")
    frames, fps, hz = integer(frames, "frames"), integer(fps, "fps"), integer(hz, "hz")
    need(hz % fps == 0, "hzはfpsで割り切れる必要がある")
    declared = {key: check_source(key, source) for key, source in sources.items()}
    planned = Counter(check_event(event, frames)[0] for event in events)
    actual, used, cue_source, starts = Counter(), Counter(), {}, set()
    for item in usage:
        need(isinstance(item, tuple) and len(item) == 3, "usageの要素は3要素のタプルが必要")
        event, key, start = item
        identity, frame, cue = check_event(event, frames)
        need(isinstance(key, str) and key in declared, f"未登録の素材: {key!r}")
        need(cue_source.setdefault(cue, key) == key, f"cue_idと素材が不整合: {cue}")
        start = integer(start, "start_sample", 0)
        need(start == (frame - 1) * (hz // fps), f"開始サンプルが不一致: {cue}, {start}")
        actual[identity] += 1
        used[key] += 1
        starts.add(start)
    # Counter同士の比較なので、並びに依存せず重複数まで照合される
    need(planned == actual, "予定と実際のイベントが不一致")
    for key, count in declared.items():
        need(used[key] == count, f"使用回数が不一致: {key} 宣言{count} 実際{used[key]}")
    return {"events": len(usage), "sources": len(declared), "cue_ids": len(cue_source),
            "unique_starts": len(starts), "source_counts": {k: used[k] for k in declared}}


def selftest():
    """正常系と異常系を確認する。異常系は想定どおりの理由で失敗したかも見る。"""
    def source(count, digit, sound_id):
        return {"count": count, "sha256": digit * 64, "license": CC0[0],
                "metadata": {"author": "作者", "title": "効果音", "license_url": CC0[1],
                             "url": f"https://example.com/{sound_id}", "sound_id": sound_id}}

    hit, bell = {"frame": 1, "cue_id": "hit", "gain": 1}, {"frame": 13, "cue_id": "bell"}
    events = [hit, dict(hit), bell]  # 同一イベントの重複を意図的に含む
    usage = [({**hit, "gain": 1.0}, "A", 0), (hit, "A", 0), (bell, "B", 24000)]
    sources = {"A": source(2, "a", 1), "B": source(1, "b", 2)}
    expected = {"events": 3, "sources": 2, "cue_ids": 2, "unique_starts": 2,
                "source_counts": {"A": 2, "B": 1}}

    def run(use, src):
        return coverage(events, use, src, 24, 24, 48000)

    def rejects(name, reason, use=usage, edits=()):
        src = copy.deepcopy(sources)
        for key, field, value in edits:
            target = src[key] if field in src[key] else src[key]["metadata"]
            target[field] = value
        try:
            run(use, src)
        except ValueError as error:
            if reason not in str(error):
                raise RuntimeError(f"{name}: 想定外の理由: {error}") from error
        else:
            raise RuntimeError(f"{name}: 不正を検出できない")

    for name, use in (("正常", usage), ("順序入れ替え", usage[::-1])):
        result = run(use, sources)
        if result != expected or json.loads(json.dumps(result)) != expected:
            raise RuntimeError(f"{name}: 結果が不一致: {result}")
    # countも減らし、イベント照合だけで重複消失を検出させる
    rejects("重複消失", "予定と実際", usage[1:], [("A", "count", 1)])
    rejects("idと素材不整合", "cue_idと素材", [usage[0], (hit, "B", 0), usage[2]])
    rejects("1サンプルのずれ", "開始サンプル", usage[:2] + [(bell, "B", 24001)])
    rejects("使用回数不一致", "使用回数", edits=[("A", "count", 3)])
    other = "https://creativecommons.org/licenses/by/4.0/"
    rejects("異なるlicense", "licenseが", edits=[("A", "license", other)])
    rejects("異なるlicense_url", "license_urlが", edits=[("A", "license_url", other)])
    rejects("著者空欄", "author", edits=[("B", "author", " ")])
    rejects("boolのcount", "count", edits=[("B", "count", True)])


def production():
    """最終キュー表から原盤までをたどり、処理済みと原盤両方のハッシュを独立に検査。"""
    from pathlib import Path
    import hashlib
    import sys
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here.parents[3]/'.agents/skills/sfx-pipeline/scripts'))
    import sfx_cli as cli
    sound = here.parents[1]/'assets/v6_retake_assets/sound'
    cache = sound/'sfx_cache'
    files = [here/'audio_cues_v6.json', sound/'placements.json', sound/'rights.json',
             cache/'sfx_manifest.json', sound/'clock.json', sound/'audio.json', sound/'audit.json']
    plan, placements, rights, assets, clock, audio, problems = [json.loads(f.read_text())for f in files]
    uses = [(r['event'], r['source'], r['start_sample'])for r in placements]
    result = coverage(plan['cues'], uses, rights, sum(clock['scene_frames']), plan['fps'], 48000)
    assert plan['fps']==30 and clock['sample_count']==audio['samples']==5760000 and problems==[]
    assert set(assets)==(set(rights)|{e['cue_id']for e,_,_ in uses})
    for item in assets.values():
        assert not cli.problem(cache,item)
        assert cli.digest(cli.wav_path(cache,item))==item['sha256']
    for event, key, sample in uses:
        row, raw = assets[event['cue_id']], assets[key]
        assert row['source_cues']==[key] and row['edit']['source_sha']==raw['sha256']==rights[key]['sha256']
        assert raw['public_metadata']==rights[key]['metadata']
        assert raw['source_url']==row['source_url']==rights[key]['metadata']['url']
        assert cli.cc0(raw['license']) and cli.cc0(row['license'])
    result.update(assets=len(assets),media_sha=audio['sha256'],samples=audio['samples'],
                  evidence={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in files})
    (sound/'coverage.json').write_text(json.dumps(result,indent=2)+'\n')
    print('VERIFIED', result['events'], result['sources'],result['cue_ids'], result['unique_starts'])


if __name__ == "__main__":
    import sys
    selftest()
    print("selftest: OK")
    if sys.argv[1:]==['production']:
        production()
