#!/usr/bin/env bash
# Download optional CC0 environment & PBR assets from Poly Haven into Colab cache.
# Never fails the build if offline or rate-limited; scenes fall back cleanly to built-in PBR.
#
# Usage:
#   bash tools/previs_onecut/colab/bootstrap_assets.sh [CACHE_DIR]
# Example:
#   bash tools/previs_onecut/colab/bootstrap_assets.sh /tmp/previs_cc0_cache

set -uo pipefail

CACHE_DIR="${1:-${PREVIS_CC0_CACHE:-/tmp/previs_cc0_cache}}"
mkdir -p "${CACHE_DIR}"

echo "=== [CC0 Assets] Cache dir: ${CACHE_DIR} ==="

download_polyhaven_asset() {
  local asset_id="$1"
  local kind="$2"
  local pref_res="$3"
  local cache_dir="$4"

  python3 - "$asset_id" "$kind" "$pref_res" "$cache_dir" <<'PYEOF' || true
import json
import sys
import urllib.request
from pathlib import Path

asset_id, kind, pref_res, cache_dir_str = sys.argv[1:5]
cache_dir = Path(cache_dir_str)
api_url = f"https://api.polyhaven.com/files/{asset_id}"

try:
    req = urllib.request.Request(api_url, headers={"User-Agent": "DearMarsPrevis/3.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
except Exception as exc:
    print(f"[WARN] Poly Haven API unreachable for {asset_id}: {exc}")
    sys.exit(0)

targets = []
if kind == "hdri":
    hdri = data.get("hdri", {})
    for res in (pref_res, "4k", "2k"):
        block = hdri.get(res, {})
        for fmt in ("exr", "hdr"):
            entry = block.get(fmt)
            if isinstance(entry, dict) and entry.get("url"):
                targets.append((f"{asset_id}_{res}.{fmt}", entry["url"]))
                break
        if targets:
            break
elif kind == "texture":
    for channel, suffix in (("Diffuse", "diff"), ("nor_gl", "nor_gl"), ("Rough", "rough")):
        ch_block = data.get(channel, {})
        for res in (pref_res, "2k", "1k"):
            res_block = ch_block.get(res, {})
            for fmt in ("jpg", "png", "exr"):
                entry = res_block.get(fmt)
                if isinstance(entry, dict) and entry.get("url"):
                    targets.append((f"{asset_id}_{suffix}_{res}.{fmt}", entry["url"]))
                    break
            if any(t[0].startswith(f"{asset_id}_{suffix}_") for t in targets):
                break

for fname, url in targets:
    dest = cache_dir / fname
    if dest.exists() and dest.stat().st_size > 1024:
        print(f"[CACHE] Reusing {dest}")
        continue
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        print(f"[FETCH] {fname} <- {url}")
        req = urllib.request.Request(url, headers={"User-Agent": "DearMarsPrevis/3.0"})
        with urllib.request.urlopen(req, timeout=45) as r, tmp.open("wb") as f:
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                f.write(chunk)
        tmp.replace(dest)
        print(f"[OK] Saved {dest} ({dest.stat().st_size / (1024 * 1024):.2f} MiB)")
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        print(f"[WARN] Failed downloading {fname}: {exc}")
PYEOF
}

download_polyhaven_asset "kloofendal_48d_partly_cloudy_puresky" "hdri" "4k" "${CACHE_DIR}"
download_polyhaven_asset "moon_03" "texture" "2k" "${CACHE_DIR}"

echo "[DONE] Optional CC0 asset bootstrap finished (non-fatal on offline)."
ls -lh "${CACHE_DIR}" 2>/dev/null || true
exit 0
