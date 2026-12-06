#!/usr/bin/env node
/**
 * Decode EXT_meshopt_compression + KHR_mesh_quantization and smart-simplify
 * all 28 active Tripo Pro GLBs into pure vanilla glTF 2.0 files for Blender 4.5 LTS
 * on Google Colab Tesla T4 GPU (zero extension errors, ~25x lower RAM/VRAM,
 * full 2K PBR textures and skin weights preserved).
 *
 * Usage:
 *   cd <gltf_tools_dir> && node /path/to/tools/previs_onecut/scripts/prepare_tripo_for_blender.mjs
 */

import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';

const require = createRequire(
  process.env.GLTF_TOOLS_PKG ||
    '/Users/yakuran/.gemini/antigravity/brain/017ca0fe-6270-4215-90fb-6f4daff9d684/scratch/gltf_tools/package.json',
);

const { NodeIO } = require('@gltf-transform/core');
const { ALL_EXTENSIONS } = require('@gltf-transform/extensions');
const { simplify, dequantize, prune } = require('@gltf-transform/functions');
const { MeshoptDecoder, MeshoptSimplifier } = require('meshoptimizer');

const REPO_ROOT = '/Users/yakuran/src/github.com/yakitama5/mars_terraforming';
const SRC_DIR = path.join(REPO_ROOT, 'tools/previs_onecut/assets/tripo');
const OUT_DIR = path.join(REPO_ROOT, 'tools/previs_onecut/assets/tripo_blender');

// Active 28 canonical GLBs mapped to clean flat filenames + triangle budget
const ACTIVE_MODELS = [
  // Wave 1 (8 models)
  { src: 'wave1/ship_aurora_36m.glb', dst: 'ship_aurora_36m.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave1/char_mammoth_rigged_fixed.glb', dst: 'char_mammoth.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave1/char_hunter_a_rigged.glb', dst: 'char_hunter_a.glb', ratio: 0.03, error: 0.002 },
  { src: 'wave1/char_hunter_b_rigged.glb', dst: 'char_hunter_b.glb', ratio: 0.03, error: 0.002 },
  { src: 'wave1/char_hunter_c_rigged.glb', dst: 'char_hunter_c.glb', ratio: 0.03, error: 0.002 },
  { src: 'wave1/prop_prehistoric_spear.glb', dst: 'prop_prehistoric_spear.glb', ratio: 0.08, error: 0.002 },
  { src: 'wave1/env_savanna_acacia_a.glb', dst: 'env_savanna_acacia_a.glb', ratio: 0.05, error: 0.0025 },
  { src: 'wave1/env_savanna_acacia_b.glb', dst: 'env_savanna_acacia_b.glb', ratio: 0.05, error: 0.0025 },
  // Wave 2 (10 models)
  { src: 'wave2/char_von_braun_rigged.glb', dst: 'char_von_braun.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave2/prop_model_rocket_3_saturn_v.glb', dst: 'prop_model_rocket_3_saturn_v.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave2/prop_f1_engine_bell.glb', dst: 'prop_f1_engine_bell.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave2/prop_bankers_lamp.glb', dst: 'prop_bankers_lamp.glb', ratio: 0.05, error: 0.0025 },
  { src: 'wave2/prop_model_rocket_1.glb', dst: 'prop_model_rocket_1.glb', ratio: 0.08, error: 0.0025 },
  { src: 'wave2/prop_model_rocket_2.glb', dst: 'prop_model_rocket_2.glb', ratio: 0.08, error: 0.0025 },
  { src: 'wave2/prop_workshop_chair.glb', dst: 'prop_workshop_chair.glb', ratio: 0.05, error: 0.0025 },
  { src: 'wave2/prop_workshop_books.glb', dst: 'prop_workshop_books.glb', ratio: 0.05, error: 0.0025 },
  { src: 'wave2/prop_holddown_clamp.glb', dst: 'prop_holddown_clamp.glb', ratio: 0.05, error: 0.0025 },
  { src: 'wave2/prop_apollo_cockpit_chair.glb', dst: 'prop_apollo_cockpit_chair.glb', ratio: 0.05, error: 0.0025 },
  // Wave 3 (10 models)
  { src: 'wave3/ship_apollo_csm.glb', dst: 'ship_apollo_csm.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave3/ship_apollo_lm.glb', dst: 'ship_apollo_lm.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave3/prop_sivb_spent_stage.glb', dst: 'prop_sivb_spent_stage.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave3/ship_aurora_cockpit_detail.glb', dst: 'ship_aurora_cockpit_detail.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave3/char_astronaut_apollo_female_rigged.glb', dst: 'char_astronaut_apollo_female.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave3/char_astronaut_apollo_male_rigged.glb', dst: 'char_astronaut_apollo_male.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave3/char_astronaut_mars_future.glb', dst: 'char_astronaut_mars_future.glb', ratio: 0.04, error: 0.0015 },
  { src: 'wave3/env_lunar_boulder_a.glb', dst: 'env_lunar_boulder_a.glb', ratio: 0.05, error: 0.0025 },
  { src: 'wave3/env_lunar_boulder_b.glb', dst: 'env_lunar_boulder_b.glb', ratio: 0.05, error: 0.0025 },
  { src: 'wave3/env_lunar_boulder_c.glb', dst: 'env_lunar_boulder_c.glb', ratio: 0.05, error: 0.0025 },
];

