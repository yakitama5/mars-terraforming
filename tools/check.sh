#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

scope="${1-all}"
if [[ $# -gt 1 || ! "$scope" =~ ^(all|game|op)$ ]]; then
  echo 'usage: bash tools/check.sh [all|game|op]' >&2
  exit 2
fi

# 資料は両領域を相互参照する。台帳の照合だけ対象を絞る。
python3 -B tools/check_docs.py
python3 -B -m unittest discover -s tools -p ci_scope_test.py
python3 -B -m unittest discover -s tools -p docs_assets_test.py
python3 -B -m unittest discover -s tools -p pack_asset_guide_test.py
if [[ "$scope" == all ]]; then
  python3 -B tools/model_catalog.py --check
else
  python3 -B tools/model_catalog.py --scope "$scope" --check
fi

if [[ "$scope" != game ]]; then
  python3 -B tools/build_ref_gallery.py --check
  python3 -B -m unittest discover -s tools/previs_onecut/verify -p test_spec_v5.py
  python3 -B -m unittest discover -s tools/previs_onecut/retake_v7/review -p test_delivery.py
  python3 -B -m unittest discover -s tools/previs_onecut/retake_v8/review -p test_delivery.py
  python3 -B -m unittest discover -s tools/previs_onecut/retake_v9 -p test_delivery.py
  python3 -B -m unittest discover -s tools/previs_onecut/current -p test_current.py
  python3 -B -m unittest discover -s tools/previs_onecut/pattern13 -p test_pattern13.py
fi

if [[ "$scope" != op ]]; then
  python3 -B -m unittest discover -s tools -p game_models_test.py
  python3 -B -m unittest discover -s tools -p mobile_cd_test.py
  dart run tools/check_architecture.dart
  dart tools/verify_research.dart
  dart tools/verify_map_buildings.dart
  dart format --output=none --set-exit-if-changed lib test integration_test tools test_driver hook
  flutter --no-version-check analyze --no-pub
  flutter --no-version-check test --no-pub
fi
