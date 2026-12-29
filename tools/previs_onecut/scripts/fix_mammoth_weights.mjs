// 旧 Wave 1 の専用リグに対する補正。現行のマンモスの取得先は ../README.md を参照。
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { KHRMeshQuantization, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

await MeshoptDecoder.ready;
await MeshoptEncoder.ready;

const io = new NodeIO()
  .registerExtensions([KHRMeshQuantization, EXTMeshoptCompression])
  .registerDependencies({
    'meshopt.decoder': MeshoptDecoder,
    'meshopt.encoder': MeshoptEncoder,
  });

const wave = new URL('../assets/tripo/wave1/', import.meta.url);
const inPath = fileURLToPath(new URL('char_mammoth_rigged.glb', wave));
const outPath = fileURLToPath(new URL('char_mammoth_rigged_fixed.glb', wave));

const doc = await io.read(inPath);
const skin = doc.getRoot().listSkins()[0];
const joints = skin.listJoints();
const nameToIdx = new Map(joints.map((j, i) => [j.getName(), i]));

const HEAD_2 = nameToIdx.get('tripo::Head_2');
const HEAD_3 = nameToIdx.get('tripo::Head_3');
const HEAD_4 = nameToIdx.get('tripo::Head_4');
const HEAD_5 = nameToIdx.get('tripo::Head_5');
const HEAD_6 = nameToIdx.get('tripo::Head_6');
const HEAD_7 = nameToIdx.get('tripo::Head_7');

// Stray joints that leaked into front head / tusks:
const FRONT_LEG_JOINTS = new Set([
  nameToIdx.get('bone_9'),
  nameToIdx.get('bone_10'),
  nameToIdx.get('bone_11'),
  nameToIdx.get('tripo::Spine_0'),
  nameToIdx.get('tripo::Spine_1'),
  nameToIdx.get('tripo::1_Right_Limb_0'),
]);
const REAR_JOINTS = new Set([
  nameToIdx.get('bone_21'), nameToIdx.get('bone_22'), nameToIdx.get('bone_23'),
  nameToIdx.get('bone_24'), nameToIdx.get('bone_25'), nameToIdx.get('bone_26'),
  nameToIdx.get('tripo::0_Right_Limb_0'), nameToIdx.get('tripo::0_Right_Limb_1'), nameToIdx.get('tripo::0_Right_Limb_2'),
  nameToIdx.get('tripo::0_Left_Limb_0'), nameToIdx.get('tripo::0_Left_Limb_1'), nameToIdx.get('tripo::0_Left_Limb_2'),
]);

const mesh = doc.getRoot().listMeshes()[0];
const prim = mesh.listPrimitives()[0];
const posAcc = prim.getAttribute('POSITION');
const jAcc = prim.getAttribute('JOINTS_0');
const wAcc = prim.getAttribute('WEIGHTS_0');

const count = posAcc.getCount();
let fixedTuskVerts = 0;
let cleanedStrayVerts = 0;

// Inspect trunk Z-width at x in [0.25, 0.36], y in [0.10, 0.45]
// Trunk sits cleanly inside |z| <= 0.058 and x <= 0.358; tusks curve out to |z| up to 0.21 and x up to 0.49!
const p = [0, 0, 0];
const jv = [0, 0, 0, 0];
const wv = [0, 0, 0, 0];

for (let i = 0; i < count; i++) {
  posAcc.getElement(i, p);
  jAcc.getElement(i, jv);
  wAcc.getElement(i, wv);

  const [x, y, z] = p;
  const az = Math.abs(z);

  // 1) Tusk region:
  //    - Anything protruding forward past the trunk (x > 0.358) is 100% tusk!
  //    - Anything to the sides of the trunk/snout (x > 0.205 && az > 0.058 && y > 0.18 && y < 0.56) is tusk (or tusk socket)!
  //    Smoothly lock tusk geometry 100% rigidly to HEAD_2 (skull), with a soft 0.02m blend at the socket (x in 0.205..0.225).
  const isPureTusk = (x > 0.358) || (x > 0.225 && az > 0.062 && y > 0.18 && y < 0.56);
  const isTuskSocket = !isPureTusk && (x > 0.195 && az > 0.055 && y > 0.22 && y < 0.54);

  if (isPureTusk) {
    jAcc.setElement(i, [HEAD_2, 0, 0, 0]);
    wAcc.setElement(i, [1.0, 0.0, 0.0, 0.0]);
    fixedTuskVerts++;
    continue;
  }

  let modified = false;

  // 2) Clean leaked weights on head / snout / trunk / tusk-socket (x > 0.16):
  //    No front-leg bone or rear/tail bone (like bone_26!) should ever influence x > 0.16!
  if (x > 0.16) {
    let removedW = 0;
    for (let k = 0; k < 4; k++) {
      if (wv[k] > 0 && (FRONT_LEG_JOINTS.has(jv[k]) || REAR_JOINTS.has(jv[k]))) {
        removedW += wv[k];
        wv[k] = 0;
        modified = true;
      }
      // At tusk socket, also remove lower trunk (Head_4..7) bleed so socket never pulls tusks
      if (isTuskSocket && wv[k] > 0 && (jv[k] === HEAD_4 || jv[k] === HEAD_5 || jv[k] === HEAD_6 || jv[k] === HEAD_7)) {
        removedW += wv[k];
        wv[k] = 0;
        modified = true;
      }
    }
    if (modified) {
      // Reassign removed weight to HEAD_2 (skull)
      let headSlot = -1;
      let zeroSlot = -1;
      for (let k = 0; k < 4; k++) {
        if (jv[k] === HEAD_2) headSlot = k;
        if (wv[k] === 0 && zeroSlot === -1) zeroSlot = k;
      }
      if (headSlot !== -1) {
        wv[headSlot] += removedW;
      } else if (zeroSlot !== -1) {
        jv[zeroSlot] = HEAD_2;
        wv[zeroSlot] = removedW;
      } else {
        // Fallback: replace smallest
        let minK = 0;
        for (let k = 1; k < 4; k++) if (wv[k] < wv[minK]) minK = k;
        jv[minK] = HEAD_2;
        wv[minK] += removedW;
      }
      const sum = wv[0] + wv[1] + wv[2] + wv[3];
      if (sum > 1e-6) {
        for (let k = 0; k < 4; k++) wv[k] /= sum;
      } else {
        jv[0] = HEAD_2; jv[1] = 0; jv[2] = 0; jv[3] = 0;
        wv[0] = 1.0; wv[1] = 0; wv[2] = 0; wv[3] = 0;
      }
      jAcc.setElement(i, jv);
      wAcc.setElement(i, wv);
      cleanedStrayVerts++;
    }
  } else if (x > -0.10) {
    // 3) Also clean rear/tail bone_26 bleed anywhere in the front half (x > -0.10)
    let removedW = 0;
    for (let k = 0; k < 4; k++) {
      if (wv[k] > 0 && REAR_JOINTS.has(jv[k])) {
        removedW += wv[k];
        wv[k] = 0;
        modified = true;
      }
    }
    if (modified) {
      const sum = wv[0] + wv[1] + wv[2] + wv[3];
      if (sum > 1e-6) {
        for (let k = 0; k < 4; k++) wv[k] /= sum;
      } else {
        jv[0] = HEAD_2; jv[1] = 0; jv[2] = 0; jv[3] = 0;
        wv[0] = 1.0; wv[1] = 0; wv[2] = 0; wv[3] = 0;
      }
      jAcc.setElement(i, jv);
      wAcc.setElement(i, wv);
      cleanedStrayVerts++;
    }
  }
}

console.log(`Fixed pure tusk vertices -> HEAD_2 (100% rigid): ${fixedTuskVerts.toLocaleString()}`);
console.log(`Cleaned stray leg/rear weights on front/head:    ${cleanedStrayVerts.toLocaleString()}`);

// Re-encode with EXT_meshopt_compression so file size stays compact (~33MB)
doc.createExtension(EXTMeshoptCompression)
  .setRequired(true)
  .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });

await io.write(outPath, doc);
console.log(`Wrote fixed rigged GLB -> ${outPath}`);
