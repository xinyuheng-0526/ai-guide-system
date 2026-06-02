import { readFileSync } from 'fs';
const buf = readFileSync('C:\Users\xinyu\ai-guide-system\frontend\public\assets\avatar\avatarsdk.glb');
const dv = new DataView(buf.buffer, buf.byteOffset);

const magic = dv.getUint32(0, true);
console.log('Magic:', magic.toString(16), '(should be 0x46546C67)');

const jsonLen = dv.getUint32(12, true);
const jsonStr = buf.slice(20, 20 + jsonLen).toString('utf8');
const json = JSON.parse(jsonStr);

console.log('Meshes:', json.meshes?.length);
console.log('Skins:', json.skins?.length);
console.log('Animations:', json.animations?.length);

if (json.meshes) {
  for (let i = 0; i < json.meshes.length; i++) {
    const m = json.meshes[i];
    const prim = m.primitives?.[0];
    if (prim && prim.targets) {
      const names = m.extras?.targetNames || [];
      console.log(`\nMesh ${i} "${m.name}": ${prim.targets.length} morph targets`);
      if (names.length) console.log('  Names:', names.slice(0, 25).join(', '));
    }
  }
}

if (json.skins) {
  for (let i = 0; i < json.skins.length; i++) {
    console.log(`\nSkin ${i}: ${json.skins[i].joints?.length} joints`);
  }
}