const ANIM_CLIPS = [
  { src: 'wave1/char_mammoth_run_clip.glb', dst: 'anim_mammoth_run.glb' },
  { src: 'wave1/char_hunter_run_inplace.glb', dst: 'anim_hunter_a_run.glb' },
  { src: 'wave1/char_hunter_b_run_inplace.glb', dst: 'anim_hunter_b_run.glb' },
  { src: 'wave1/char_hunter_c_run_inplace.glb', dst: 'anim_hunter_c_run.glb' },
];

async function main() {
  await MeshoptDecoder.ready;
  await MeshoptSimplifier.ready;
  fs.mkdirSync(OUT_DIR, { recursive: true });

  const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'meshopt.decoder': MeshoptDecoder });

  let totalIn = 0;
  let totalOut = 0;
  const report = [];

  for (const item of ACTIVE_MODELS) {
    const inPath = path.join(SRC_DIR, item.src);
    const outPath = path.join(OUT_DIR, item.dst);
    const t0 = Date.now();
    const inBytes = fs.statSync(inPath).size;
    totalIn += inBytes;

    const doc = await io.read(inPath);
    const prim0 = doc.getRoot().listMeshes()[0].listPrimitives()[0];
    const inTris = Math.round(prim0.getIndices().getCount() / 3);

    for (const ext of doc.getRoot().listExtensionsUsed()) {
      if (ext.extensionName === 'EXT_meshopt_compression') {
        ext.dispose();
      }
    }

    await doc.transform(
      dequantize(),
      simplify({
        simplifier: MeshoptSimplifier,
        ratio: item.ratio,
        error: item.error,
        lockBorder: true,
      }),
      prune(),
    );

    const outTris = Math.round(prim0.getIndices().getCount() / 3);
    const outVerts = prim0.getAttribute('POSITION').getCount();
    const exts = doc.getRoot().listExtensionsUsed().map((e) => e.extensionName);
    const bones = doc.getRoot().listSkins()[0]?.listJoints().length || 0;

    await io.write(outPath, doc);
    const outBytes = fs.statSync(outPath).size;
    totalOut += outBytes;

    const row = {
      dst: item.dst,
      inMB: +(inBytes / 1e6).toFixed(2),
      outMB: +(outBytes / 1e6).toFixed(2),
      inTris,
      outTris,
      outVerts,
      bones,
      exts,
      ms: Date.now() - t0,
    };
    report.push(row);
    console.log(
      `[OK] ${item.dst.padEnd(36)} ${String(inTris).padStart(9)} -> ${String(outTris).padStart(7)} tris | ${row.inMB.toFixed(1).padStart(4)} -> ${row.outMB.toFixed(1).padStart(4)} MB | bones=${bones} | exts=${JSON.stringify(exts)} (${row.ms}ms)`,
    );
  }

  for (const clip of ANIM_CLIPS) {
    const inPath = path.join(SRC_DIR, clip.src);
    const outPath = path.join(OUT_DIR, clip.dst);
    fs.copyFileSync(inPath, outPath);
    const outBytes = fs.statSync(outPath).size;
    totalOut += outBytes;
    console.log(`[CLIP] ${clip.dst.padEnd(36)} ${(outBytes / 1e3).toFixed(1)} KB`);
  }

  fs.writeFileSync(
    path.join(OUT_DIR, 'blender_ready_manifest.json'),
    JSON.stringify({ generated_at: new Date().toISOString(), total_in_mb: +(totalIn / 1e6).toFixed(2), total_out_mb: +(totalOut / 1e6).toFixed(2), models: report }, null, 2) + '\n',
  );
  console.log(`\nDONE: 28 models + 4 clips | ${(totalIn / 1e6).toFixed(1)} MB -> ${(totalOut / 1e6).toFixed(1)} MB`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
