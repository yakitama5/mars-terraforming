"""第3章の月を重ねる空。旧G1213で雲と大気を再計算する際の入力。"""

AIR_FILES = (
    "v4_retake_assets/scene01/final01/camera.json",
    "v4_retake_assets/scene01/final01/end_state.json",
    "v4_retake_assets/scene03/final01/frames/0129.json",
    "v4_retake_assets/scene03/final01/frames/0275.json",
    "v5_retake_assets/master/Dear_Mars_720p30_mb_v5_sfx.mp4",
    "v5_retake_assets/master/frames.json",
    "v6_retake_assets/C/01/plates/1359.png",
    "v6_retake_assets/atmosphere/anvil.npy",
    "v6_retake_assets/atmosphere/clouds.dylib",
    "v6_retake_assets/atmosphere/horsetail.npy",
    "v6_retake_assets/atmosphere/horsetail_cb.json",
    "v6_retake_assets/atmosphere/horsetail_cb.npy",
    "v6_retake_assets/atmosphere/layers.json",
    "v6_retake_assets/atmosphere/mars.json",
    "v6_retake_assets/atmosphere/swell_cb.json",
    "v6_retake_assets/atmosphere/swell_cb.npy",
    "v6_retake_assets/moon24d/valley.npy",
    "v6_retake_assets/reference/kit/craft.py",
    "v6_retake_assets/reference/kit/lensfilm/lensfilm.py",
    "v6_retake_assets/reference/kit/people/routing.py",
    "v6_retake_assets/reference/kit/proofs.py",
    "v6_retake_assets/reference/kit/prooftrack.py",
    "v6_retake_assets/reference/kit/qc/again.py",
    "v6_retake_assets/reference/kit/qc/qc.py",
    "v6_retake_assets/reference/kit/qc/qc_media.py",
    "v6_retake_assets/reference/kit/qc/qc_picture.py",
    "v6_retake_assets/reference/kit/qc/qc_sheet.py",
    "v6_retake_assets/reference/kit/qc/qc_sound.py",
    "v6_retake_assets/reference/kit/qc/temporal.py",
    "v6_retake_assets/reference/kit/telemetry.py",
    "v7_retake_assets/skies/Shed01/1213.json",
)

AIR_CODE = (
    "current/skies.py",
    "retake_v7/skies/loft.py",
    "retake_v7/skies/nightfall.py",
    "retake_v8/landscape/coast.py",
)


def needs_air(picks):
    return any(2352 <= g < 2478 for g in picks)
