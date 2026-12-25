#!/usr/bin/env bash
# Fetch & cache free CC0 (Poly Haven) + Public Domain (NASA SVS CGI Moon Kit)
# + Classical Serif Fonts for Dear Mars OP v4 full-3D rebuild on Google Colab GPU.
#
# Usage:
#   bash tools/previs_onecut/colab/bootstrap_v4_env_assets.sh [CACHE_DIR]
set -uo pipefail

CACHE_DIR="${1:-/content/v4_env_cache}"
mkdir -p "${CACHE_DIR}/fonts" "${CACHE_DIR}/hdri" "${CACHE_DIR}/pbr" "${CACHE_DIR}/nasa"

echo "=== [1/3] Install Classical Serif Fonts (EB Garamond / Liberation Serif) ==="
if command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq >/dev/null 2>&1 || true
  apt-get install -y -qq --no-install-recommends fonts-ebgaramond fonts-liberation fonts-dejavu-core >/dev/null 2>&1 || true
fi
find /usr/share/fonts -type f \( -iname "*EBGaramond*Regular*.ttf" -o -iname "*LiberationSerif-Regular.ttf" -o -iname "*DejaVuSerif.ttf" \) 2>/dev/null | head -n 6 || true

echo "=== [2/3] Fetch NASA SVS CGI Moon Kit (4K Equirectangular Color + Elevation) ==="
fetch_if_missing() {
  local url="$1"
  local dest="$2"
  if [[ -s "${dest}" ]]; then
    echo "[CACHE] $(basename "${dest}")"
    return 0
  fi
  echo "[FETCH] $(basename "${dest}") <- ${url}"
  curl -fL --retry 2 --connect-timeout 20 -o "${dest}.part" "${url}" && mv "${dest}.part" "${dest}" || {
    rm -f "${dest}.part"
    echo "[WARN] Optional fetch failed: ${url}"
  }
}

# NASA SVS CGI Moon Kit (Public Domain - Goddard Space Flight Center)
fetch_if_missing "https://svs.gsfc.nasa.gov/vis/a000000/a004700/a004720/lroc_color_poles_4k.tif" "${CACHE_DIR}/nasa/lroc_color_poles_4k.tif"
fetch_if_missing "https://svs.gsfc.nasa.gov/vis/a000000/a004700/a004720/ldem_4.tif" "${CACHE_DIR}/nasa/ldem_4.tif"

echo "=== [3/3] Fetch Poly Haven CC0 4K HDRIs (Morning / Dusk / Night / Sunrise) ==="
python3 - "${CACHE_DIR}" <<'PYEOF' || true
import json, sys, urllib.request
from pathlib import Path

cache = Path(sys.argv[1])
hdris = [
    ("kloofendal_48d_partly_cloudy_puresky", "4k"),  # Morning savanna & coastal launch sky
    ("kiara_1_dawn", "4k"),                          # Warm coastal sunrise (Frame 18)
    ("kloppenheim_02_puresky", "4k"),                # Golden dusk transition (Frame 11)
    ("satara_night", "4k"),                          # Moonlit night ocean sky (Frames 12-14)
]

for asset_id, pref_res in hdris:
    try:
        req = urllib.request.Request(f"https://api.polyhaven.com/files/{asset_id}", headers={"User-Agent": "DearMarsV4/1.0"})
        data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))
        hdri = data.get("hdri", {})
        url, fname = None, None
        for res in (pref_res, "2k"):
            blk = hdri.get(res, {})
            for fmt in ("exr", "hdr"):
                if isinstance(blk.get(fmt), dict) and blk[fmt].get("url"):
                    url = blk[fmt]["url"]
                    fname = f"{asset_id}_{res}.{fmt}"
                    break
            if url:
                break
        if not url:
            continue
        dest = cache / "hdri" / fname
        if dest.exists() and dest.stat().st_size > 4096:
            print(f"[CACHE] {fname}")
            continue
        print(f"[FETCH] {fname}")
        tmp = dest.with_suffix(dest.suffix + ".part")
        req2 = urllib.request.Request(url, headers={"User-Agent": "DearMarsV4/1.0"})
        with urllib.request.urlopen(req2, timeout=45) as r, tmp.open("wb") as f:
            while chunk := r.read(65536):
                f.write(chunk)
        tmp.replace(dest)
        print(f"[OK] {fname} ({dest.stat().st_size / 1e6:.1f} MB)")
    except Exception as exc:
        print(f"[WARN] Poly Haven HDRI {asset_id}: {exc}")
PYEOF

echo "[DONE] v4 environment asset cache ready at ${CACHE_DIR}"
