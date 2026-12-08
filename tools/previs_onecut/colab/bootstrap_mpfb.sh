#!/usr/bin/env bash
# Fetch & verify MPFB 2.0.18 (GPL-3.0 add-on) + MakeHuman CC0 asset packs into the Colab cache.
# Idempotent; verified on Colab T4 (dear-mars-s04-stills, 2026-12-08): 46 MB / 281 MB / 76 MB, total ~40 s.
#
# Usage: bash tools/previs_onecut/colab/bootstrap_mpfb.sh [CACHE_DIR=/content/v4_env_cache/mpfb]
set -euo pipefail
C="${1:-/content/v4_env_cache/mpfb}"
mkdir -p "${C}/dl" "${C}/user_data"

fetch() {  # url dest sha256
  local url="$1" dest="$2" sha="$3"
  if [[ -s "${dest}" ]] && echo "${sha}  ${dest}" | sha256sum -c --status; then
    echo "[CACHE] $(basename "${dest}")"; return 0
  fi
  echo "[FETCH] $(basename "${dest}")"
  curl -fsSL --retry 3 --connect-timeout 30 -o "${dest}.part" "${url}"
  echo "${sha}  ${dest}.part" | sha256sum -c --status || { echo "[FATAL] sha256 mismatch: ${dest}"; rm -f "${dest}.part"; exit 2; }
  mv "${dest}.part" "${dest}"
}

fetch "https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip" \
      "${C}/dl/mpfb-2.0.18.zip" c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad
fetch "https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip" \
      "${C}/dl/makehuman_system_assets_cc0.zip" b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107
fetch "https://files.makehumancommunity.org/asset_packs/skins02/skins02_cc0.zip" \
      "${C}/dl/skins02_cc0.zip" 1613f1ef3afca53094511d26620ed7cf1d2dedc29ed3d384d60bdebe250698ae

if [[ ! -f "${C}/user_data/.ready" ]]; then
  python3 - "${C}" <<'PYEOF'
import sys, zipfile
from pathlib import Path
c = Path(sys.argv[1])
for zn in ("makehuman_system_assets_cc0.zip", "skins02_cc0.zip"):
    with zipfile.ZipFile(c / "dl" / zn) as z:
        z.extractall(c / "user_data")
(c / "user_data/.ready").write_text("ok")
print("[MPFB] user_data extracted")
PYEOF
fi
touch "${C}/.ready"
echo "[MPFB] ready at ${C}"
