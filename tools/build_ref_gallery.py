#!/usr/bin/env python3
"""Tripo v2 参照画像レビューギャラリー（外部 CDN なしの単一静的 HTML）を生成する。

入力:
  - tools/previs_onecut/assets/manifests/dearmars_assets_master.csv  制作 ID と状態
  - tools/previs_onecut/assets/manifests/gdrive_dearmars_inventory.json
        Drive 棚卸しスナップショット（tools/gdrive_inventory.py で更新。オフラインで再生成可）
  - docs/assets/op/models.yaml / docs/opening-previs/tripo-refs/**  既存アセット台帳・参照画像
出力:
  - docs/opening-previs/tripo-refs/v2/review_gallery.html

機能: 既存アセット候補との比較表示、フィルタ、ビュー切替タブ、
      localStorage による人間レビュー仕分け（5 状態＋メモ）と Markdown コピー。
突合ロジックは tools/existing_assets.py。
"""

from __future__ import annotations

import argparse
import hashlib
import html
import os
import re
import sys
from collections import OrderedDict
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import existing_assets as ea  # noqa: E402

REPO_ROOT = ea.REPO_ROOT
DEFAULT_CSV = ea.MASTER_CSV
DEFAULT_REFS_DIR = REPO_ROOT / "docs/opening-previs/tripo-refs/v2"
DEFAULT_OUTPUT = DEFAULT_REFS_DIR / "review_gallery.html"

PHASE_LABELS = {
    "phase1_launch": "01　発射場と工房",
    "phase2_lunar": "02　月面",
    "phase3_aurora": "03　AURORA",
    "phase4_prehistoric": "04　サバンナ",
}

REVIEW_STATES = ["未定", "新規3D化", "要リテイク", "既存流用", "Blender直作り"]
STATE_HINTS = {
    "未定": "まだ判断していない",
    "新規3D化": "この参照画像で Tripo 3D 化する",
    "要リテイク": "分割・4面図化・描き直しが必要",
    "既存流用": "既存アセットを使うので 3D 化をスキップ",
    "Blender直作り": "草・透明定規など Tripo をスキップして Blender で作る",
}
STATE_CLASS = {"未定": "s0", "新規3D化": "s1", "要リテイク": "s2", "既存流用": "s3", "Blender直作り": "s4"}


class Ctx:
    """HTML 生成中の共有状態（相対パス変換とリンク切れ検査）。"""

    def __init__(self, out_dir: Path) -> None:
        self.out_dir = out_dir
        self.used: dict[str, Path] = {}

    def rel(self, repo_path: str | Path, version: bool = False) -> str:
        p = Path(repo_path)
        if not p.is_absolute():
            p = REPO_ROOT / p
        rel = os.path.relpath(p, self.out_dir).replace(os.sep, "/")
        self.used[rel] = p
        url = quote(rel, safe="/")
        if version and p.is_file():
            url += f"?v={hashlib.sha256(p.read_bytes()).hexdigest()[:12]}"
        return url

    def broken(self) -> list[str]:
        return sorted(r for r, p in self.used.items() if not p.is_file())


def e(x: object) -> str:
    return html.escape(str(x), quote=True)


def fmt_size(b: int | None) -> str:
    if not b:
        return "—"
    return f"{b / 1e6:.1f} MB" if b >= 1e6 else f"{b / 1e3:.0f} KB"


