#!/usr/bin/env python3
"""Generate a static HTML review gallery for Tripo v2 reference images.

Reads tools/previs_onecut/assets/manifests/dearmars_assets_master.csv and
writes docs/opening-previs/tripo-refs/v2/review_gallery.html grouped by phase.
"""

from __future__ import annotations

import argparse
import csv
import html
from collections import OrderedDict
from datetime import datetime
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = REPO_ROOT / "tools/previs_onecut/assets/manifests/dearmars_assets_master.csv"
DEFAULT_REFS_DIR = REPO_ROOT / "docs/opening-previs/tripo-refs/v2"
DEFAULT_OUTPUT = DEFAULT_REFS_DIR / "review_gallery.html"

PHASE_LABELS = {
    "phase1_launch": "Phase 1: Launch & Workshop",
    "phase2_lunar": "Phase 2: Lunar Surface",
    "phase3_aurora": "Phase 3: AURORA Spacecraft",
    "phase4_prehistoric": "Phase 4: Prehistoric Savanna",
}


def load_manifest(csv_path: Path) -> list[dict[str, str]]:
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def build_html(rows: list[dict[str, str]], refs_dir: Path) -> str:
    phases: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
    for row in rows:
        phase = row.get("phase", "unknown").strip() or "unknown"
        phases.setdefault(phase, []).append(row)

    total_count = len(rows)
    present_count = 0
    done_count = 0

    phase_sections: list[str] = []
    nav_links: list[str] = []

    for phase_key, items in phases.items():
        phase_label = PHASE_LABELS.get(phase_key, phase_key)
        phase_present = 0
        cards_html: list[str] = []

        for item in items:
            asset_id = item.get("id", "").strip()
            asset_name = item.get("asset_name", "").strip()
            status = item.get("status", "").strip() or "todo"
            rank = item.get("rank", "").strip()
            tex_res = item.get("texture_res", "").strip()
            size_m = item.get("target_size_m", "").strip()
            sb_refs = item.get("storyboard_refs", "").strip()
            notes = item.get("generation_notes", "").strip()

            if status == "done":
                done_count += 1

            img_filename = f"{asset_id}_ref.jpg"
            img_path = refs_dir / img_filename
            has_image = img_path.is_file()
            if has_image:
                present_count += 1
                phase_present += 1
                mtime = int(img_path.stat().st_mtime)
                img_src = f"{html.escape(img_filename)}?v={mtime}"
                thumb_html = (
                    f'<button type="button" class="thumb-btn" '
                    f'data-src="{img_src}" '
                    f'data-title="{html.escape(asset_id)} — {html.escape(asset_name)}" '
                    f'data-notes="{html.escape(notes)}">'
                    f'<img src="{img_src}" alt="{html.escape(asset_id)}" loading="lazy">'
                    f'<span class="zoom-hint">クリックで拡大</span>'
                    f"</button>"
                )
            else:
                thumb_html = (
                    '<div class="thumb-placeholder">'
                    '<span class="placeholder-icon">NO IMAGE</span>'
                    f'<span class="placeholder-file">{html.escape(img_filename)}</span>'
                    "</div>"
                )

            status_class = "status-done" if status == "done" else "status-todo"
            has_img_attr = "true" if has_image else "false"
            meta_parts = []
            if rank:
                meta_parts.append(f"Rank {html.escape(rank)}")
            if tex_res:
                meta_parts.append(html.escape(tex_res))
            if size_m:
                meta_parts.append(f"{html.escape(size_m)}m")
            if sb_refs:
                meta_parts.append(f"SB #{html.escape(sb_refs)}")
            meta_line = " / ".join(meta_parts)

            cards_html.append(
                f"""      <article class="card" data-has-image="{has_img_attr}" data-status="{html.escape(status)}">
        <div class="thumb-wrap">
          {thumb_html}
        </div>
        <div class="card-body">
          <div class="card-head">
            <code class="asset-id">{html.escape(asset_id)}</code>
            <span class="badge {status_class}">{html.escape(status)}</span>
          </div>
          <h3 class="asset-name">{html.escape(asset_name)}</h3>
          <div class="meta-line">{meta_line}</div>
          <p class="notes">{html.escape(notes)}</p>
        </div>
      </article>"""
            )

        nav_links.append(
            f'<a class="nav-pill" href="#{html.escape(phase_key)}">'
            f"{html.escape(phase_label)} "
            f'<span class="nav-count">{phase_present}/{len(items)}</span>'
            f"</a>"
        )

        phase_sections.append(
            f"""  <section class="phase-section" id="{html.escape(phase_key)}">
    <div class="phase-header">
      <h2>{html.escape(phase_label)} <span class="phase-key">({html.escape(phase_key)})</span></h2>
      <span class="phase-stats">画像あり: {phase_present} / {len(items)}</span>
    </div>
    <div class="card-grid">
{chr(10).join(cards_html)}
    </div>
  </section>"""
        )

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    missing_count = total_count - present_count

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Dear Mars Tripo v2 Reference Review Gallery</title>
  <style>
    :root {{
      --bg: #111317;
      --surface: #1a1e24;
      --surface-alt: #232831;
      --border: #2f3642;
      --text: #e8ecf2;
      --muted: #98a2b3;
      --accent: #d97742;
      --done-bg: #183526;
      --done-fg: #6ee7a8;
      --todo-bg: #31291b;
      --todo-fg: #f3c46b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Hiragino Sans", "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      position: sticky;
      top: 0;
      z-index: 20;
      background: rgba(17, 19, 23, 0.94);
      backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
      padding: 14px 24px;
    }}
    .header-top {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
    }}
    h1 {{
      margin: 0;
      font-size: 1.25rem;
      font-weight: 700;
    }}
    .summary {{
      font-size: 0.85rem;
      color: var(--muted);
    }}
    .toolbar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-top: 10px;
    }}
    .nav-links, .filter-group {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .nav-pill, .filter-btn {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 5px 11px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      text-decoration: none;
      font-size: 0.8rem;
      cursor: pointer;
    }}
    .nav-pill:hover, .filter-btn:hover {{
      border-color: var(--accent);
    }}
    .filter-btn.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #111;
      font-weight: 600;
    }}
    .nav-count {{
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }}
    main {{
      max-width: 1680px;
      margin: 0 auto;
      padding: 24px;
    }}
    .phase-section {{
      margin-bottom: 42px;
      scroll-margin-top: 112px;
    }}
    .phase-header {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 8px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 8px;
      margin-bottom: 16px;
    }}
    .phase-header h2 {{
      margin: 0;
      font-size: 1.15rem;
    }}
    .phase-key {{
      font-size: 0.85rem;
      color: var(--muted);
      font-weight: 400;
    }}
    .phase-stats {{
      font-size: 0.85rem;
      color: var(--muted);
    }}
    .card-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 16px;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }}
    .card.hidden {{
      display: none;
    }}
    .thumb-wrap {{
      position: relative;
      width: 100%;
      aspect-ratio: 1 / 1;
      background: #ffffff;
      border-bottom: 1px solid var(--border);
    }}
    .thumb-btn {{
      all: unset;
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      width: 100%;
      height: 100%;
      cursor: zoom-in;
      background: #ffffff;
    }}
    .thumb-btn img {{
      width: 100%;
      height: 100%;
      object-fit: contain;
      display: block;
    }}
    .zoom-hint {{
      position: absolute;
      right: 8px;
      bottom: 8px;
      background: rgba(17, 19, 23, 0.78);
      color: #fff;
      font-size: 0.72rem;
      padding: 2px 7px;
      border-radius: 4px;
      opacity: 0;
      transition: opacity 0.15s ease;
    }}
    .thumb-btn:hover .zoom-hint {{
      opacity: 1;
    }}
    .thumb-placeholder {{
      width: 100%;
      height: 100%;
      background: repeating-linear-gradient(
        -45deg,
        var(--surface-alt),
        var(--surface-alt) 12px,
        #1e232b 12px,
        #1e232b 24px
      );
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 6px;
      color: var(--muted);
      padding: 16px;
      text-align: center;
    }}
    .placeholder-icon {{
      font-size: 0.85rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      border: 1px dashed var(--border);
      padding: 4px 10px;
      border-radius: 6px;
    }}
    .placeholder-file {{
      font-size: 0.75rem;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      word-break: break-all;
    }}
    .card-body {{
      padding: 12px 14px 14px;
      display: flex;
      flex-direction: column;
      gap: 6px;
      flex: 1;
    }}
    .card-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .asset-id {{
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 0.82rem;
      color: #93c5fd;
      word-break: break-all;
    }}
    .badge {{
      flex-shrink: 0;
      font-size: 0.72rem;
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 999px;
      text-transform: uppercase;
    }}
    .status-done {{
      background: var(--done-bg);
      color: var(--done-fg);
    }}
    .status-todo {{
      background: var(--todo-bg);
      color: var(--todo-fg);
    }}
    .asset-name {{
      margin: 0;
      font-size: 0.96rem;
      font-weight: 600;
    }}
    .meta-line {{
      font-size: 0.76rem;
      color: var(--muted);
    }}
    .notes {{
      margin: 2px 0 0;
      font-size: 0.82rem;
      color: #cfd6e2;
    }}
    .lightbox {{
      position: fixed;
      inset: 0;
      z-index: 100;
      background: rgba(8, 10, 14, 0.88);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 24px;
    }}
    .lightbox.open {{
      display: flex;
    }}
    .lightbox-dialog {{
      max-width: min(92vw, 1100px);
      max-height: 92vh;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }}
    .lightbox-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 10px 14px;
      border-bottom: 1px solid var(--border);
    }}
    .lightbox-title {{
      font-size: 0.92rem;
      font-weight: 600;
    }}
    .lightbox-close {{
      background: var(--surface-alt);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 4px 10px;
      cursor: pointer;
      font-size: 0.85rem;
    }}
    .lightbox-img-wrap {{
      background: #ffffff;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: auto;
      max-height: calc(92vh - 108px);
    }}
    .lightbox-img-wrap img {{
      max-width: 100%;
      max-height: calc(92vh - 108px);
      object-fit: contain;
      display: block;
    }}
    .lightbox-notes {{
      padding: 10px 14px;
      font-size: 0.82rem;
      color: #cfd6e2;
      border-top: 1px solid var(--border);
    }}
  </style>
