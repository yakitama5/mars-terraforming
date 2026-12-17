#!/usr/bin/env bash
# Bootstrap headless Blender 4.5 LTS on Google Colab / Linux NVIDIA GPU environments.
# Usage:
#   bash tools/previs_onecut/colab/bootstrap_blender.sh [VERSION] [INSTALL_DIR] [CACHE_DIR]
# Example:
#   bash tools/previs_onecut/colab/bootstrap_blender.sh latest-4.5 /opt/blender-4.5 '/content/drive/MyDrive/21.App/Dear Mars/OP制作/cache'

set -euo pipefail

REQUESTED_VERSION="${1:-latest-4.5}"
INSTALL_DIR="${2:-/opt/blender-4.5}"
CACHE_DIR="${3:-/tmp/blender_cache}"

MIRRORS=(
  "https://download.blender.org/release/Blender4.5/"
  "https://mirrors.ocf.berkeley.edu/blender/release/Blender4.5/"
  "https://mirror.clarkson.edu/blender/release/Blender4.5/"
)

echo "=== [1/4] GPU & System Check ==="
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || true
else
  echo "[WARN] nvidia-smi not found. Cycles will fall back to CPU."
fi

echo "=== [2/4] Install Linux Headless Runtime Libraries & FFmpeg ==="
if command -v apt-get >/dev/null 2>&1; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends \
    ca-certificates curl xz-utils ffmpeg xvfb \
    libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 \
    libgl1 libxkbcommon0 libsm6 libice6 libgomp1 >/dev/null
fi

if [[ -x "${INSTALL_DIR}/blender" ]]; then
  echo "[INFO] Blender already installed at ${INSTALL_DIR}/blender"
  "${INSTALL_DIR}/blender" --version | head -n 2
  exit 0
fi

mkdir -p "${CACHE_DIR}"

resolve_tarball_name() {
  local base_url="$1"
  local requested="$2"
  if [[ "${requested}" != "latest-4.5" ]]; then
    echo "blender-${requested}-linux-x64.tar.xz"
    return 0
  fi
  local html
  html="$(curl -fsSL --retry 3 --connect-timeout 15 "${base_url}")" || return 1
  local latest
  latest="$(printf '%s\n' "${html}" \
    | grep -oE 'blender-4\.5\.[0-9]+-linux-x64\.tar\.xz' \
    | sort -V \
    | tail -n 1)"
  if [[ -z "${latest}" ]]; then
    return 1
  fi
  echo "${latest}"
}

echo "=== [3/4] Resolve & Fetch Blender 4.5 LTS (${REQUESTED_VERSION}) ==="
TARBALL_NAME=""
SELECTED_MIRROR=""

# Check Drive/local cache first when latest-4.5 is requested
if [[ "${REQUESTED_VERSION}" == "latest-4.5" ]]; then
  CACHED_MATCH="$(find "${CACHE_DIR}" -maxdepth 1 -type f -name 'blender-4.5.*-linux-x64.tar.xz' 2>/dev/null | sort -V | tail -n 1 || true)"
  if [[ -n "${CACHED_MATCH}" && -s "${CACHED_MATCH}" ]]; then
    TARBALL_NAME="$(basename "${CACHED_MATCH}")"
    echo "[CACHE] Reusing cached archive: ${CACHED_MATCH}"
  fi
fi

if [[ -z "${TARBALL_NAME}" ]]; then
  for mirror in "${MIRRORS[@]}"; do
    if candidate="$(resolve_tarball_name "${mirror}" "${REQUESTED_VERSION}")"; then
      TARBALL_NAME="${candidate}"
      SELECTED_MIRROR="${mirror}"
      echo "[RESOLVE] ${TARBALL_NAME} via ${SELECTED_MIRROR}"
      break
    fi
  done
fi

if [[ -z "${TARBALL_NAME}" ]]; then
  echo "[ERROR] Failed to resolve Blender 4.5 LTS linux-x64 archive from official mirrors." >&2
  exit 1
fi

TARBALL_PATH="${CACHE_DIR}/${TARBALL_NAME}"
if [[ ! -s "${TARBALL_PATH}" ]]; then
  TMP_PATH="${TARBALL_PATH}.part"
  DOWNLOADED=0
  for mirror in "${SELECTED_MIRROR}" "${MIRRORS[@]}"; do
    [[ -z "${mirror}" ]] && continue
    echo "[DOWNLOAD] ${mirror}${TARBALL_NAME}"
    if curl -fL --retry 3 --connect-timeout 20 -o "${TMP_PATH}" "${mirror}${TARBALL_NAME}"; then
      mv "${TMP_PATH}" "${TARBALL_PATH}"
      DOWNLOADED=1
      # Optional SHA-256 verification if official .sha256 exists
      VERSION_TAG="${TARBALL_NAME%-linux-x64.tar.xz}"
      SHA_URL="${mirror}${VERSION_TAG}.sha256"
      if SHA_CONTENT="$(curl -fsSL --connect-timeout 10 "${SHA_URL}" 2>/dev/null)"; then
        EXPECTED_SHA="$(printf '%s\n' "${SHA_CONTENT}" | grep "${TARBALL_NAME}" | awk '{print $1}' | head -n 1 || true)"
        if [[ -n "${EXPECTED_SHA}" ]]; then
          ACTUAL_SHA="$(sha256sum "${TARBALL_PATH}" | awk '{print $1}')"
          if [[ "${EXPECTED_SHA}" != "${ACTUAL_SHA}" ]]; then
            echo "[ERROR] SHA-256 mismatch! expected=${EXPECTED_SHA} actual=${ACTUAL_SHA}" >&2
            rm -f "${TARBALL_PATH}"
            exit 1
          fi
          echo "[VERIFY] SHA-256 OK (${ACTUAL_SHA:0:16}...)"
        fi
      fi
      break
    fi
  done
  if [[ "${DOWNLOADED}" -ne 1 ]]; then
    echo "[ERROR] Failed to download ${TARBALL_NAME} from all mirrors." >&2
    exit 1
  fi
fi

echo "=== [4/4] Extract to ${INSTALL_DIR} & Verify GPU Backend ==="
TMP_EXTRACT="$(mktemp -d)"
trap 'rm -rf "${TMP_EXTRACT}"' EXIT
tar -xf "${TARBALL_PATH}" -C "${TMP_EXTRACT}"
EXTRACTED_ROOT="$(find "${TMP_EXTRACT}" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
rm -rf "${INSTALL_DIR}"
mv "${EXTRACTED_ROOT}" "${INSTALL_DIR}"

"${INSTALL_DIR}/blender" --version
"${INSTALL_DIR}/blender" --background --factory-startup --python-expr "
import bpy
cprefs = bpy.context.preferences.addons['cycles'].preferences
for backend in ('OPTIX', 'CUDA'):
    try:
        cprefs.compute_device_type = backend
        cprefs.refresh_devices()
        devs = [f'{d.type}:{d.name}' for d in cprefs.devices if d.type == backend]
        print(f'[CYCLES-CHECK] {backend} -> {devs}')
    except Exception as exc:
        print(f'[CYCLES-CHECK] {backend} unavailable: {exc}')
"
echo "[DONE] Blender 4.5 LTS ready at ${INSTALL_DIR}/blender"
