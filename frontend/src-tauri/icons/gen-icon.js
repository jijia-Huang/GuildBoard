const fs = require('fs');
const path = require('path');

// Minimal 16x16 32bpp ICO: header + directory entry + BMP DIB
const header = Buffer.from([0, 0, 1, 0, 1, 0]);
const entry = Buffer.alloc(16);
entry[0] = 16;
entry[1] = 16;
entry[2] = 0;
entry[3] = 0;
entry[4] = 0;
entry[5] = 0;
entry[6] = 1;
entry[7] = 0;
entry[8] = 32;
entry[9] = 0;
entry.writeUInt32LE(1096, 10);
entry.writeUInt32LE(22, 14);

const bmp = Buffer.alloc(1096);
let o = 0;
bmp.writeUInt32LE(40, o);
o += 4;
bmp.writeUInt32LE(16, o);
o += 4;
bmp.writeUInt32LE(32, o);
o += 4;
bmp.writeUInt16LE(1, o);
o += 2;
bmp.writeUInt16LE(1, o);
o += 2;
bmp.writeUInt16LE(32, o);
o += 2;
bmp.writeUInt32LE(0, o);
o += 4;
bmp.writeUInt32LE(0, o);
o += 4;
bmp.writeUInt32LE(0, o);
o += 4;
bmp.writeUInt32LE(0, o);
o += 4;
bmp.writeUInt32LE(0, o);
o += 4;
bmp.writeUInt32LE(0, o);
o += 4;
// o = 40: 16*16 BGRA (B=74, G=124, R=158, A=255)
for (let i = 0; i < 16 * 16 * 4; i += 4) {
  bmp[o + i] = 74;
  bmp[o + i + 1] = 124;
  bmp[o + i + 2] = 158;
  bmp[o + i + 3] = 255;
}
o += 1024;
// AND mask 16*2 = 32 bytes (all 0)
const out = Buffer.concat([header, entry, bmp]);
const outPath = path.join(__dirname, 'icon.ico');
fs.writeFileSync(outPath, out);
console.log('Written', outPath);
