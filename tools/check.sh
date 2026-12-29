#!/usr/bin/env bash
set -euo pipefail
python3 -B tools/check_docs.py
python3 -B tools/model_catalog.py --check
python3 -B tools/build_ref_gallery.py --check
python3 -B -m unittest discover -s tools -p docs_assets_test.py
dart run tools/check_architecture.dart
dart tools/verify_research.dart
dart tools/verify_map_buildings.dart
python3 -m unittest discover -s tools -p mobile_cd_test.py
python3 -m unittest discover -s tools/previs_onecut/verify -p test_spec_v5.py
python3 -B -m unittest discover -s tools/previs_onecut/retake_v7/review -p test_delivery.py
dart format --output=none --set-exit-if-changed lib test integration_test tools test_driver hook
flutter --no-version-check analyze --no-pub
flutter --no-version-check test --no-pub