# ------------------------------------------------------------------ 新規カード
def form_rows_html(forms: list[dict]) -> str:
    rows = []
    for f in sorted(forms, key=lambda x: (x["fmt"], x["name"])):
        chips = []
        if f["drive_state"] == "drive":
            chips.append('<span class="chip c-drive">Drive確認済み</span>')
        elif f["drive_state"] == "archive":
            chips.append('<span class="chip c-drive">本人用の原本</span>')
        elif f["drive_state"] == "git":
            chips.append('<span class="chip c-git">Git管理</span>')
        else:
            chips.append('<span class="chip c-miss">棚卸し未掲載</span>')
        chips.append('<span class="chip c-yaml">台帳あり</span>' if f["in_yaml"]
                     else '<span class="chip c-warn">台帳なし（Driveのみ）</span>')
        if f.get("dup_ids"):
            chips.append(f'<span class="chip c-warn">Drive同名{1 + len(f["dup_ids"])}件</span>')
        link = ""
        if f["drive_url"]:
            path = e(f["drive_rel"]) if f["drive_rel"] else ""
            link = (f'<a href="{e(f["drive_url"])}" target="_blank" rel="noopener">Driveで開く</a>'
                    + (f' <span class="path">3Dモデル/{path}</span>' if path else ""))
        elif f["yaml_path"]:
            link = f'<span class="path">{e(f["yaml_path"])}</span>'
        rows.append(
            f'<tr><td><code>{e(f["name"])}</code></td><td>{e(f["fmt"])}</td>'
            f'<td>{e(f["res"] or "—")}</td><td>{e(fmt_size(f["bytes"]))}</td>'
            f'<td class="chips">{"".join(chips)}</td><td>{link}</td></tr>'
        )
    return ('<table class="forms"><thead><tr><th>ファイル</th><th>形式</th><th>解像度</th><th>サイズ</th>'
            '<th>状態</th><th>Drive</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")


def thumbs_html(ctx: Ctx, images: list[dict], title: str, limit: int = 3) -> str:
    order = {"4面図": 0, "3面図": 1, "参照画像": 2, "正面": 3, "右": 4, "背面": 5, "左": 6}
    imgs = sorted(images, key=lambda i: order.get(i["kind"], 9))[:limit]
    out = []
    for im in imgs:
        src = ctx.rel(im["path"])
        out.append(
            f'<button type="button" class="thumb-btn mini" data-src="{e(src)}" '
            f'data-title="{e(title)}（{e(im["kind"])}）" data-notes="{e(im["path"])}">'
            f'<img src="{e(src)}" alt="{e(title)}" loading="lazy">'
            f'<span class="kind">{e(im["kind"])}</span></button>'
        )
    more = len(images) - len(imgs)
    if more > 0:
        out.append(f'<span class="more">ほか {more} 枚</span>')
    return "".join(out) or '<span class="noimg">ローカル画像・4面図なし</span>'


def candidate_html(ctx: Ctx, cat: dict, cand: dict, new_src: str | None) -> str:
    g = cat["groups"][cand["group"]]
    imgs = ea.images_for(cat, g["key"])
    new_thumb = (f'<div class="side new"><span class="side-label">v2</span>'
                 f'<img src="{e(new_src)}" alt="new" loading="lazy"></div>') if new_src else ""
    drive_img = ""
    if g["drive_images"]:
        links = " ".join(f'<a href="{e(d["url"])}" target="_blank" rel="noopener">{e(d["name"])}</a>'
                         for d in g["drive_images"][:3])
        drive_img = f'<div class="drive-imgs">Drive画像 {len(g["drive_images"])} 枚: {links}</div>'
    forms = form_rows_html(g["forms"]) if g["forms"] else '<div class="noimg">3D 実体なし（参照画像/テクスチャのみ）</div>'
    return (
        f'<div class="cand cand-{"strong" if cand["strength"] == "強" else "weak"}">'
        f'<div class="cand-head"><code>{e(g["key"])}</code>'
        f'<span class="strength">{e(cand["strength"])}</span>'
        f'<span class="reason">{e(cand["reason"])}</span></div>'
        f'<div class="cand-body">{new_thumb}'
        f'<div class="side old"><span class="side-label">既存</span>'
        f'<div class="thumbs">{thumbs_html(ctx, imgs, g["key"])}</div></div></div>'
        f'{forms}{drive_img}</div>'
    )


def build_new_card(ctx: Ctx, item: dict, cat: dict, cands: list[dict], refs_dir: Path) -> tuple[str, dict]:
    asset_id = item.get("id", "").strip()
    name = item.get("asset_name", "").strip()
    status = item.get("status", "").strip() or "todo"
    meta = []
    for key, fmt in (("rank", "Rank {}"), ("texture_res", "{}"), ("target_size_m", "{}m"),
                     ("storyboard_refs", "SB #{}")):
        v = item.get(key, "").strip()
        if v:
            meta.append(e(fmt.format(v)))
    notes = item.get("generation_notes", "").strip()

    img_path = refs_dir / f"{asset_id}_ref.jpg"
    has_image = img_path.is_file()
    new_src = ctx.rel(img_path, version=True) if has_image else None
    if has_image:
        thumb = (f'<button type="button" class="thumb-btn" data-src="{e(new_src)}" '
                 f'data-title="{e(asset_id)} — {e(name)}" data-notes="{e(notes)}">'
                 f'<img src="{e(new_src)}" alt="{e(asset_id)}" loading="lazy">'
                 f'<span class="zoom-hint">クリックで拡大</span></button>')
    else:
        thumb = ('<div class="thumb-placeholder"><span class="placeholder-icon">NO IMAGE</span>'
                 f'<span class="placeholder-file">{e(asset_id)}_ref.jpg</span></div>')

    source = cat["sources"].get(asset_id)
    model = cat["by_path"].get(source["path"]) if source else None
    if source and not model:
        raise ValueError(f"台帳にないモデル: {source['path']}")
    self_g = ea.self_v2_info(cat, asset_id)
    has_cand = bool(cands)
    drive_real = bool(model and model["drive_exists"])
    n_strong = sum(1 for c in cands if c["strength"] == "強")

    status_label = {"done": "生成済み", "reuse": "流用", "todo": "未着手", "retake": "再制作待ち"}
    badges = [f'<span class="badge status-{e(status) if status in ("done", "todo", "reuse", "retake") else "todo"}">{e(status_label.get(status, status))}</span>']
    if has_cand:
        badges.append(f'<span class="badge b-cand">既存候補あり {len(cands)}'
                      + (f"（強{n_strong}）" if n_strong else "") + "</span>")
    if drive_real:
        badges.append('<span class="badge b-drive">Drive確認済み</span>')
    destination = ""
    if model:
        label = "流用先" if status == "reuse" else "生成先"
        target = e(model["name"])
        if model["drive_url"]:
            target = f'<a href="{e(model["drive_url"])}" target="_blank" rel="noopener">{target} ↗</a>'
        destination = f'<div class="target">{label}　{target}'
        if source["reuse_note"]:
            destination += f'<div>{e(source["reuse_note"])}</div>'
        destination += '</div>'
    views = sorted((refs_dir / f"{asset_id}_views").glob("*.jpg"))
    if views:
        images = [{"path": os.path.relpath(p, REPO_ROOT), "kind": side}
                  for p, side in zip(views, ("正面", "右", "背面", "左"))]
        destination += f'<div class="thumbs">{thumbs_html(ctx, images, name, limit=4)}</div>'

    compare = ""
    if self_g:
        compare += ('<div class="cand cand-self"><div class="cand-head"><code>同一ID</code>'
                    '<span class="strength">同</span><span class="reason">'
                    '制作表と同じ ID の生成物</span></div>'
                    + form_rows_html(self_g["forms"]) + "</div>")
    shown = cands[:6]
    for c in shown[:3]:
        compare += candidate_html(ctx, cat, c, new_src)
    rest = shown[3:]
    if rest:
        compare += ('<details class="more-cands"><summary>さらに候補 ' + str(len(rest)) + " 件</summary>"
                    + "".join(candidate_html(ctx, cat, c, new_src) for c in rest) + "</details>")
    if len(cands) > len(shown):
        compare += f'<div class="noimg">ほか {len(cands) - len(shown)} 件の弱い候補は省略（既存アセット一覧タブで確認）</div>'
    if compare:
        summ = f"既存アセットと比較（候補 {len(cands)} 件" + ("・同ID生成済" if self_g else "") + "）"
        compare = f'<details class="cmp"><summary>{e(summ)}</summary>{compare}</details>'
    else:
        compare = '<div class="no-cand">類似候補なし</div>'

    state_btns = "".join(
        f'<button type="button" class="st-btn {STATE_CLASS[s]}" data-state="{e(s)}" title="{e(STATE_HINTS[s])}">{e(s)}</button>'
        for s in REVIEW_STATES)
    review = (f'<div class="review"><div class="st-group" role="group" aria-label="仕分け">{state_btns}</div>'
              f'<textarea class="memo" rows="2" maxlength="300" placeholder="メモ（例: 石斧とポーチに分割）"></textarea></div>')

    card = (
        f'<article class="card" id="card-{e(asset_id)}" data-id="{e(asset_id)}" data-name="{e(name)}" '
        f'data-has-image="{"true" if has_image else "false"}" data-status="{e(status)}" '
        f'data-has-cand="{"true" if has_cand else "false"}" data-drive="{"true" if drive_real else "false"}" '
        f'data-state="未定">'
        f'<div class="thumb-wrap">{thumb}</div>'
        f'<div class="card-body"><div class="card-head"><code class="asset-id">{e(asset_id)}</code></div>'
        f'<div class="badges">{"".join(badges)}</div>'
        f'<h3 class="asset-name">{e(name)}</h3><div class="meta-line">{" / ".join(meta)}</div>'
        f'{destination}<p class="notes">{e(notes)}</p>{compare}{review}</div></article>'
    )
    return card, {"has_image": has_image, "has_cand": has_cand, "drive": drive_real,
                  "self": bool(self_g), "done": status == "done", "status": status}


# ------------------------------------------------------------ 既存アセット一覧
def build_existing_card(ctx: Ctx, cat: dict, g: dict, rev: dict[str, list[tuple[str, str]]]) -> str:
    tags = []
    if g["drive_actual"]:
        tags.append("drive")
    if g["drive_only"]:
        tags.append("driveonly")
    if any(f["drive_state"] == "archive" for f in g["forms"]):
        tags.append("archive")
    if any(f["drive_state"] == "git" for f in g["forms"]):
        tags.append("git")
    if any(f["drive_state"] == "missing" for f in g["forms"]):
        tags.append("missing")
    if g["dup_on_drive"]:
        tags.append("dup")
    imgs = ea.images_for(cat, g["key"])
    if imgs:
        tags.append("img")
    if rev.get(g["key"]):
        tags.append("linked")
    badges = []
    if g["drive_actual"]:
        badges.append('<span class="chip c-drive">Drive確認済み</span>')
    if "archive" in tags:
        badges.append('<span class="chip c-drive">本人用の原本</span>')
    if any(f["drive_state"] == "git" for f in g["forms"]):
        badges.append('<span class="chip c-git">Git管理</span>')
    if any(f["drive_state"] == "missing" for f in g["forms"]):
        badges.append('<span class="chip c-miss">Drive棚卸し未掲載</span>')
    if g["drive_only"]:
        badges.append('<span class="chip c-warn">Driveのみ（台帳なし）</span>')
    if g["dup_on_drive"]:
        badges.append('<span class="chip c-warn">Drive同名重複</span>')
    if not g["forms"]:
        badges.append('<span class="chip c-git">3D実体なし（画像のみ）</span>')
    links = ""
    if rev.get(g["key"]):
        links = ('<div class="rev">関連する制作 ID　 ' + " ".join(
            f'<a href="#card-{e(i)}" class="rev-link {"strong" if s == "強" else ""}" data-goto="{e(i)}">{e(i)}[{e(s)}]</a>'
            for i, s in rev[g["key"]]) + "</div>")
    drive_imgs = ""
    if g["drive_images"]:
        drive_imgs = (f'<div class="drive-imgs">Drive画像 {len(g["drive_images"])} 枚: '
                      + " ".join(f'<a href="{e(d["url"])}" target="_blank" rel="noopener">{e(d["name"])}</a>'
                                  for d in g["drive_images"][:4]) + "</div>")
    forms = form_rows_html(g["forms"]) if g["forms"] else ""
    search = " ".join([g["key"], g["yaml_category"]] + [f["name"] for f in g["forms"]]).lower()
    return (
        f'<article class="ex-card" data-tags="{e(" ".join(tags))}" data-search="{e(search)}">'
        f'<div class="ex-head"><code class="asset-id">{e(g["key"])}</code>'
        f'<span class="cat">{e(g["yaml_category"] or "（台帳外）")}</span></div>'
        f'<div class="chips">{"".join(badges)}</div>'
        f'<div class="ex-body"><div class="thumbs">{thumbs_html(ctx, imgs, g["key"], limit=5)}</div>'
        f'{forms}{drive_imgs}{links}</div></article>'
    )


def build_html(rows: list[dict[str, str]], refs_dir: Path, ctx: Ctx, cat: dict, matches: dict) -> str:
    cat["by_path"] = {f["yaml_path"]: f for g in cat["groups"].values() for f in g["forms"] if f["yaml_path"]}
    phases: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
    for row in rows:
        phases.setdefault(row.get("phase", "unknown").strip() or "unknown", []).append(row)

    totals = {"present": 0, "done": 0, "cand": 0, "drive": 0, "self": 0}
    status_counts = {"reuse": 0, "retake": 0, "todo": 0}
    sections, nav = [], []
    rev: dict[str, list[tuple[str, str]]] = {}
    for rid, cs in matches.items():
        for c in cs:
            rev.setdefault(c["group"], []).append((rid, c["strength"]))

    for phase_key, items in phases.items():
        label = PHASE_LABELS.get(phase_key, phase_key)
        cards, present = [], 0
        for item in items:
            card, st = build_new_card(ctx, item, cat, matches.get(item["id"].strip(), []), refs_dir)
            cards.append(card)
            present += st["has_image"]
            totals["present"] += st["has_image"]
            totals["done"] += st["done"]
            if st["status"] in status_counts:
                status_counts[st["status"]] += 1
            totals["cand"] += st["has_cand"]
            totals["drive"] += st["drive"]
            totals["self"] += st["self"]
        nav.append(f'<a class="nav-pill" href="#{e(phase_key)}">{e(label)} '
                   f'<span class="nav-count">{present}/{len(items)}</span></a>')
        sections.append(
            f'<section class="phase-section" id="{e(phase_key)}"><div class="phase-header">'
            f'<h2>{e(label)} <span class="phase-key">({e(phase_key)})</span></h2>'
            f'<span class="phase-stats">画像あり: {present} / {len(items)}</span></div>'
            f'<div class="card-grid">{"".join(cards)}</div></section>'
        )

    groups = sorted(cat["groups"].values(), key=lambda g: g["key"])
    ex_cards = [build_existing_card(ctx, cat, g, rev) for g in groups]
    ex_counts = {
        "all": len(groups),
        "drive": sum(1 for g in groups if g["drive_actual"]),
        "archive": sum(1 for g in groups if any(f["drive_state"] == "archive" for f in g["forms"])),
        "git": sum(1 for g in groups if any(f["drive_state"] == "git" for f in g["forms"])),
        "driveonly": sum(1 for g in groups if g["drive_only"]),
        "dup": sum(1 for g in groups if g["dup_on_drive"]),
        "img": sum(1 for g in groups if ea.images_for(cat, g["key"])),
        "linked": sum(1 for g in groups if rev.get(g["key"])),
    }

    total = len(rows)
    state_summary = "".join(
        f'<span class="sum-chip {STATE_CLASS[s]}" data-sum="{e(s)}">{e(s)} <b>0</b></span>' for s in REVIEW_STATES)
    replacements = {
        "__TOTAL__": str(total),
        "__PRESENT__": str(totals["present"]),
        "__MISSING__": str(total - totals["present"]),
        "__DONE__": str(totals["done"]),
        "__REUSE__": str(status_counts["reuse"]),
        "__RETAKE__": str(status_counts["retake"]),
        "__TODO__": str(status_counts["todo"]),
        "__CAND__": str(totals["cand"]),
        "__DRIVE__": str(totals["drive"]),
        "__SELF__": str(totals["self"]),
        "__INV__": e(cat.get("inventory_generated", "")[:10] or "未取得"),
        "__NAV__": "".join(nav),
        "__SECTIONS__": "\n".join(sections),
        "__EXCARDS__": "\n".join(ex_cards),
        "__STATE_SUMMARY__": state_summary,
        "__STATES_JSON__": "[" + ",".join('"' + s + '"' for s in REVIEW_STATES) + "]",
        "__EX_ALL__": str(ex_counts["all"]), "__EX_DRIVE__": str(ex_counts["drive"]),
        "__EX_ARCHIVE__": str(ex_counts["archive"]),
        "__EX_GIT__": str(ex_counts["git"]), "__EX_DRIVEONLY__": str(ex_counts["driveonly"]),
        "__EX_DUP__": str(ex_counts["dup"]), "__EX_IMG__": str(ex_counts["img"]),
        "__EX_LINKED__": str(ex_counts["linked"]),
    }
    out = PAGE
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out


PAGE = r"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dear Mars Tripo v2 Reference Review Gallery</title>
<style>
:root{--bg:#111317;--surface:#1a1e24;--surface-alt:#232831;--border:#2f3642;--text:#e8ecf2;--muted:#98a2b3;--accent:#d97742;
--done-bg:#183526;--done-fg:#6ee7a8;--todo-bg:#31291b;--todo-fg:#f3c46b;
--s0:#475569;--s1:#2f855a;--s2:#c2410c;--s3:#2563eb;--s4:#7c3aed}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Segoe UI",sans-serif;background:var(--bg);color:var(--text);line-height:1.5}
header{position:sticky;top:0;z-index:20;background:rgba(17,19,23,.96);backdrop-filter:blur(8px);border-bottom:1px solid var(--border);padding:10px 24px}
.header-top{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:12px}
h1{margin:0;font-size:1.2rem;font-weight:700}
.summary{font-size:.8rem;color:var(--muted)}
.toolbar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin-top:8px}
.nav-links,.filter-group,.tabs,.review-sum{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.nav-pill,.filter-btn,.tab-btn,.act-btn{display:inline-flex;align-items:center;gap:6px;padding:4px 11px;border-radius:999px;border:1px solid var(--border);background:var(--surface);color:var(--text);text-decoration:none;font-size:.78rem;cursor:pointer;font-family:inherit}
.nav-pill:hover,.filter-btn:hover,.tab-btn:hover,.act-btn:hover{border-color:var(--accent)}
.filter-btn.active,.tab-btn.active{background:var(--accent);border-color:var(--accent);color:#111;font-weight:600}
.tab-btn{font-size:.85rem;padding:5px 14px}
.act-btn{background:#1d3a5f;border-color:#2b5a94}
.act-btn.ok{background:var(--s1)}
.nav-count{color:var(--muted);font-variant-numeric:tabular-nums}
.review-sum{margin-top:8px;font-size:.78rem}
.sum-chip{padding:2px 9px;border-radius:999px;color:#fff;font-size:.75rem}
.sum-chip b{font-variant-numeric:tabular-nums}
.s0{background:var(--s0)}.s1{background:var(--s1)}.s2{background:var(--s2)}.s3{background:var(--s3)}.s4{background:var(--s4)}
main{max-width:1760px;margin:0 auto;padding:20px 24px}
.view.hidden{display:none}
.phase-section{margin-bottom:38px;scroll-margin-top:170px}
.phase-section.hidden{display:none}
.phase-header{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px;border-bottom:1px solid var(--border);padding-bottom:8px;margin-bottom:14px}
.phase-header h2{margin:0;font-size:1.1rem}.phase-key{font-size:.85rem;color:var(--muted);font-weight:400}.phase-stats{font-size:.82rem;color:var(--muted)}
.card-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:16px;align-items:start}
.card{background:var(--surface);border:1px solid var(--border);border-radius:10px;overflow:hidden;display:flex;flex-direction:column;border-top:4px solid var(--s0)}
.card[data-state="新規3D化"]{border-top-color:var(--s1)}.card[data-state="要リテイク"]{border-top-color:var(--s2)}
.card[data-state="既存流用"]{border-top-color:var(--s3)}.card[data-state="Blender直作り"]{border-top-color:var(--s4)}
.card.hidden{display:none}
.card.flash{outline:3px solid var(--accent)}
.thumb-wrap{position:relative;width:100%;aspect-ratio:1/1;background:#fff;border-bottom:1px solid var(--border)}
.thumb-btn{all:unset;position:relative;display:flex;align-items:center;justify-content:center;width:100%;height:100%;cursor:zoom-in;background:#fff}
.thumb-btn img{width:100%;height:100%;object-fit:contain;display:block}
.zoom-hint{position:absolute;right:8px;bottom:8px;background:rgba(17,19,23,.78);color:#fff;font-size:.72rem;padding:2px 7px;border-radius:4px;opacity:0;transition:opacity .15s}
.thumb-btn:hover .zoom-hint{opacity:1}
.thumb-placeholder{width:100%;height:100%;background:repeating-linear-gradient(-45deg,var(--surface-alt),var(--surface-alt) 12px,#1e232b 12px,#1e232b 24px);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;color:var(--muted);padding:16px;text-align:center}
.placeholder-icon{font-size:.85rem;font-weight:700;letter-spacing:.08em;border:1px dashed var(--border);padding:4px 10px;border-radius:6px}
.placeholder-file{font-size:.75rem;font-family:ui-monospace,Menlo,monospace;word-break:break-all}
.card-body{padding:12px 14px 14px;display:flex;flex-direction:column;gap:6px;flex:1}
.asset-id{font-family:ui-monospace,Menlo,monospace;font-size:.82rem;color:#93c5fd;word-break:break-all}
.badges,.chips{display:flex;flex-wrap:wrap;gap:5px;align-items:center}
.badge{font-size:.7rem;font-weight:700;padding:2px 8px;border-radius:999px}
.status-done{background:var(--done-bg);color:var(--done-fg)}.status-todo{background:var(--todo-bg);color:var(--todo-fg)}
.status-reuse{background:#0f3d4a;color:#67e8f9}.status-retake{background:#4a1f2a;color:#fda4af}
.b-cand{background:#3b2a5c;color:#d8b4fe}.b-drive{background:#0f3d4a;color:#67e8f9}.b-self{background:#4a2a1a;color:#fdba74}
.asset-name{margin:0;font-size:.96rem;font-weight:600}
.meta-line{font-size:.76rem;color:var(--muted)}.notes{margin:2px 0 0;font-size:.8rem;color:#cfd6e2}
.no-cand{font-size:.78rem;color:var(--muted);border:1px dashed var(--border);border-radius:6px;padding:6px 10px}
details.cmp,details.more-cands{border:1px solid var(--border);border-radius:8px;background:var(--surface-alt);padding:4px 8px}
details>summary{cursor:pointer;font-size:.8rem;font-weight:600;padding:3px 0}
.cand{border-top:1px solid var(--border);padding:8px 0;font-size:.76rem}
.cand:first-of-type{border-top:0}
.cand-head{display:flex;flex-wrap:wrap;gap:6px;align-items:baseline}
.cand-head code{color:#93c5fd;font-size:.78rem}
.strength{font-size:.68rem;font-weight:700;padding:1px 7px;border-radius:999px;background:#555;color:#fff}
.cand-strong .strength{background:#b45309}.cand-self .strength{background:#be123c}
.reason{color:var(--muted)}
.cand-body{display:flex;gap:8px;margin:6px 0;align-items:stretch}
.side{display:flex;flex-direction:column;gap:3px;min-width:0}
.side-label{font-size:.65rem;color:var(--muted)}
.side.new img{width:96px;height:96px;object-fit:contain;background:#fff;border-radius:4px;border:1px solid var(--border)}
.side.old{flex:1}
.thumbs{display:flex;flex-wrap:wrap;gap:6px;align-items:flex-start}
.thumb-btn.mini{all:unset;position:relative;display:block;width:96px;height:96px;background:#fff;border-radius:4px;border:1px solid var(--border);cursor:zoom-in;overflow:hidden}
.thumb-btn.mini img{width:100%;height:100%;object-fit:contain}
.thumb-btn.mini .kind{position:absolute;left:0;bottom:0;background:rgba(0,0,0,.7);color:#fff;font-size:.6rem;padding:0 4px}
.more,.noimg{font-size:.72rem;color:var(--muted)}
table.forms{width:100%;border-collapse:collapse;font-size:.72rem;margin-top:4px}
table.forms th,table.forms td{border-bottom:1px solid var(--border);padding:3px 5px;text-align:left;vertical-align:top}
table.forms th{color:var(--muted);font-weight:500}
table.forms code{font-size:.7rem;word-break:break-all}
.path{color:var(--muted);word-break:break-all}
a{color:#7dd3fc}
.chip{font-size:.66rem;padding:1px 6px;border-radius:4px;white-space:nowrap}
.c-drive{background:#0f3d4a;color:#67e8f9}.c-git{background:#2a2f3a;color:#cbd5e1}.c-miss{background:#4a1d1d;color:#fca5a5}
.c-yaml{background:#1f2f1f;color:#86efac}.c-local{background:#2f2a14;color:#fde68a}.c-warn{background:#4a3a14;color:#fcd34d}
.drive-imgs{font-size:.72rem;color:var(--muted);margin-top:4px}
.review{margin-top:6px;border-top:1px solid var(--border);padding-top:8px;display:flex;flex-direction:column;gap:6px}
.st-group{display:flex;flex-wrap:wrap;gap:4px}
.st-btn{font-family:inherit;font-size:.72rem;padding:3px 9px;border-radius:6px;border:1px solid var(--border);background:var(--surface);color:var(--muted);cursor:pointer}
.st-btn:hover{border-color:var(--accent)}
.st-btn.on{color:#fff;font-weight:700;border-color:transparent}
.memo{width:100%;resize:vertical;background:#0f1216;color:var(--text);border:1px solid var(--border);border-radius:6px;padding:5px 8px;font-family:inherit;font-size:.78rem}
.ex-toolbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:14px}
.ex-toolbar input{background:#0f1216;color:var(--text);border:1px solid var(--border);border-radius:6px;padding:5px 10px;min-width:260px;font-family:inherit}
.ex-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:14px;align-items:start}
.ex-card{background:var(--surface);border:1px solid var(--border);border-radius:10px;padding:10px 12px;display:flex;flex-direction:column;gap:6px}
.ex-card.hidden{display:none}
.ex-head{display:flex;justify-content:space-between;gap:8px;align-items:baseline;flex-wrap:wrap}
.cat{font-size:.7rem;color:var(--muted)}
.rev{font-size:.74rem;margin-top:4px}.rev-link{margin-right:6px}.rev-link.strong{color:#fdba74;font-weight:700}
.lightbox{position:fixed;inset:0;z-index:100;background:rgba(8,10,14,.88);display:none;align-items:center;justify-content:center;padding:24px}
.lightbox.open{display:flex}
.lightbox-dialog{max-width:min(92vw,1100px);max-height:92vh;background:var(--surface);border:1px solid var(--border);border-radius:12px;overflow:hidden;display:flex;flex-direction:column}
.lightbox-top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 14px;border-bottom:1px solid var(--border)}
.lightbox-title{font-size:.92rem;font-weight:600}
.lightbox-close{background:var(--surface-alt);color:var(--text);border:1px solid var(--border);border-radius:6px;padding:4px 10px;cursor:pointer;font-size:.85rem}
.lightbox-img-wrap{background:#fff;display:flex;align-items:center;justify-content:center;overflow:auto;max-height:calc(92vh - 108px)}
.lightbox-img-wrap img{max-width:100%;max-height:calc(92vh - 108px);object-fit:contain;display:block}
.lightbox-notes{padding:10px 14px;font-size:.82rem;color:#cfd6e2;border-top:1px solid var(--border);word-break:break-all}
.target{padding:8px 10px;background:#111820;border-radius:6px;font-size:.82rem;overflow-wrap:anywhere}
.target a{color:#9acaff;font-weight:600}
.target div{color:#bac8df;margin-top:4px}
.card,.ex-card,.card-body,details,.ex-body{min-width:0;overflow-wrap:anywhere}
.lookup{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.lookup input{width:18em;border-radius:6px;border:1px solid var(--border);padding:6px 10px;font:inherit;font-size:.85rem;color:inherit;background:#0e1116}
.lookup output{color:var(--muted);font-size:.8rem}
.phase-section{scroll-margin-top:230px}
.nav-pill[hidden]{display:none}
.ex-body,details.cmp{container-type:inline-size}
.ex-body,details .cand{overflow-x:auto}
@container (max-width:680px){
  table.forms,table.forms tbody{display:block}
  table.forms thead{position:absolute;clip-path:inset(100%);width:1px;height:1px;overflow:hidden}
  table.forms tr{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;padding:9px 0;border-top:1px solid var(--border)}
  table.forms td{display:block;padding:0;border:0;font-size:.79rem;white-space:nowrap}
  table.forms td:first-child,table.forms td:nth-child(n+5){white-space:normal;flex-basis:100%}
  table.forms td:nth-child(3)::before{content:'解像度 ';color:var(--muted)}
  table.forms td:nth-child(4)::before{content:'容量 ';color:var(--muted)}
  table.forms td .path{display:block;margin-top:3px}
  table.forms code{font-size:.8rem;word-break:normal;overflow-wrap:anywhere}
}
@media (max-width:1100px){header{position:static}.phase-section{scroll-margin-top:12px}.card-grid,.ex-grid{grid-template-columns:1fr}}
@media (max-width:600px){header,main{padding:12px}.filter-group,.tabs,.nav-links{gap:5px}.filter-btn,.nav-pill,.tab-btn{padding:6px 9px}.ex-toolbar input,.lookup input{min-width:0;max-width:100%;font-size:16px}.phase-key{display:none}.card,.ex-card{max-width:100%}.review-sum{margin:0;font-size:0;gap:0}.review-sum .sum-chip{display:none}
.card-body>.thumbs .thumb-btn.mini{width:calc(25% - 7px);height:auto;aspect-ratio:1}
h1{font-size:1.05rem}.lookup{width:100%}.lookup input{flex:1}
}
.toast{position:fixed;right:20px;bottom:20px;background:var(--s1);color:#fff;padding:8px 14px;border-radius:8px;font-size:.85rem;display:none;z-index:200}
.toast.show{display:block}
</style>
</head>
<body>
<header>
  <div class="header-top">
    <h1>Dear Mars　Tripo v2 素材一覧</h1>
    <div class="summary">生成済み __DONE__　流用 __REUSE__　再制作待ち __RETAKE__　未着手 __TODO__　｜　Drive 照合 __INV__（UTC）</div>
  </div>
  <div class="toolbar">
    <div class="tabs" role="group" aria-label="資料の切り替え">
      <button type="button" class="tab-btn active" data-tab="new">制作表（__TOTAL__件）</button>
      <button type="button" class="tab-btn" data-tab="existing">素材台帳・棚卸し（__EX_ALL__組）</button>
    </div>
    <div class="review-sum" id="review-sum">検討メモ（この端末のみ） __STATE_SUMMARY__
      <button type="button" class="act-btn" id="copy-md">メモを Markdown でコピー</button>
    </div>
  </div>
  <div class="toolbar" id="new-toolbar">
    <nav class="nav-links">__NAV__</nav>
    <div class="lookup">
      <input type="search" id="asset-search" aria-label="制作 ID、素材名、ファイル名で検索" placeholder="制作 ID・素材名・ファイル名">
      <output id="result-count" aria-live="polite">__TOTAL__件</output>
    </div>
    <div class="filter-group" role="group" aria-label="表示フィルタ">
      <button type="button" class="filter-btn active" data-filter="all">すべて (__TOTAL__)</button>
      <button type="button" class="filter-btn" data-filter="done">生成済み (__DONE__)</button>
      <button type="button" class="filter-btn" data-filter="reuse">流用 (__REUSE__)</button>
      <button type="button" class="filter-btn" data-filter="cand">重複候補あり (__CAND__)</button>
      <button type="button" class="filter-btn" data-filter="drive">Drive確認済み (__DRIVE__)</button>
      <button type="button" class="filter-btn" data-filter="unsorted">メモ未選択 (<span id="unsorted-count">__TOTAL__</span>)</button>
    </div>
  </div>
</header>

<main>
  <div class="view" id="view-new">
__SECTIONS__
  </div>
  <div class="view hidden" id="view-existing">
    <div class="ex-toolbar">
      <input type="search" id="ex-search" placeholder="ID・ファイル名で検索">
      <div class="filter-group" role="group" aria-label="既存アセットフィルタ">
        <button type="button" class="filter-btn ex-filter active" data-ex="all">すべて (__EX_ALL__)</button>
        <button type="button" class="filter-btn ex-filter" data-ex="drive">Drive確認済み (__EX_DRIVE__)</button>
        <button type="button" class="filter-btn ex-filter" data-ex="archive">本人用の原本 (__EX_ARCHIVE__)</button>
        <button type="button" class="filter-btn ex-filter" data-ex="git">Git管理 (__EX_GIT__)</button>
        <button type="button" class="filter-btn ex-filter" data-ex="driveonly">Driveのみ・台帳なし (__EX_DRIVEONLY__)</button>
        <button type="button" class="filter-btn ex-filter" data-ex="dup">Drive同名重複 (__EX_DUP__)</button>
        <button type="button" class="filter-btn ex-filter" data-ex="img">画像・4面図あり (__EX_IMG__)</button>
        <button type="button" class="filter-btn ex-filter" data-ex="linked">制作 ID と関連 (__EX_LINKED__)</button>
      </div>
    </div>
    <div class="ex-grid">
__EXCARDS__
    </div>
  </div>
</main>

<div class="lightbox" id="lightbox" aria-hidden="true">
  <div class="lightbox-dialog" role="dialog" aria-modal="true">
    <div class="lightbox-top"><div class="lightbox-title" id="lightbox-title"></div>
      <button type="button" class="lightbox-close" id="lightbox-close">閉じる (Esc)</button></div>
    <div class="lightbox-img-wrap"><img id="lightbox-img" src="" alt=""></div>
    <div class="lightbox-notes" id="lightbox-notes"></div>
  </div>
</div>
<div class="toast" id="toast"></div>

<script>
(function () {
  const STATES = __STATES_JSON__;
  const KEY = 'dearmars_v2_review_v1';
  const cards = Array.from(document.querySelectorAll('.card'));
  let store = {};
  try { store = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { store = {}; }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) {} }
  function entry(id) { return store[id] || { state: '未定', memo: '' }; }

  // ---- フィルタ
  let mode = 'all';
  const query = document.getElementById('asset-search');
  query.addEventListener('input', applyFilter);
  function applyFilter() {
    const term = query.value.trim().toLowerCase();
    let count = 0;
    cards.forEach((c) => {
      const match = [c.dataset.id, c.dataset.name, c.querySelector('.target')?.textContent || ''].join(' ').toLowerCase().includes(term);
      const show = mode === 'all' || mode === c.dataset.status ||
        (mode === 'cand' && c.dataset.hasCand === 'true') || (mode === 'drive' && c.dataset.drive === 'true') ||
        (mode === 'unsorted' && c.dataset.state === '未定');
      c.classList.toggle('hidden', !show || !match);
      if (show && match) count++;
    });
    document.getElementById('result-count').textContent = count ? count + '件' : '該当なし';
    document.querySelectorAll('.phase-section').forEach((s) => {
      const visible = s.querySelectorAll('.card:not(.hidden)').length;
      s.classList.toggle('hidden', !visible);
      const pill = document.querySelector('.nav-pill[href="#' + s.id + '"]');
      pill.hidden = !visible;
      pill.querySelector('.nav-count').textContent = visible + '件';
    });
  }
  document.querySelectorAll('.filter-btn[data-filter]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.filter-btn[data-filter]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active'); mode = btn.dataset.filter; applyFilter();
    });
  });

  // ---- 仕分け
  function renderCard(c) {
    const en = entry(c.dataset.id);
    c.dataset.state = en.state;
    c.querySelectorAll('.st-btn').forEach((b) => {
      const on = b.dataset.state === en.state;
      b.classList.toggle('on', on);
    });
    const memo = c.querySelector('.memo');
    if (memo && memo.value !== en.memo) memo.value = en.memo;
  }
  function renderSummary() {
    const counts = {}; STATES.forEach((s) => counts[s] = 0);
    cards.forEach((c) => { counts[entry(c.dataset.id).state]++; });
    document.querySelectorAll('[data-sum]').forEach((el) => { el.querySelector('b').textContent = counts[el.dataset.sum]; });
    const u = document.getElementById('unsorted-count'); if (u) u.textContent = counts['未定'];
  }
  cards.forEach((c) => {
    renderCard(c);
    c.querySelectorAll('.st-btn').forEach((b) => b.addEventListener('click', () => {
      const id = c.dataset.id; const en = entry(id); en.state = b.dataset.state; store[id] = en;
      save(); renderCard(c); renderSummary(); applyFilter();
    }));
    const memo = c.querySelector('.memo');
    memo.addEventListener('input', () => {
      const id = c.dataset.id; const en = entry(id); en.memo = memo.value; store[id] = en; save();
    });
  });
  renderSummary(); applyFilter();

  function toMarkdown() {
    const by = {}; STATES.forEach((s) => by[s] = []);
    cards.forEach((c) => { const en = entry(c.dataset.id); by[en.state].push({ id: c.dataset.id, name: c.dataset.name, memo: (en.memo || '').trim() }); });
    const d = new Date(); const pad = (n) => String(n).padStart(2, '0');
    let md = '# Dear Mars v2 参照画像 仕分け結果\n\n' + d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) +
      ' / 全 ' + cards.length + ' 件\n\n';
    STATES.forEach((s) => {
      md += '## ' + s + '（' + by[s].length + '件）\n\n';
      if (!by[s].length) { md += '- なし\n\n'; return; }
      by[s].forEach((r) => { md += '- `' + r.id + '` ' + r.name + (r.memo ? ' — ' + r.memo.replace(/\n/g, ' ') : '') + '\n'; });
      md += '\n';
    });
    return md;
  }
  function toast(msg) {
    const t = document.getElementById('toast'); t.textContent = msg; t.classList.add('show');
    setTimeout(() => t.classList.remove('show'), 2200);
  }
  document.getElementById('copy-md').addEventListener('click', async () => {
    const md = toMarkdown();
    try { await navigator.clipboard.writeText(md); toast('Markdown をコピーしました'); }
    catch (e) {
      const ta = document.createElement('textarea'); ta.value = md; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); toast('Markdown をコピーしました'); } catch (e2) { toast('コピーに失敗しました'); }
      ta.remove();
    }
  });

  // ---- タブ
  function showTab(name) {
    document.getElementById('review-sum').style.display = name === 'new' ? '' : 'none';
    document.querySelectorAll('.tab-btn').forEach((b) => b.classList.toggle('active', b.dataset.tab === name));
    document.getElementById('view-new').classList.toggle('hidden', name !== 'new');
    document.getElementById('view-existing').classList.toggle('hidden', name !== 'existing');
    document.getElementById('new-toolbar').style.display = name === 'new' ? '' : 'none';
  }
  document.querySelectorAll('.tab-btn').forEach((b) => b.addEventListener('click', () => showTab(b.dataset.tab)));
  document.querySelectorAll('[data-goto]').forEach((a) => a.addEventListener('click', (ev) => {
    ev.preventDefault(); showTab('new');
    query.value = '';
    document.querySelector('.filter-btn[data-filter="all"]').click();
    const c = document.getElementById('card-' + a.dataset.goto);
    if (c) { c.scrollIntoView({ block: 'center' }); c.classList.add('flash'); setTimeout(() => c.classList.remove('flash'), 1600); }
  }));

  // ---- 既存アセット一覧フィルタ
  const exCards = Array.from(document.querySelectorAll('.ex-card'));
  let exMode = 'all';
  function applyEx() {
    const q = document.getElementById('ex-search').value.trim().toLowerCase();
    exCards.forEach((c) => {
      const tags = c.dataset.tags.split(' ');
      const ok = (exMode === 'all' || tags.includes(exMode)) && (!q || c.dataset.search.includes(q));
      c.classList.toggle('hidden', !ok);
    });
  }
  document.querySelectorAll('.ex-filter').forEach((b) => b.addEventListener('click', () => {
    document.querySelectorAll('.ex-filter').forEach((x) => x.classList.remove('active'));
    b.classList.add('active'); exMode = b.dataset.ex; applyEx();
  }));
  document.getElementById('ex-search').addEventListener('input', applyEx);

  // ---- ライトボックス
  const lightbox = document.getElementById('lightbox');
  const lbImg = document.getElementById('lightbox-img');
  function closeLb() { lightbox.classList.remove('open'); lightbox.setAttribute('aria-hidden', 'true'); lbImg.src = ''; }
  document.addEventListener('click', (ev) => {
    const b = ev.target.closest('.thumb-btn');
    if (!b) return;
    lbImg.src = b.dataset.src; lbImg.alt = b.dataset.title;
    document.getElementById('lightbox-title').textContent = b.dataset.title;
    document.getElementById('lightbox-notes').textContent = b.dataset.notes || '';
    lightbox.classList.add('open'); lightbox.setAttribute('aria-hidden', 'false');
  });
  document.getElementById('lightbox-close').addEventListener('click', closeLb);
  lightbox.addEventListener('click', (ev) => { if (ev.target === lightbox) closeLb(); });
  document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && lightbox.classList.contains('open')) closeLb(); });
})();
</script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static HTML review gallery for Tripo v2 reference images.")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Path to master CSV")
    parser.add_argument("--check", action="store_true", help="画像と HTML を照合し、書き込まない")
    parser.add_argument("--refs-dir", type=Path, default=DEFAULT_REFS_DIR,
                        help="Directory containing {id}_ref.jpg images")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output HTML file path")
    args = parser.parse_args()

    rows = ea.master_rows() if args.csv == DEFAULT_CSV else _load_csv(args.csv)
    cat = ea.build_catalog()
    cat["sources"] = ea.gallery_sources(rows) if args.csv == DEFAULT_CSV else {}
    if not cat["inventory_generated"]:
        print("WARN: Drive 棚卸しスナップショットがありません（python3 tools/gdrive_inventory.py）", file=sys.stderr)
    matches = ea.match_all(rows, cat)

    ctx = Ctx(args.output.parent.resolve())
    html_text = build_html(rows, args.refs_dir, ctx, cat, matches)
    broken = ctx.broken()
    if broken:
        print("参照画像がありません", *broken, sep="\n", file=sys.stderr)
        return 1
    if args.check:
        if not args.output.is_file() or args.output.read_text(encoding="utf-8") != html_text:
            parser.exit(1, "参照ギャラリーを python3 tools/build_ref_gallery.py で再生成してください。\n")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(html_text, encoding="utf-8")
    print(f"参照ギャラリー　制作表 {len(rows)}件、既存素材 {len(cat['groups'])}組、画像 {len(ctx.used)}パス")
    return 0


def _load_csv(path: Path) -> list[dict[str, str]]:
    import csv
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    raise SystemExit(main())