</head>
<body>
  <header>
    <div class="header-top">
      <h1>Dear Mars Tripo v2 参照画像レビューギャラリー</h1>
      <div class="summary">
        全 {total_count} 件 / 画像あり {present_count} 件 / 未生成 {missing_count} 件 / status=done {done_count} 件 / 生成日時: {generated_at}
      </div>
    </div>
    <div class="toolbar">
      <nav class="nav-links">
        {"".join(nav_links)}
      </nav>
      <div class="filter-group" role="group" aria-label="表示フィルタ">
        <button type="button" class="filter-btn active" data-filter="all">すべて ({total_count})</button>
        <button type="button" class="filter-btn" data-filter="present">画像あり ({present_count})</button>
        <button type="button" class="filter-btn" data-filter="missing">未生成 ({missing_count})</button>
      </div>
    </div>
  </header>

  <main>
{chr(10).join(phase_sections)}
  </main>

  <div class="lightbox" id="lightbox" aria-hidden="true">
    <div class="lightbox-dialog" role="dialog" aria-modal="true">
      <div class="lightbox-top">
        <div class="lightbox-title" id="lightbox-title"></div>
        <button type="button" class="lightbox-close" id="lightbox-close">閉じる (Esc)</button>
      </div>
      <div class="lightbox-img-wrap">
        <img id="lightbox-img" src="" alt="">
      </div>
      <div class="lightbox-notes" id="lightbox-notes"></div>
    </div>
  </div>

  <script>
    (function () {{
      const filterBtns = document.querySelectorAll('.filter-btn');
      const cards = document.querySelectorAll('.card');
      filterBtns.forEach((btn) => {{
        btn.addEventListener('click', () => {{
          filterBtns.forEach((b) => b.classList.remove('active'));
          btn.classList.add('active');
          const mode = btn.dataset.filter;
          cards.forEach((card) => {{
            const hasImg = card.dataset.hasImage === 'true';
            const show =
              mode === 'all' ||
              (mode === 'present' && hasImg) ||
              (mode === 'missing' && !hasImg);
            card.classList.toggle('hidden', !show);
          }});
        }});
      }});

      const lightbox = document.getElementById('lightbox');
      const lbImg = document.getElementById('lightbox-img');
      const lbTitle = document.getElementById('lightbox-title');
      const lbNotes = document.getElementById('lightbox-notes');
      const lbClose = document.getElementById('lightbox-close');

      function openLightbox(src, title, notes) {{
        lbImg.src = src;
        lbImg.alt = title;
        lbTitle.textContent = title;
        lbNotes.textContent = notes || '';
        lightbox.classList.add('open');
        lightbox.setAttribute('aria-hidden', 'false');
      }}

      function closeLightbox() {{
        lightbox.classList.remove('open');
        lightbox.setAttribute('aria-hidden', 'true');
        lbImg.src = '';
      }}

      document.querySelectorAll('.thumb-btn').forEach((btn) => {{
        btn.addEventListener('click', () => {{
          openLightbox(btn.dataset.src, btn.dataset.title, btn.dataset.notes);
        }});
      }});

      lbClose.addEventListener('click', closeLightbox);
      lightbox.addEventListener('click', (e) => {{
        if (e.target === lightbox) closeLightbox();
      }});
      document.addEventListener('keydown', (e) => {{
        if (e.key === 'Escape' && lightbox.classList.contains('open')) {{
          closeLightbox();
        }}
      }});
    }})();
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build static HTML review gallery for Tripo v2 reference images."
    )
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Path to master CSV")
    parser.add_argument(
        "--refs-dir",
        type=Path,
        default=DEFAULT_REFS_DIR,
        help="Directory containing {id}_ref.jpg images",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output HTML file path",
    )
    args = parser.parse_args()

    rows = load_manifest(args.csv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    html_text = build_html(rows, args.refs_dir)
    args.output.write_text(html_text, encoding="utf-8")
    print(f"Wrote {args.output} ({len(rows)} assets)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
